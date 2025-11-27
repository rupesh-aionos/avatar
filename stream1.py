import streamlit as st
from streamlit_google_auth import Authenticate
import tempfile
import os
import subprocess
import uuid
import base64
from io import BytesIO
from gtts import gTTS
from pydub import AudioSegment
from pptx import Presentation  # NEW


# ======================================================
# Helper: Extract text from PPT (bytes)
# ======================================================
def extract_text_from_ppt_bytes(ppt_bytes: bytes) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pptx") as tmp:
        tmp.write(ppt_bytes)
        tmp_path = tmp.name

    prs = Presentation(tmp_path)
    text_parts = []

    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                if shape.text.strip():
                    text_parts.append(shape.text.strip())

    os.remove(tmp_path)
    return "\n".join(text_parts).strip()


# ======================================================
# Helper: Text → WAV using gTTS
# ======================================================
def text_to_wav(text: str, out_wav_path: str):
    tts = gTTS(text=text, lang="en")
    tmp_mp3 = out_wav_path + ".mp3"
    tts.save(tmp_mp3)

    audio = AudioSegment.from_mp3(tmp_mp3)
    audio.export(out_wav_path, format="wav")

    os.remove(tmp_mp3)


# ======================================================
# Helper: Run Wav2Lip inference
# ======================================================
def run_wav2lip(face_path: str, audio_path: str) -> str:
    os.makedirs("temp", exist_ok=True)
    output_file = os.path.join("temp", f"{uuid.uuid4()}_result.mp4")

    checkpoint = "checkpoints/wav2lip.pth"

    cmd = [
        "python", "inference.py",
        "--checkpoint_path", checkpoint,
        "--face", face_path,
        "--audio", audio_path,
        "--outfile", output_file
    ]

    subprocess.run(cmd, check=True)
    return output_file


# ========= LOGIN PAGE ==========
def login_page():
    st.title("🔐 Login to Continue")

    method = st.radio("Choose login method:", ["Default Login", "Google Login"])

    # Default Login
    if method == "Default Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            if username == "admin" and password == "password@123":
                st.session_state["logged_in"] = True
                st.session_state["username"] = "admin"
                st.rerun()
            else:
                st.error("Invalid credentials")

    else:
        try:
            authenticator = Authenticate(
                secret_credentials_path='google_credentials.json',
                cookie_name='streamlit_auth',
                cookie_key='supersecret',
                redirect_uri='http://localhost:8501'
            )

            authenticator.check_authentification()

            if not st.session_state.get("connected", False):
                st.write("Login using Google")
                authenticator.login()
            else:
                st.session_state["logged_in"] = True
                st.session_state["username"] = st.session_state["user_info"]["name"]
                st.rerun()

        except:
            st.error("Google login not configured")


# ======================================================
# MAIN APP
# ======================================================
st.set_page_config(layout="wide", page_title="PPT → Talking Avatar")

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    login_page()
    st.stop()

st.sidebar.write(f"Logged in as {st.session_state['username']}")
if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()


# ======================================================
# UI START
# ======================================================
st.title("🎤 PPT → Talking Avatar (Wav2Lip)")
st.write("Upload a PowerPoint (.pptx) and a face video/image — the avatar will teach your slides.")


ppt_file = st.file_uploader("Upload PPT File", type=["pptx"])
face_file = st.file_uploader("Upload Face Video/Image", type=["mp4", "avi", "mov", "jpg", "png", "jpeg"])


# Store PPT bytes
if ppt_file:
    st.session_state["ppt_bytes"] = ppt_file.read()


# PPT Display
st.subheader("📊 PPT Content")
if "ppt_bytes" in st.session_state:
    st.success("PPT Uploaded Successfully")
else:
    st.info("Please upload a PPT file.")


# Placeholder for video overlay
overlay_placeholder = st.empty()


# ======================================================
# GENERATE BUTTON
# ======================================================
if st.button("Generate Talking Avatar"):
    if "ppt_bytes" not in st.session_state:
        st.error("Upload a PPT first.")
        st.stop()

    if not face_file:
        st.error("Upload a face video/image.")
        st.stop()

    try:
        with st.spinner("Extracting text from PPT..."):
            text = extract_text_from_ppt_bytes(st.session_state["ppt_bytes"])
            if not text:
                st.error("PPT has no readable text.")
                st.stop()

        temp_dir = tempfile.mkdtemp()
        audio_path = os.path.join(temp_dir, "tts.wav")

        with st.spinner("Converting text to speech..."):
            text_to_wav(text, audio_path)

        face_path = os.path.join(temp_dir, face_file.name)
        with open(face_path, "wb") as f:
            f.write(face_file.getbuffer())

        with st.spinner("Running Wav2Lip..."):
            output_video_path = run_wav2lip(face_path, audio_path)

        st.session_state["generated_video"] = output_video_path
        st.success("Avatar Generated!")

    except Exception as e:
        st.error(f"Error: {e}")


# ======================================================
# SHOW VIDEO
# ======================================================
if "generated_video" in st.session_state:
    with open(st.session_state["generated_video"], "rb") as f:
        vid_bytes = f.read()

    st.video(vid_bytes)

    st.download_button(
        "Download Talking Avatar Video",
        vid_bytes,
        file_name="talking_avatar.mp4",
        mime="video/mp4"
    )
