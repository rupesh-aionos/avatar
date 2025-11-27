# app_visla_final.py
import streamlit as st
from io import BytesIO
from pptx import Presentation
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS
from pydub import AudioSegment, effects
import subprocess
import tempfile
import os
import textwrap
import base64
import uuid

# ---------------- CONFIG ----------------
WAV2LIP_SCRIPT = "inference.py"               # your inference entry
CHECKPOINT_PATH = "checkpoints/wav2lip.pth"   # adjust if needed
SLIDE_IMG_SIZE = (1280, 720)
OVERLAY_W = 220
OVERLAY_H = 220

# sample local file (from your session) — dev note: we'll transform path to URL later
SAMPLE_LOCAL_PATH = "/mnt/data/tree.txt"

# ---------------- HELPERS ----------------
def extract_slides_text(pptx_bytes: bytes):
    prs = Presentation(BytesIO(pptx_bytes))
    slides = []
    for slide in prs.slides:
        parts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text and shape.text.strip():
                parts.append(shape.text.strip())
        slides.append("\n\n".join(parts).strip())
    return slides

def render_slide_image(text: str, out_path: str, size=SLIDE_IMG_SIZE, bg=(255,255,255)):
    img = Image.new("RGB", size, color=bg)
    draw = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 48)
        body_font = ImageFont.truetype("DejaVuSans.ttf", 28)
    except:
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()

    margin = 40
    x, y = margin, margin
    lines = [ln for ln in text.splitlines() if ln.strip()]
    title = lines[0] if lines else ""
    body = "\n".join(lines[1:]) if len(lines) > 1 else ""
    draw.text((x, y), title, font=title_font, fill=(15,15,15))
    y += 70
    max_width = size[0] - margin*2
    approx_chars = max(40, int(max_width / ( (body_font.size if hasattr(body_font,'size') else 14) * 0.6 )))
    wrapped = textwrap.fill(body, width=approx_chars)
    draw.multiline_text((x, y), wrapped, font=body_font, fill=(40,40,40), spacing=6)
    img.save(out_path)
    return out_path

def text_to_wav_gtts(text: str, out_wav: str):
    paras = [p.strip() for p in text.split("\n") if p.strip()]
    if not paras:
        AudioSegment.silent(duration=800).export(out_wav, format="wav")
        return out_wav
    tmp_mp3s = []
    for i, p in enumerate(paras):
        tmp_mp3 = out_wav + f".part{i}.mp3"
        gTTS(text=p, lang="en").save(tmp_mp3)
        tmp_mp3s.append(tmp_mp3)
    combined = None
    for mp3 in tmp_mp3s:
        seg = AudioSegment.from_file(mp3, format="mp3")
        combined = seg if combined is None else combined + seg
    if combined is None:
        combined = AudioSegment.silent(duration=800)
    combined = effects.normalize(combined)
    combined.export(out_wav, format="wav")
    for mp3 in tmp_mp3s:
        try: os.remove(mp3)
        except: pass
    return out_wav

def run_wav2lip_cli(face_path: str, audio_path: str, out_path: str):
    cmd = [
        "python", WAV2LIP_SCRIPT,
        "--checkpoint_path", CHECKPOINT_PATH,
        "--face", face_path,
        "--audio", audio_path,
        "--outfile", out_path
    ]
    subprocess.run(cmd, check=True)

def file_b64(path: str):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

def concat_videos_ffmpeg(video_paths, out_file):
    list_txt = os.path.join(os.path.dirname(out_file), f"concat_{uuid.uuid4().hex}.txt")
    with open(list_txt, "w", encoding="utf-8") as fh:
        for p in video_paths:
            # ffmpeg concat requires forward slashes on Windows sometimes
            fh.write(f"file '{p.replace('\\\\','/')}'\n")
    cmd = f'ffmpeg -y -f concat -safe 0 -i "{list_txt}" -c copy "{out_file}"'
    subprocess.run(cmd, shell=True, check=True)
    try: os.remove(list_txt)
    except: pass
    return out_file

# ---------------- SESSION INIT ----------------
st.set_page_config(layout="wide", page_title="Visla-like PPT Teacher")
if "logged" not in st.session_state:
    st.session_state["logged"] = False
if "slides_text" not in st.session_state:
    st.session_state["slides_text"] = []
if "slide_imgs" not in st.session_state:
    st.session_state["slide_imgs"] = []
if "slide_videos" not in st.session_state:
    st.session_state["slide_videos"] = []
if "selected" not in st.session_state:
    st.session_state["selected"] = 0
if "tmp_root" not in st.session_state:
    st.session_state["tmp_root"] = None

# ---------------- SIMPLE LOGIN ----------------
def login():
    st.title("🔐 Please sign in")
    method = st.radio("", ["Default (admin)","Google (optional)"])
    if method == "Default (admin)":
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.button("Login"):
            if u == "admin" and p == "password":
                st.session_state["logged"] = True
                st.experimental_rerun()
            else:
                st.error("Invalid credentials")
    else:
        # optional Google login if configured; fallback to info
        try:
            from streamlit_google_auth import Authenticate
            authenticator = Authenticate(secret_credentials_path='google_credentials.json',
                                         cookie_name='auth', cookie_key='secret', redirect_uri='http://localhost:8501')
            authenticator.check_authentification()
            if not st.session_state.get("connected", False):
                st.write("Login with Google")
                authenticator.login()
            else:
                st.session_state["logged"] = True
                st.experimental_rerun()
        except Exception:
            st.info("Google login not configured. Use Default admin/password.")

if not st.session_state["logged"]:
    login()
    st.stop()

# ---------------- UI (clean, Visla-like) ----------------
st.markdown("""
<style>
/* page */
body {background:#f7f8fb}
/* slide frame */
.slide-frame {border-radius:12px; box-shadow:0 8px 30px rgba(2,6,23,0.08); overflow:hidden;}
/* circular PiP */
.pip-circle {
  position:absolute; right:24px; bottom:24px; width:%dpx; height:%dpx;
  border-radius:50%%; overflow:hidden; box-shadow: 0 8px 30px rgba(0,0,0,0.25);
  border: 4px solid rgba(255,255,255,0.9);
}
.pip-circle video { width:100%%; height:100%%; object-fit:cover; display:block;}
/* thumbnails */
.thumb { border-radius:8px; box-shadow:0 6px 18px rgba(2,6,23,0.06); margin-bottom:10px; cursor:pointer;}
.selected-thumb { outline: 4px solid #4a77ff; }
.header-row {display:flex; justify-content:space-between; align-items:center;}
.generate-btn > button { background: linear-gradient(90deg,#4a77ff,#6a4dff); color:white; padding:10px 16px; border-radius:8px; border:none;}
</style>
""" % (OVERLAY_W, OVERLAY_H), unsafe_allow_html=True)

# top bar: title + single generate button
col1, col2 = st.columns([4,1])
with col1:
    st.markdown("## 🎓 Visla-like: PPT → Talking Avatar (Minimal)")
    st.markdown("Upload PPT and face media. Click thumbnails to preview; avatar auto-plays. Press **Generate Full PPT With Avatar** to create the lecture.")
with col2:
    if st.button("Generate Full PPT With Avatar"):
        st.session_state["do_generate_all"] = True
    else:
        st.session_state["do_generate_all"] = False

# Uploads region (single line)
u1, u2 = st.columns([2,1])
with u1:
    ppt = st.file_uploader("Upload PPTX (.pptx)", type=["pptx"])
with u2:
    face = st.file_uploader("Upload face video/image", type=["mp4","mov","avi","jpg","jpeg","png"])

# quick sample path display (dev)
st.caption(f"Sample local file (dev): {SAMPLE_LOCAL_PATH}")

# handle PPT upload: extract slides and render images
if ppt:
    ppt_bytes = ppt.read()
    slides = extract_slides_text(ppt_bytes)
    st.session_state["slides_text"] = slides
    # tmp folder for artifacts
    if not st.session_state["tmp_root"]:
        st.session_state["tmp_root"] = tempfile.mkdtemp(prefix="visla_")
    tmp = st.session_state["tmp_root"]
    # render slide images if not present
    imgs = []
    for i, s in enumerate(slides, start=1):
        img_path = os.path.join(tmp, f"slide_{i}.png")
        if not os.path.exists(img_path):
            render_slide_image(s or " ", img_path)
        imgs.append(img_path)
    st.session_state["slide_imgs"] = imgs
    # init videos list
    if len(st.session_state.get("slide_videos", [])) != len(slides):
        st.session_state["slide_videos"] = [None] * len(slides)
else:
    st.info("Upload a PPTX to start.")
    st.stop()

# thumbnails sidebar: clickable
with st.sidebar:
    st.markdown("### Slides")
    for i, img in enumerate(st.session_state["slide_imgs"], start=1):
        key = f"thumb_{i}"
        cols = st.columns([1,3])
        with cols[0]:
            # small clickable image with button
            if st.button("", key=f"btn_{i}"):
                st.session_state["selected"] = i-1
        with cols[1]:
            # highlight selected
            if i-1 == st.session_state["selected"]:
                st.image(img, width=190, caption=f"Slide {i}", output_format="PNG")
            else:
                st.image(img, width=160, caption=f"Slide {i}", output_format="PNG")

# MAIN preview: selected slide + PiP (auto-play if video exists)
sel = st.session_state["selected"]
slide_img = st.session_state["slide_imgs"][sel]
slide_text = st.session_state["slides_text"][sel] or "(no text)"

colA, colB = st.columns([3,1])
with colA:
    st.markdown(f"### Slide {sel+1}")
    img_b64 = file_b64(slide_img)
    html = f"""
    <div class="slide-frame" style="position:relative; max-width:1100px;">
      <img src="data:image/png;base64,{img_b64}" style="width:100%; display:block;" />
    """
    vid_path = st.session_state["slide_videos"][sel] if len(st.session_state["slide_videos"])>sel else None
    if vid_path and os.path.exists(vid_path):
        vid_b64 = file_b64(vid_path)
        html += f"""
        <div class="pip-circle">
            <video autoplay muted controls>
                <source src="data:video/mp4;base64,{vid_b64}" type="video/mp4">
            </video>
        </div>
        """
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)
    st.markdown("**Slide text:**")
    st.write(slide_text)

with colB:
    st.markdown("### Status")
    total = len(st.session_state["slides_text"])
    gen_count = len([v for v in st.session_state["slide_videos"] if v])
    st.write(f"Slides: {total}  •  Generated: {gen_count}")
    if gen_count > 0:
        if st.button("Play combined lecture (if exists)"):
            final_path = os.path.join(st.session_state["tmp_root"], "final_lecture.mp4")
            if os.path.exists(final_path):
                st.video(open(final_path,"rb").read())
            else:
                st.info("Final lecture file not created yet. Press the 'Generate Full PPT With Avatar' button.")

# If user requested full generation (single button)
if st.session_state.get("do_generate_all"):
    if not face:
        st.error("Please upload face video/image before generating the full PPT.")
    else:
        tmp = st.session_state["tmp_root"]
        st.info("Generating avatar videos for all slides. This will run Wav2Lip for each slide — it can take time.")
        progress = st.progress(0)
        slides_count = len(st.session_state["slides_text"])
        generated_videos = []
        for i, slide_text in enumerate(st.session_state["slides_text"], start=1):
            progress.progress((i-1)/slides_count)
            # if already generated, reuse
            if st.session_state["slide_videos"][i-1]:
                generated_videos.append(st.session_state["slide_videos"][i-1])
                continue
            # create audio
            audio_path = os.path.join(tmp, f"slide_{i}.wav")
            text_to_wav_gtts(slide_text or " ", audio_path)
            # save face file for this job
            face_local = os.path.join(tmp, f"face_{uuid.uuid4().hex}_{face.name}")
            with open(face_local, "wb") as f:
                f.write(face.getbuffer())
            out_vid = os.path.join(tmp, f"avatar_slide_{i}.mp4")
            try:
                run_wav2lip_cli(face_local, audio_path, out_vid)
                st.session_state["slide_videos"][i-1] = out_vid
                generated_videos.append(out_vid)
            except subprocess.CalledProcessError as e:
                st.error(f"Wav2Lip failed on slide {i}: {e}")
            except Exception as e:
                st.error(f"Error on slide {i}: {e}")
            progress.progress(i/slides_count)
        st.success("Per-slide avatar generation complete (where possible). Now concatenating into final lecture...")
        # combine into final lecture
        final_out = os.path.join(tmp, "final_lecture.mp4")
        try:
            concat_videos_ffmpeg(generated_videos, final_out)
            st.success("Final lecture created.")
            st.session_state["final_lecture"] = final_out
            st.video(open(final_out,"rb").read())
            st.download_button("Download final lecture", open(final_out,"rb").read(), file_name="final_lecture.mp4", mime="video/mp4")
        except subprocess.CalledProcessError as e:
            st.error(f"FFmpeg concat failed: {e}")

# end
st.caption(f"Working folder: {st.session_state.get('tmp_root','(none)')}  •  sample local file: {SAMPLE_LOCAL_PATH}")
