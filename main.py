"""Streamlit entry point for the Voice to Text web application."""

from datetime import datetime
from io import BytesIO

import speech_recognition as sr
import streamlit as st

import config
from modules import file_manager


st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon="🎙",
    layout="wide",
)


def initialize_state():
    if "transcript" not in st.session_state:
        st.session_state.transcript = ""
    if "language" not in st.session_state:
        st.session_state.language = "English (US)"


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
        raise ValueError("Speech could not be understood. Try a clearer recording.")
    except sr.RequestError as error:
        raise ConnectionError(
            f"The Google speech recognition service is unavailable: {error}"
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
    st.title("Speech to Text")
    st.write("Record audio in your browser or upload an audio file.")

    language_name = st.session_state.language
    language_code = config.LANGUAGES[language_name]

    recording = None
    if hasattr(st, "audio_input"):
        recording = st.audio_input(
            "Record your voice",
            help="Your browser microphone permission is required.",
        )
    else:
        st.warning(
            "Browser microphone recording is unavailable in this Streamlit version. "
            "Upload a WAV, AIFF, or FLAC file below."
        )

    uploaded = st.file_uploader(
        "Or upload audio",
        type=["wav", "aiff", "aif", "flac"],
    )

    audio_source = recording if recording is not None else uploaded
    if audio_source is not None:
        st.audio(audio_source)

        if st.button("Transcribe", type="primary", use_container_width=True):
            try:
                with st.spinner("Transcribing audio..."):
                    audio_bytes = audio_source.getvalue()
                    recognized = recognize_audio(audio_bytes, language_code)
                recognized = format_transcript(recognized)
                current = st.session_state.transcript.strip()
                st.session_state.transcript = (
                    f"{current} {recognized}".strip() if current else recognized
                )
                st.success("Transcription complete.")
            except (ValueError, ConnectionError) as error:
                st.error(str(error))

    st.subheader("Transcript")
    st.session_state.transcript = st.text_area(
        "Edit or paste text",
        value=st.session_state.transcript,
        height=280,
        label_visibility="collapsed",
    )

    word_count = len(st.session_state.transcript.split())
    character_count = len(st.session_state.transcript)
    left, middle, right = st.columns(3)
    left.metric("Words", word_count)
    middle.metric("Characters", character_count)
    right.metric("Language", language_name)

    col_save, col_download, col_clear = st.columns(3)
    with col_save:
        if st.button("Save Transcript", use_container_width=True):
            try:
                path = file_manager.save_transcript(st.session_state.transcript)
                st.success(f"Saved {path.name}")
            except ValueError:
                st.warning("There is no transcript to save.")
            except OSError as error:
                st.error(f"Could not save the transcript: {error}")

    with col_download:
        st.download_button(
            "Download .txt",
            data=st.session_state.transcript,
            file_name="transcript.txt",
            mime="text/plain",
            use_container_width=True,
            disabled=not st.session_state.transcript.strip(),
        )

    with col_clear:
        if st.button("Clear Text", use_container_width=True):
            st.session_state.transcript = ""
            st.rerun()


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