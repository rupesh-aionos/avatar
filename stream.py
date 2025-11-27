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
import PyPDF2


# ======================================================
# Helper: Extract text from PDF (bytes)
# ======================================================
def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    reader = PyPDF2.PdfReader(BytesIO(pdf_bytes))
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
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

    checkpoint = "checkpoints/wav2lip.pth"  # adjust if needed

    cmd = [
        "python", "inference.py",
        "--checkpoint_path", checkpoint,
        "--face", face_path,
        "--audio", audio_path,
        "--outfile", output_file
    ]

    subprocess.run(cmd, check=True)
    return output_file


# ======================================================
# PDF preview
# ======================================================
def pdf_bytes_to_iframe_html(pdf_bytes: bytes, height: int = 750) -> str:
    pdf_b64 = base64.b64encode(pdf_bytes).decode()
    return f"""
        <iframe src="data:application/pdf;base64,{pdf_b64}"
        width="100%" height="{height}px"
        style="border:none; border-radius:10px;">
        </iframe>
    """


# ======================================================
# LOGIN PAGE
# ======================================================
def login_page():
    st.title("🔐 Login to Continue")

    method = st.radio("Choose login method:", ["Default Login", "Google Login"])

    # ---------------- Default Login ----------------
    if method == "Default Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            if username == "admin" and password == "password@123":
                st.session_state["logged_in"] = True
                st.session_state["username"] = "admin"
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid username or password.")

    # ---------------- Google Login ----------------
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
                st.write("Login using Google account:")
                authenticator.login()
            else:
                st.session_state["logged_in"] = True
                st.session_state["username"] = st.session_state["user_info"]["name"]
                st.success("Google login successful!")
                st.rerun()

        except Exception as e:
            st.error("Google login setup missing or incorrect.")
            st.error(str(e))


# ======================================================
# MAIN APP START
# ======================================================
st.set_page_config(layout="wide", page_title="PDF → Talking Avatar")

# Initialise login state
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# If not logged in → show login page
if not st.session_state["logged_in"]:
    login_page()
    st.stop()

# Logout button
st.sidebar.success(f"Logged in as: {st.session_state.get('username', 'User')}")
if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()


# ======================================================
# Original App UI (unchanged)
# ======================================================
st.title("📄 PDF → Talking Avatar (Wav2Lip)")
st.write("Upload a PDF and a face video/image — the avatar will read your PDF and speak it.")

pdf_file = st.file_uploader("Upload PDF", type=["pdf"])
face_file = st.file_uploader("Upload Face Video/Image", type=["mp4", "avi", "mov", "jpg", "png", "jpeg"])

# Save PDF bytes
if pdf_file:
    st.session_state["pdf_bytes"] = pdf_file.read()

st.subheader("📄 PDF (Video Overlay Appears on Top)")
st.markdown("<div style='position:relative;'>", unsafe_allow_html=True)

if "pdf_bytes" in st.session_state:
    pdf_html = pdf_bytes_to_iframe_html(st.session_state["pdf_bytes"])
    st.markdown(pdf_html, unsafe_allow_html=True)
else:
    st.info("Please upload a PDF.")

overlay_placeholder = st.empty()

st.markdown("</div>", unsafe_allow_html=True)


# ======================================================
# GENERATE BUTTON
# ======================================================
if st.button("Generate Talking Avatar"):
    if "pdf_bytes" not in st.session_state:
        st.error("Upload a PDF first.")
        st.stop()

    if not face_file:
        st.error("Upload a face video/image.")
        st.stop()

    try:
        with st.spinner("Extracting text from PDF..."):
            text = extract_text_from_pdf_bytes(st.session_state["pdf_bytes"])
            if not text:
                st.error("No readable text in PDF.")
                st.stop()

        temp_dir = tempfile.mkdtemp()
        audio_path = os.path.join(temp_dir, "tts.wav")

        with st.spinner("Converting text to speech..."):
            text_to_wav(text, audio_path)

        with st.spinner("Saving face media..."):
            face_path = os.path.join(temp_dir, face_file.name)
            with open(face_path, "wb") as f:
                f.write(face_file.getbuffer())

        with st.spinner("Running Wav2Lip..."):
            output_video_path = run_wav2lip(face_path, audio_path)

        st.success("Avatar generated!")
        st.session_state["generated_video"] = output_video_path

    except Exception as e:
        st.error(f"Error: {e}")


# ======================================================
# OVERLAY VIDEO
# ======================================================
if "generated_video" in st.session_state:
    with open(st.session_state["generated_video"], "rb") as f:
        vid_bytes = f.read()

    vid_b64 = base64.b64encode(vid_bytes).decode()

    overlay_html = f"""
    <div style="
        position:absolute;
        bottom:25px;
        right:25px;
        width:360px;
        height:240px;
        z-index:9999;
        background: rgba(0,0,0,0.3);
        border-radius:12px;
        backdrop-filter: blur(6px);
        padding:5px;
    ">
        <video width="100%" height="100%" controls style="border-radius:10px;">
            <source src="data:video/mp4;base64,{vid_b64}" type="video/mp4">
        </video>
    </div>
    """
    overlay_placeholder.markdown(overlay_html, unsafe_allow_html=True)

    st.download_button(
        "Download Talking Avatar Video",
        vid_bytes,
        file_name="talking_avatar.mp4",
        mime="video/mp4",
    )
