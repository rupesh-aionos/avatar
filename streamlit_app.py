import streamlit as st
from streamlit_google_auth import Authenticate
import tempfile
import os
import subprocess
import uuid

# Default credentials
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "password"

def main():
    st.title("Wav2Lip Lip Sync Generator")

    # Check if user is logged in
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.username = None

    if not st.session_state.logged_in:
        login_page()
        return

    st.write(f"Welcome, {st.session_state.username}!")

    # Logout button
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.rerun()

    # File upload section
    st.header("Upload Files")
    face_file = st.file_uploader("Upload Face Video/Image", type=["mp4", "avi", "mov", "jpg", "png", "jpeg"])
    audio_file = st.file_uploader("Upload Audio File", type=["wav", "mp3", "aac", "m4a"])

    if st.button("Generate Lip Sync Video"):
        if not face_file or not audio_file:
            st.error("Please upload both face and audio files.")
            return

        with st.spinner("Processing... This may take a few minutes."):
            # Save uploaded files temporarily
            temp_dir = tempfile.mkdtemp()
            face_path = os.path.join(temp_dir, f"{uuid.uuid4()}_{face_file.name}")
            audio_path = os.path.join(temp_dir, f"{uuid.uuid4()}_{audio_file.name}")

            with open(face_path, "wb") as f:
                f.write(face_file.getbuffer())
            with open(audio_path, "wb") as f:
                f.write(audio_file.getbuffer())

            # Run inference
            try:
                output_path = run_inference(face_path, audio_path)
                st.success("Lip sync video generated successfully!")

                # Display the video
                st.header("Result Video")
                st.video(output_path)

                # Provide download link
                with open(output_path, "rb") as f:
                    st.download_button(
                        label="Download Video",
                        data=f,
                        file_name="lipsynced_video.mp4",
                        mime="video/mp4"
                    )

            except Exception as e:
                st.error(f"An error occurred: {str(e)}")

def login_page():
    st.header("Login")

    # Login method selection
    login_method = st.radio("Choose login method:", ["Default Credentials", "Google Login"])

    if login_method == "Default Credentials":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Login"):
            if username == DEFAULT_USERNAME and password == DEFAULT_PASSWORD:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid credentials")

    elif login_method == "Google Login":
        # Google OAuth Login
        try:
            authenticator = Authenticate(
                secret_credentials_path='google_credentials.json',
                cookie_name='my_cookie_name',
                cookie_key='this_is_secret',
                redirect_uri='http://localhost:8502',
            )

            authenticator.check_authentification()

            if not st.session_state.get('connected', False):
                st.write("Please log in with Google to continue.")
                authenticator.login()
            else:
                st.session_state.logged_in = True
                st.session_state.username = st.session_state['user_info']['name']
                st.success("Google login successful!")
                st.rerun()
        except Exception as e:
            st.error(f"Google login setup incomplete. Please configure google_credentials.json with valid credentials. Error: {str(e)}")

def run_inference(face_path, audio_path):
    output_filename = f"{uuid.uuid4()}_result.mp4"
    output_path = os.path.join("temp", output_filename)

    # Ensure temp directory exists
    os.makedirs("temp", exist_ok=True)

    # Path to checkpoint (assuming it's in Wav2Lip/checkpoints/)
    checkpoint_path = "checkpoints/wav2lip.pth"

    # Command to run inference.py
    command = [
        "python", "inference.py",
        "--checkpoint_path", checkpoint_path,
        "--face", face_path,
        "--audio", audio_path,
        "--outfile", output_path
    ]

    try:
        subprocess.run(command, check=True, cwd=".")
        return output_path
    except subprocess.CalledProcessError as e:
        raise Exception(f"Inference failed: {e}")

if __name__ == "__main__":
    main()
