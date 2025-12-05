# app.py
import os
import tempfile
import uuid
import subprocess
import logging
from io import BytesIO

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

import requests
from gtts import gTTS
from pydub import AudioSegment
import PyPDF2
from pptx import Presentation
import fitz  # PyMuPDF
import moviepy.config as mp_config
mp_config.change_settings({"IMAGEMAGICK_BINARY": None})

from moviepy.editor import VideoFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips, ColorClip

# -----------------------------------------------------------------------------
# APP + LOGGING
# -----------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)

LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
logger = logging.getLogger("pdf-avatar")


# -----------------------------------------------------------------------------
# PDF TEXT EXTRACTION (SAFE)
# -----------------------------------------------------------------------------
def extract_full_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    logger.info("Extracting text from PDF...")
    reader = PyPDF2.PdfReader(BytesIO(pdf_bytes))
    parts = []

    for i, page in enumerate(reader.pages):
        try:
            t = page.extract_text()
            if t:
                parts.append(t.strip())
        except Exception as e:
            logger.warning(f"PDF page {i} text extract failed: {e}")

    text = "\n".join(parts).strip()
    logger.info("Text extracted, length=%d", len(text))
    return text


# -----------------------------------------------------------------------------
# PDF → IMAGES using PyMuPDF (NO POPPLER REQUIRED)
# -----------------------------------------------------------------------------
def convert_pdf_to_images_pymupdf(pdf_bytes, temp_dir):
    logger.info("Converting PDF → images using PyMuPDF...")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    paths = []
    for i in range(len(doc)):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x scale

        img_path = os.path.join(temp_dir, f"page_{i}.png")
        pix.save(img_path)

        paths.append(img_path)
        logger.info(f"Rendered page {i+1}/{len(doc)} to {img_path}")

    return paths


# -----------------------------------------------------------------------------
# GROQ Summarization (OpenAI-compatible)
# -----------------------------------------------------------------------------
def summarize_text_with_groq_llm(text: str, api_key: str) -> str:
    logger.info("Calling Groq summarizer...")

    if not api_key:
        raise Exception("GROQ_API_KEY not set")

    url = "https://api.groq.com/openai/v1/chat/completions"

    payload = {
    "model": "llama-3.1-8b-instant",
    "messages": [
        {
            "role": "system",
            "content": (
                "Produce a clear, concise summary of the provided content. "
                "Write it in a natural speaking pace — short, smooth sentences that sound good when spoken. "
                "Do NOT include phrases like 'here is the summary', '20–30 seconds', "
                "'explanation', 'narration', or anything similar. "
                "Only output the summary text."
            )
        },
        {
            "role": "user",
            "content": f"Summarize this content:\n\n{text}"
        }
    ],
    "max_tokens": 450,
    "temperature": 0.3
}


    resp = requests.post(url,
                         headers={"Authorization": f"Bearer {api_key}",
                                  "Content-Type": "application/json"},
                         json=payload,
                         timeout=60)

    logger.info("Groq status: %s", resp.status_code)
    if resp.status_code != 200:
        logger.error("Groq error: %s", resp.text)
        raise Exception(f"Groq error: {resp.text}")

    return resp.json()["choices"][0]["message"]["content"].strip()


import requests
import os

import os
from time import sleep
from gtts import gTTS

import os
import logging
import requests
from time import sleep
import edge_tts
from gtts import gTTS

logger = logging.getLogger(__name__)

class CustomTTSClient:
    def __init__(self, timeout=90, retries=2):
        self.timeout = timeout
        self.retries = retries

    # -------------------------------
    # MAIN TTS (EDGE-TTS - GENDER BASED VOICE)
    # -------------------------------
    async def _edge_generate(self, text, language, gender, out_path):
        voice_map = {
            ("en", "male"): "en-IN-PrabhatNeural",
            ("en", "female"): "en-IN-NeerjaNeural",
            ("hi", "male"): "hi-IN-MadhurNeural",
            ("hi", "female"): "hi-IN-SwaraNeural",
            ("te", "male"): "te-IN-MohanNeural",
            ("te", "female"): "te-IN-ShrutiNeural",
            ("ta", "male"): "ta-IN-ValluvarNeural",
            ("ta", "female"): "ta-IN-PallaviNeural",
        }

        lang_key = language.split("-")[0].lower()
        gender_key = gender.lower()
        voice = voice_map.get((lang_key, gender_key), "en-US-GuyNeural")  # default to male if not found
        logger.info(f"Using EDGE-TTS voice → {voice} for {lang_key}-{gender_key}")

        # 💥 FIX: force mp3 because Edge-TTS always outputs mp3 internally
        mp3_path = out_path.replace(".wav", ".mp3")

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(mp3_path)

        logger.info(f"EDGE-TTS audio saved (mp3): {mp3_path}")

        # Convert mp3 → wav for Wav2Lip
        audio = AudioSegment.from_mp3(mp3_path)
        audio.export(out_path, format="wav")
        logger.info(f"Converted MP3 → WAV: {out_path}")


    # -------------------------------
    # FALLBACK TTS (gTTS)
    # -------------------------------
    def _fallback_generate(self, text, language, out_path):
        logger.warning("Falling back to gTTS...")

        tts = gTTS(text=text, lang=language)
        tts.save(out_path)

        logger.info(f"gTTS fallback saved audio: {out_path}")

    # -------------------------------
    # PUBLIC METHOD CALLED BY APP
    # -------------------------------
    def generate(self, text, language, gender, out_path):
        """
        Tries Edge-TTS first; if it fails, uses gTTS.
        """
        logger.info(f"Generating TTS with EDGE-TTS (timeout={self.timeout}, retries={self.retries})")

        # Attempt Edge TTS multiple times
        for attempt in range(1, self.retries + 2):
            try:
                import asyncio
                asyncio.run(self._edge_generate(text, language, gender, out_path))
                logger.info(f"EDGE-TTS success on attempt {attempt}")
                return
            except Exception as e:
                logger.error(f"EDGE-TTS attempt {attempt} failed → {e}")
                if attempt <= self.retries:
                    sleep(1)

        # If all fail → Fallback
        self._fallback_generate(text, language, out_path)


# Replace the old text_to_wav function with usage of CustomTTSClient instance
tts_client = CustomTTSClient()


# -----------------------------------------------------------------------------
# Wav2Lip (subprocess with logs)
# -----------------------------------------------------------------------------
def run_wav2lip(face_path, audio_path):
    logger.info("Running Wav2Lip...")

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    inference = os.path.join(repo_root, "inference.py")
    checkpoint = os.path.join(repo_root, "checkpoints", "wav2lip.pth")

    if not os.path.exists(inference):
        raise Exception("inference.py not found")
    if not os.path.exists(checkpoint):
        raise Exception("wav2lip.pth not found")

    out_dir = tempfile.mkdtemp(prefix="wav2lip_out_")
    out_video = os.path.join(out_dir, f"{uuid.uuid4().hex}_result.mp4")

    cmd = [
        "python",
        inference,
        "--checkpoint_path", checkpoint,
        "--face", face_path,
        "--audio", audio_path,
        "--outfile", out_video
    ]

    logger.info("CMD: %s", " ".join(cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    stdout, stderr = proc.communicate()

    logger.info("Wav2Lip stdout:\n%s", stdout[:2000])
    logger.error("Wav2Lip stderr:\n%s", stderr[:2000])

    if proc.returncode != 0:
        raise Exception("Wav2Lip failed, see stderr above")

    logger.info(f"Wav2Lip OK -> {out_video}")
    return out_video


# -----------------------------------------------------------------------------
# /pdf-avatar endpoint
# -----------------------------------------------------------------------------
@app.route("/pdf-avatar", methods=["POST"])
def pdf_avatar():
    logger.info("=== /pdf-avatar ===")

    temp = tempfile.mkdtemp(prefix="pdf_avatar_")
    logger.info("Temp: %s", temp)

    try:
        if "pdf" not in request.files or "face" not in request.files:
            return jsonify({"error": "Missing PDF or face"}), 400

        pdf_bytes = request.files["pdf"].read()
        face_file = request.files["face"]

        logger.info("PDF bytes: %d", len(pdf_bytes))

        # -----------------------------------------------------------
        # 1. Extract text
        # -----------------------------------------------------------
        text = extract_full_text_from_pdf_bytes(pdf_bytes)
        if not text:
            return jsonify({"error": "No text in PDF"}), 400

        # -----------------------------------------------------------
        # 2. Groq summarize
        # -----------------------------------------------------------
        groq_key = os.getenv("GROQ_API_KEY")
        summary = summarize_text_with_groq_llm(text, groq_key)
        logger.info("Summary length: %d", len(summary))

        # -----------------------------------------------------------
        # 3. Save face
        # -----------------------------------------------------------
        face_path = os.path.join(temp, face_file.filename)
        face_file.save(face_path)

        # -----------------------------------------------------------
        # 4. TTS
        # -----------------------------------------------------------
        gender = request.form.get("gender", "male").lower()
        logger.info(f"Received gender parameter: {gender}")
        audio_path = os.path.join(temp, "summary.wav")
        tts_client.generate(summary, "en", gender, audio_path)

        # -----------------------------------------------------------
        # 5. Wav2Lip
        # -----------------------------------------------------------
        avatar_video = run_wav2lip(face_path, audio_path)

        # -----------------------------------------------------------
        # 6. Convert PDF → Images (NO POPPLER)
        # -----------------------------------------------------------
        page_images = convert_pdf_to_images_pymupdf(pdf_bytes, temp)
        logger.info("PDF pages rendered: %d", len(page_images))

        # -----------------------------------------------------------
        # 7. Build final video
        # -----------------------------------------------------------
        avatar_clip = VideoFileClip(avatar_video)
        duration = avatar_clip.duration

        per_page = duration / len(page_images)

        page_clips = [ImageClip(p).set_duration(per_page) for p in page_images]
        bg = concatenate_videoclips(page_clips)

        avatar_small = avatar_clip.resize(height=int(avatar_clip.h * 1))\
                                  .set_position(("right", "bottom"))

        final = CompositeVideoClip([bg, avatar_small])

        final_path = os.path.join(temp, "final.mp4")
        final.write_videofile(final_path, fps=24, codec="libx264", audio_codec="aac")

        return send_file(final_path, as_attachment=True,
                         download_name="pdf_avatar_summary.mp4")

    except Exception as e:
        logger.exception("Error in /pdf-avatar")
        return jsonify({"error": str(e), "temp_dir": temp}), 500


# -----------------------------------------------------------------------------
# /ppt-avatar (no change)
# -----------------------------------------------------------------------------
@app.route("/ppt-avatar", methods=["POST"])
def ppt_avatar():
    logger.info("=== /ppt-avatar enhanced ===")

    temp_dir = tempfile.mkdtemp(prefix="ppt_avatar_")
    logger.info(f"Temp dir for ppt_avatar: {temp_dir}")

    try:
        if "ppt" not in request.files or "face" not in request.files:
            return jsonify({"error": "Missing PPT or face file"}), 400

        ppt_file = request.files["ppt"]
        face_file = request.files["face"]
        ppt_bytes = ppt_file.read()

        tmp_ppt_path = os.path.join(temp_dir, f"{uuid.uuid4().hex}.pptx")
        with open(tmp_ppt_path, "wb") as f:
            f.write(ppt_bytes)

        prs = Presentation(tmp_ppt_path)

        slide_texts = []
        for slide in prs.slides:
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text.strip())
            slide_texts.append("\n".join(slide_text))

        # os.remove(tmp_ppt_path)  # Removed to fix PackageNotFoundError on slide image generation

        # Summarize each slide text using Groq LLM
        groq_key = os.getenv("GROQ_API_KEY")
        if not groq_key:
            return jsonify({"error": "GROQ_API_KEY not set"}), 500

        summarized_texts = []
        for idx, text in enumerate(slide_texts):
            if text:
                logger.info(f"Summarizing slide {idx+1} text length: {len(text)}")
                summary = summarize_text_with_groq_llm(text, groq_key)
                summarized_texts.append(summary)
            else:
                summarized_texts.append("")

        if all(not s for s in summarized_texts):
            return jsonify({"error": "No text to summarize in PPT slides"}), 400

        # Generate TTS wav segments per summarized slide text
        gender = request.form.get("gender", "male").lower()
        logger.info(f"Received gender parameter: {gender}")
        tts_files = []
        durations = []
        for i, summary in enumerate(summarized_texts):
            tts_path = os.path.join(temp_dir, f"tts_slide_{i}.wav")
            if summary.strip():
                tts_client.generate(summary, "en", gender, tts_path)
                audio_seg = AudioSegment.from_wav(tts_path)
                durations.append(audio_seg.duration_seconds)
                tts_files.append(tts_path)
            else:
                # Empty slides get zero duration
                durations.append(0)
                tts_files.append(None)

        # Concatenate TTS wav segments into single wav and record durations
        combined_audio = AudioSegment.silent(duration=0)
        segment_times = []
        current_time = 0.0
        for tts_path in tts_files:
            if tts_path:
                seg = AudioSegment.from_wav(tts_path)
                combined_audio += seg
                segment_times.append((current_time, current_time + seg.duration_seconds))
                current_time += seg.duration_seconds
            else:
                # Empty segment still record time but no audio
                segment_times.append((current_time, current_time))
        combined_audio_path = os.path.join(temp_dir, "combined_tts.wav")
        combined_audio.export(combined_audio_path, format="wav")

        # Save face file
        face_path = os.path.join(temp_dir, face_file.filename)
        face_file.save(face_path)

        # Run Wav2Lip on combined audio and face video/image
        avatar_video_path = run_wav2lip(face_path, combined_audio_path)

    except Exception as e:
        logger.exception("Error in /ppt-avatar")
        return jsonify({"error": str(e), "temp_dir": temp_dir}), 500

    # Proceed to build final video with slide images and overlay avatar video
    try:
        slide_images = ppt_to_images(tmp_ppt_path, temp_dir) or []
        logger.info(f"PPT slides rendered: {len(slide_images)}")

        avatar_clip = VideoFileClip(avatar_video_path)
        duration = avatar_clip.duration

        per_slide_duration = duration / len(slide_images) if slide_images else duration

        slide_clips = [ImageClip(img).set_duration(per_slide_duration) for img in slide_images]
        bg = concatenate_videoclips(slide_clips)

        avatar_small = avatar_clip.resize(height=int(avatar_clip.h * 0.6)).set_position(("right", "bottom"))

        final_video = CompositeVideoClip([bg, avatar_small])

        final_output_path = os.path.join(temp_dir, "final_ppt_avatar.mp4")
        final_video.write_videofile(final_output_path, fps=24, codec="libx264", audio_codec="aac")

        return send_file(final_output_path, as_attachment=True, download_name="ppt_avatar_summary.mp4")

    except Exception as e:
        logger.exception("Error during final video build in /ppt-avatar")
        return jsonify({"error": str(e), "temp_dir": temp_dir}), 500


# -----------------------------------------------------------------------------
@app.route("/text-avatar", methods=["POST"])
def text_avatar():
    logger.info("=== /text-avatar ===")

    temp = tempfile.mkdtemp(prefix="text_avatar_")
    logger.info("Temp: %s", temp)

    try:
        if "face" not in request.files or "text" not in request.form:
            return jsonify({"error": "Missing face or text"}), 400

        face_file = request.files["face"]
        text = request.form["text"].strip()
        if not text:
            return jsonify({"error": "Text cannot be empty"}), 400

        logger.info("Text length: %d", len(text))

        # -----------------------------------------------------------#
        # 1. Save face
        # -----------------------------------------------------------#
        face_path = os.path.join(temp, face_file.filename)
        face_file.save(face_path)

        # -----------------------------------------------------------#
        # 2. TTS directly from provided text
        # -----------------------------------------------------------#
        gender = request.form.get("gender", "male").lower()
        logger.info(f"Received gender parameter: {gender}")
        audio_path = os.path.join(temp, "text.wav")
        tts_client.generate(text, "en", gender, audio_path)

        # -----------------------------------------------------------#
        # 3. Wav2Lip
        # -----------------------------------------------------------#
        avatar_video = run_wav2lip(face_path, audio_path)

        # -----------------------------------------------------------#
        # 4. Resize the video to smaller dimensions for frontend display
        # -----------------------------------------------------------#
        avatar_clip = VideoFileClip(avatar_video)
        resized_clip = avatar_clip.resize(width=640, height=480)
        resized_path = os.path.join(temp, "resized_text_avatar.mp4")
        resized_clip.write_videofile(resized_path, fps=24, codec="libx264", audio_codec="aac")

        return send_file(resized_path, as_attachment=True,
                         download_name="text_avatar.mp4")

    except Exception as e:
        logger.exception("Error in /text-avatar")
        return jsonify({"error": str(e), "temp_dir": temp}), 500


# -----------------------------------------------------------------------------
# /voice-avatar endpoint
# -----------------------------------------------------------------------------
@app.route("/voice-avatar", methods=["POST"])
def voice_avatar():
    logger.info("=== /voice-avatar ===")

    temp = tempfile.mkdtemp(prefix="voice_avatar_")
    logger.info("Temp: %s", temp)

    try:
        if "face" not in request.files or "audio" not in request.files:
            return jsonify({"error": "Missing face or audio file"}), 400

        face_file = request.files["face"]
        audio_file = request.files["audio"]

        logger.info("Audio file: %s", audio_file.filename)

        # -----------------------------------------------------------#
        # 1. Save face
        # -----------------------------------------------------------#
        face_path = os.path.join(temp, face_file.filename)
        face_file.save(face_path)

        # -----------------------------------------------------------#
        # 2. Save audio (convert to wav if needed)
        # -----------------------------------------------------------#
        audio_path = os.path.join(temp, "input_audio.wav")

        # Read the uploaded audio file
        audio_bytes = audio_file.read()

        # Convert to AudioSegment for processing
        audio_seg = AudioSegment.from_file(BytesIO(audio_bytes))

        # Export as WAV for Wav2Lip
        audio_seg.export(audio_path, format="wav")
        logger.info("Audio saved as WAV: %s", audio_path)

        # -----------------------------------------------------------#
        # 3. Wav2Lip
        # -----------------------------------------------------------#
        avatar_video = run_wav2lip(face_path, audio_path)

        # -----------------------------------------------------------#
        # 4. Create a simple background for the video
        # -----------------------------------------------------------#
        avatar_clip = VideoFileClip(avatar_video)

        # Create a colored background
        bg_clip = ColorClip(size=(640, 480), color=(0, 0, 0), duration=avatar_clip.duration)

        # Resize avatar to fit nicely on the background
        avatar_resized = avatar_clip.resize(height=400).set_position("center")

        # Composite the video
        final_clip = CompositeVideoClip([bg_clip, avatar_resized])

        final_path = os.path.join(temp, "voice_avatar.mp4")
        final_clip.write_videofile(final_path, fps=24, codec="libx264", audio_codec="aac")

        return send_file(final_path, as_attachment=True,
                         download_name="voice_avatar.mp4")

    except Exception as e:
        logger.exception("Error in /voice-avatar")
        return jsonify({"error": str(e), "temp_dir": temp}), 500


def ppt_to_images(ppt_path, dest_dir):
    """
    Convert PPT/PPTX → PDF using LibreOffice (cross-platform),
    then convert PDF → PNG images using PyMuPDF (fitz).
    """

    import os
    import subprocess
    import fitz  # PyMuPDF

    os.makedirs(dest_dir, exist_ok=True)

    # -------------------------------
    # Step 1: Convert PPT → PDF using LibreOffice
    # -------------------------------
    ppt_basename = os.path.basename(ppt_path)
    pdf_filename = os.path.splitext(ppt_basename)[0] + ".pdf"
    pdf_path = os.path.join(dest_dir, pdf_filename)

    try:
        # Use LibreOffice command line to convert PPT to PDF
        # Command: soffice --headless --convert-to pdf input.pptx --outdir output_dir
        cmd = [
            "soffice",
            "--headless",
            "--convert-to", "pdf",
            ppt_path,
            "--outdir", dest_dir
        ]

        logger.info(f"Running LibreOffice command: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode != 0:
            logger.error(f"LibreOffice stderr: {result.stderr}")
            raise RuntimeError(f"LibreOffice conversion failed: {result.stderr}")

    except subprocess.TimeoutExpired:
        raise RuntimeError("LibreOffice conversion timed out")
    except FileNotFoundError:
        raise RuntimeError("LibreOffice not found. Please install LibreOffice and ensure 'soffice' is in PATH")
    except Exception as e:
        raise RuntimeError(f"LibreOffice failed to convert PPT to PDF: {e}")

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not created: {pdf_path}")

    # -------------------------------
    # Step 2: Convert PDF → PNG images
    # -------------------------------
    doc = fitz.open(pdf_path)
    img_paths = []

    for page_index in range(len(doc)):
        page = doc.load_page(page_index)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # high quality

        img_path = os.path.join(dest_dir, f"slide_{page_index + 1}.png")
        pix.save(img_path)
        img_paths.append(img_path)

        logger.info(f"Rendered slide {page_index + 1}/{len(doc)} → {img_path}")

    return img_paths



# -----------------------------------------------------------------------------


# from google.oauth2 import id_token
# from google.auth.transport import requests as google_requests
# from flask import make_response

# @app.route("/auth/google", methods=["POST"])
# def auth_google():
#     try:
#         token = request.json.get("token")
#         if not token:
#             return jsonify({"success": False, "error": "Missing token"}), 400

#         # Specify the CLIENT_ID of the app that accesses the backend:
#         CLIENT_ID = "YOUR_GOOGLE_CLIENT_ID"  # MUST match frontend client id

#         # Verify the token with Google
#         id_info = id_token.verify_oauth2_token(token, google_requests.Request(), CLIENT_ID)

#         # Token is valid, get user info from token payload
#         user_id = id_info.get("sub")
#         email = id_info.get("email")
#         name = id_info.get("name")

#         # Here you can create a user session or JWT token if needed

#         return jsonify({"success": True, "user": {"id": user_id, "email": email, "name": name}})
#     except ValueError as e:
#         # Invalid token
#         return jsonify({"success": False, "error": str(e)}), 400
#     except Exception as e:
#         return jsonify({"success": False, "error": str(e)}), 500

from flask import Flask, request, jsonify
import google.oauth2.id_token
import google.auth.transport.requests

@app.route("/auth/google", methods=["POST"])
def auth_google():
    try:
        data = request.get_json()
        token = data.get("token")

        if not token:
            return jsonify({"success": False, "error": "Missing token"}), 400

        # Verify token
        request_adapter = google.auth.transport.requests.Request()
        id_info = google.oauth2.id_token.verify_oauth2_token(
            token,
            request_adapter,
            "<YOUR GOOGLE CLIENT ID>"
        )

        # id_info now contains user's Google profile
        # Example:
        # email = id_info["email"]
        # name = id_info["name"]

        return jsonify({"success": True, "user": id_info})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


if __name__ == "__main__":
    logger.info("Running server on http://127.0.0.1:5000")
    logger.info("Make sure GROQ_API_KEY is set.")
    app.run(debug=True, port=5000, use_reloader=False) 