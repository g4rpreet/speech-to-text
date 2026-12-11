# modules/file_manager.py
# Saves, lists, reads and deletes transcript TXT files in the "transcripts"
# folder. It does not touch the interface: it returns results or raises
# errors that the interface turns into friendly messages.

from datetime import datetime
from pathlib import Path

import config

# Project root = the folder that contains main.py (one level above "modules")
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_transcript_folder():
    """Return the full path of the transcripts folder."""
    return PROJECT_ROOT / config.TRANSCRIPT_FOLDER


def save_transcript(text):
    """Save text as a TXT file named with the current date and time.

    Returns the Path of the saved file.
    Raises ValueError if the text is empty.
    Raises OSError (PermissionError, disk full, etc.) if saving fails.
    """
    if not text or not text.strip():
        raise ValueError("The transcript is empty.")

    folder = get_transcript_folder()
    folder.mkdir(parents=True, exist_ok=True)  # create the folder if missing

    # Example: transcript_2026-11-11_14-30-05.txt
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = folder / f"transcript_{stamp}.txt"

    # If a file with this name already exists, add _2, _3, ...
    counter = 2
    while path.exists():
        path = folder / f"transcript_{stamp}_{counter}.txt"
        counter += 1

    # utf-8 keeps special characters safe
    with open(path, "w", encoding="utf-8") as file:
        file.write(text.strip() + "\n")

    return path


def list_transcripts():
    """Return all saved TXT files, newest first. Empty list if none."""
    folder = get_transcript_folder()
    if not folder.is_dir():
        return []
    files = [p for p in folder.glob("*.txt") if p.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files


def read_transcript(path):
    """Return the text inside a saved transcript.

    Raises OSError if the file cannot be read.
    """
    with open(path, "r", encoding="utf-8", errors="replace") as file:
        return file.read()


def delete_transcript(path):
    """Delete one saved transcript.

    Only files inside the transcripts folder can be deleted.
    Raises OSError if deleting fails.
    """
    path = Path(path).resolve()
    if path.parent != get_transcript_folder().resolve():
        raise OSError("That file is not inside the transcripts folder.")
    path.unlink()