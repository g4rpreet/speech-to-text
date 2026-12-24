"""Streamlit entry point for the Voice to Text web application."""

import base64
from datetime import datetime
from io import BytesIO

import speech_recognition as sr
import streamlit as st

import config
from modules import file_manager


st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon="🎙",
    layout="centered",
)

MAX_UPLOAD_SIZE_MB = 25
SUPPORTED_AUDIO_FORMATS = {"wav", "aiff", "aif", "flac"}


def initialize_state():
    if "transcript" not in st.session_state:
        st.session_state.transcript = ""
    if "transcript_editor" not in st.session_state:
        st.session_state.transcript_editor = st.session_state.transcript
    if "language" not in st.session_state:
        st.session_state.language = "English (US)"
    if "conversion_status" not in st.session_state:
        st.session_state.conversion_status = None
    if "conversion_message" not in st.session_state:
        st.session_state.conversion_message = ""


def apply_styles():
    st.html(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="st-"] {
    font-family: "Inter", ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.block-container {
    max-width: 800px;
    padding-top: 3rem;
    padding-bottom: 4rem;
}
button:focus-visible, input:focus-visible, textarea:focus-visible, [tabindex]:focus-visible {
    outline: 3px solid #4F46E5 !important;
    outline-offset: 3px !important;
}
[data-testid="stAudioInput"] > div:nth-child(2) {
    position: relative;
    justify-content: center;
}
[data-testid="stAudioInput"] > div:nth-child(2) > div:nth-child(2) {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
}
[data-testid="stAudioInput"] button[data-testid="stAudioInputActionButton"] {
    min-height: 64px;
    min-width: 64px;
    border: 2px solid #4F46E5;
    border-radius: 999px;
    background-color: transparent;
    color: #4F46E5;
}
[data-testid="stFileUploader"] section {
    border-radius: 16px;
}
[data-testid="stTextArea"] textarea {
    border-radius: 14px;
    line-height: 1.65;
}
[data-testid="stTabs"] button {
    min-height: 44px;
}
@media (max-width: 640px) {
    .block-container {
        padding: 1.5rem 1rem 3rem;
    }
    [data-testid="stAudioInput"] button[data-testid="stAudioInputActionButton"] {
        min-height: 72px;
        min-width: 72px;
    }
}
@media (prefers-color-scheme: dark) {
    [data-testid="stAudioInput"] button[data-testid="stAudioInputActionButton"] {
        border-color: #A5B4FC;
        color: #A5B4FC;
    }
    button:focus-visible, input:focus-visible, textarea:focus-visible, [tabindex]:focus-visible {
        outline-color: #A5B4FC !important;
    }
}
</style>
        """,
    )


def sync_transcript_editor():
    st.session_state.transcript = st.session_state.transcript_editor


def clear_transcript():
    st.session_state.transcript = ""
    st.session_state.transcript_editor = ""
    st.session_state.conversion_status = None
    st.session_state.conversion_message = ""


def format_transcript(text):
    text = text.strip()
    if not text:
        return ""
    text = text[0].upper() + text[1:]
    if text[-1] not in ".!?":
        text += "."
    return text


def recognize_audio(audio_bytes, language_code):
    recognizer = sr.Recognizer()
    recognizer.operation_timeout = config.RECOGNITION_TIMEOUT

    try:
        with sr.AudioFile(BytesIO(audio_bytes)) as source:
            audio = recognizer.record(source)
        return recognizer.recognize_google(audio, language=language_code)
    except sr.UnknownValueError:
        raise ValueError(
            "No speech detected, or it was too unclear to understand. "
            "Try a clearer recording with less background noise."
        )
    except sr.RequestError as error:
        raise ConnectionError(
            "The speech recognition service is unavailable. Check your internet "
            f"connection and try again. ({error})"
        )
    except Exception as error:
        raise ValueError(
            f"The audio format could not be read. Upload a WAV, AIFF, or FLAC file. ({error})"
        )


def render_sidebar():
    st.sidebar.title(config.APP_NAME)
    page = st.sidebar.radio(
        "Navigation",
        ["Speech to Text", "Saved Transcripts", "Settings", "About"],
        label_visibility="collapsed",
    )
    st.sidebar.caption(f"Version {config.APP_VERSION}")
    return page


def render_converter():
    st.title("Voice to Text")
    st.caption("Record or upload audio and turn it into text.")

    def transcribe(audio_source, source_name):
        if audio_source is None:
            if source_name == "recording":
                message = (
                    "No recording yet. Select the microphone, allow browser access, "
                    "and record a short clip."
                )
            else:
                message = (
                    "Choose an audio file first. Use WAV, AIFF, or FLAC, up to "
                    f"{MAX_UPLOAD_SIZE_MB} MB."
                )
            st.session_state.conversion_status = "error"
            st.session_state.conversion_message = message
            return

        if source_name == "upload":
            extension = audio_source.name.rsplit(".", 1)[-1].lower()
            if extension not in SUPPORTED_AUDIO_FORMATS:
                st.session_state.conversion_status = "error"
                st.session_state.conversion_message = (
                    "Unsupported file type. Upload a WAV, AIFF, or FLAC audio file."
                )
                return
            if audio_source.size > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
                st.session_state.conversion_status = "error"
                st.session_state.conversion_message = (
                    f"This file is too large. Choose an audio file under "
                    f"{MAX_UPLOAD_SIZE_MB} MB."
                )
                return

        language_code = config.LANGUAGES[st.session_state.language]
        st.session_state.conversion_status = None
        st.session_state.conversion_message = ""
        try:
            with st.spinner("Transcribing audio…"):
                recognized = recognize_audio(audio_source.getvalue(), language_code)
            recognized = format_transcript(recognized)
            current = st.session_state.transcript.strip()
            transcript = f"{current} {recognized}".strip() if current else recognized
            st.session_state.transcript = transcript
            st.session_state.transcript_editor = transcript
            st.session_state.conversion_status = "success"
            st.session_state.conversion_message = "Transcript ready. You can edit it below."
        except (ValueError, ConnectionError) as error:
            st.session_state.conversion_status = "error"
            st.session_state.conversion_message = str(error)

    with st.container(border=True):
        record_tab, upload_tab = st.tabs(["Record", "Upload"])
        with record_tab:
            if hasattr(st, "audio_input"):
                recording = st.audio_input(
                    "Record audio",
                    help="Select the microphone to start. Allow microphone access if your browser asks.",
                    key="audio_recording",
                )
                st.caption(
                    "If access is blocked, allow the microphone in your browser’s site settings and reload."
                )
                if st.button(
                    "Transcribe recording",
                    type="primary",
                    use_container_width=True,
                ):
                    transcribe(recording, "recording")
            else:
                st.warning(
                    "Microphone recording is unavailable in this Streamlit version. "
                    "Choose Upload instead."
                )

        with upload_tab:
            uploaded = st.file_uploader(
                "Choose an audio file",
                type=sorted(SUPPORTED_AUDIO_FORMATS),
                help=f"WAV, AIFF, or FLAC · up to {MAX_UPLOAD_SIZE_MB} MB",
                key="audio_upload",
            )
            st.caption(
                f"Supported formats: WAV, AIFF, FLAC · Maximum size: {MAX_UPLOAD_SIZE_MB} MB"
            )
            if st.button(
                "Transcribe upload",
                type="primary",
                use_container_width=True,
            ):
                transcribe(uploaded, "upload")

    language_column, _ = st.columns([1, 2])
    with language_column:
        st.selectbox(
            "Language",
            options=list(config.LANGUAGES.keys()),
            key="language",
        )

    if st.session_state.conversion_status == "success":
        st.success(st.session_state.conversion_message)
    elif st.session_state.conversion_status == "error":
        st.error(st.session_state.conversion_message)

    st.subheader("Transcript")
    st.text_area(
        "Transcript text",
        key="transcript_editor",
        height=220,
        placeholder="Your transcript will appear here. You can also type or edit it.",
        label_visibility="collapsed",
        on_change=sync_transcript_editor,
    )
    st.session_state.transcript = st.session_state.transcript_editor

    text = st.session_state.transcript
    word_count = len(text.split())
    st.caption(f"{word_count} {'word' if word_count == 1 else 'words'}")

    copy_column, download_column, save_column, clear_column = st.columns(4)
    with copy_column:
        encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
        st.components.v1.html(
            f"""
<button id="copy-transcript" type="button" aria-label="Copy transcript to clipboard">
  Copy
</button>
<span id="copy-status" role="status" aria-live="polite"></span>
<style>
  body {{ margin: 0; font-family: Inter, Arial, sans-serif; }}
  button {{
    min-height: 42px; width: 100%; padding: 0 14px; border: 1px solid #4f46e5;
    border-radius: 10px; background: transparent; color: #4f46e5;
    font: 600 14px Inter, Arial, sans-serif; cursor: pointer;
  }}
  button:focus-visible {{ outline: 3px solid #4f46e5; outline-offset: 2px; }}
  @media (prefers-color-scheme: dark) {{
    button {{ border-color: #a5b4fc; color: #a5b4fc; }}
    button:focus-visible {{ outline-color: #a5b4fc; }}
  }}
</style>
<script>
  const button = document.getElementById("copy-transcript");
  const status = document.getElementById("copy-status");
  const encoded = "{encoded}";
  const text = new TextDecoder().decode(Uint8Array.from(atob(encoded), c => c.charCodeAt(0)));
  button.addEventListener("click", async () => {{
    try {{
      await navigator.clipboard.writeText(text);
      status.textContent = "Copied";
    }} catch (error) {{
      const field = document.createElement("textarea");
      field.value = text;
      field.style.position = "fixed";
      field.style.opacity = "0";
      document.body.appendChild(field);
      field.select();
      const copied = document.execCommand("copy");
      field.remove();
      status.textContent = copied
        ? "Copied"
        : "Copy unavailable; select the transcript and copy it.";
    }}
  }});
</script>
            """,
            height=48,
            scrolling=False,
        )
    with download_column:
        st.download_button(
            "Download .txt",
            data=text,
            file_name="transcript.txt",
            mime="text/plain",
            use_container_width=True,
            disabled=not text.strip(),
        )
    with save_column:
        if st.button("Save", use_container_width=True, disabled=not text.strip()):
            try:
                path = file_manager.save_transcript(text)
                st.success(f"Saved {path.name}")
            except OSError as error:
                st.error(f"Could not save the transcript: {error}")
    with clear_column:
        st.button(
            "Clear",
            use_container_width=True,
            disabled=not text.strip(),
            on_click=clear_transcript,
        )


def render_saved_transcripts():
    st.title("Saved Transcripts")
    st.write("Files saved on this app server. Streamlit restarts may clear local files.")

    try:
        files = file_manager.list_transcripts()
    except OSError as error:
        st.error(f"Could not read the transcript folder: {error}")
        files = []

    if not files:
        st.info("No saved transcripts yet.")
        return

    labels = {
        str(path): f"{datetime.fromtimestamp(path.stat().st_mtime).strftime('%d %b %Y, %H:%M:%S')} - {path.name}"
        for path in files
    }
    selected = st.selectbox(
        "Choose a transcript",
        options=[str(path) for path in files],
        format_func=lambda value: labels[value],
    )
    path = next(path for path in files if str(path) == selected)

    try:
        text = file_manager.read_transcript(path)
    except OSError as error:
        st.error(f"Could not open the file: {error}")
        return

    st.text_area("Preview", value=text, height=300, disabled=True)

    load_button, download_button, delete_button = st.columns(3)
    with load_button:
        if st.button("Load into Editor", use_container_width=True):
            st.session_state.transcript = text.rstrip("\n")
            st.session_state.transcript_editor = st.session_state.transcript
            st.success("Transcript loaded.")
    with download_button:
        st.download_button(
            "Download",
            data=text,
            file_name=path.name,
            mime="text/plain",
            use_container_width=True,
        )
    with delete_button:
        confirm = st.checkbox("Confirm deletion")
        if st.button("Delete", use_container_width=True, disabled=not confirm):
            try:
                file_manager.delete_transcript(path)
                st.success("Transcript deleted.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not delete the file: {error}")


def render_settings():
    st.title("Settings")
    st.selectbox(
        "Recognition language",
        options=list(config.LANGUAGES.keys()),
        key="language",
    )
    st.caption("Browser microphone access and recognition language are applied immediately.")


def render_about():
    st.title("About")
    st.subheader(config.APP_NAME)
    st.caption(f"Speech to Text Converter • Version {config.APP_VERSION}")

    st.markdown(
        """
**What it does**  
Records or accepts your voice in a browser, converts it to text, and lets you edit, save or download the transcript.

**Speech recognition**  
Google Speech Recognition through the SpeechRecognition library. An internet connection is required.

**Audio input**  
Browser microphone recording or WAV, AIFF, and FLAC file upload.

**Interface**  
Python and Streamlit.
"""
    )


def main():
    initialize_state()
    apply_styles()
    page = render_sidebar()

    if page == "Speech to Text":
        render_converter()
    elif page == "Saved Transcripts":
        render_saved_transcripts()
    elif page == "Settings":
        render_settings()
    else:
        render_about()


if __name__ == "__main__":
    main()