# modules/settings_manager.py
# Loads and saves user settings in settings.json.
# If the file is missing or damaged, safe default values are used.

import json
from pathlib import Path

import config

SETTINGS_FILE = Path(__file__).resolve().parent.parent / "settings.json"

DEFAULTS = {
    "language": "en-US",
    "pause_threshold": 0.8,
    "phrase_time_limit": 10,
    "microphone": "",   # "" = Windows default microphone
}


def apply_settings(values):
    """Check the values and copy them into the config module."""
    # Language must be one of the supported codes
    language = values.get("language", DEFAULTS["language"])
    if language not in config.LANGUAGES.values():
        language = DEFAULTS["language"]

    # Pause length: a number between 0.5 and 2.0 seconds
    try:
        pause = float(values.get("pause_threshold", DEFAULTS["pause_threshold"]))
    except (TypeError, ValueError):
        pause = DEFAULTS["pause_threshold"]
    pause = min(max(pause, 0.5), 2.0)

    # Longest phrase: a whole number between 5 and 30 seconds
    try:
        limit = int(values.get("phrase_time_limit", DEFAULTS["phrase_time_limit"]))
    except (TypeError, ValueError):
        limit = DEFAULTS["phrase_time_limit"]
    limit = min(max(limit, 5), 30)

    # Microphone: just a name. It is checked against real devices when
    # recording starts, so an unplugged microphone cannot crash anything.
    microphone = values.get("microphone", DEFAULTS["microphone"])
    if not isinstance(microphone, str):
        microphone = DEFAULTS["microphone"]

    config.LANGUAGE = language
    config.PAUSE_THRESHOLD = round(pause, 1)
    config.PHRASE_TIME_LIMIT = limit
    config.MIC_NAME = microphone.strip()


def load_settings():
    """Read settings.json (if it exists) and apply it. Never crashes."""
    data = {}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            loaded = json.load(file)
        if isinstance(loaded, dict):
            data = loaded
    except (OSError, ValueError):
        data = {}  # missing or damaged file: use defaults

    apply_settings(data)


def save_settings():
    """Write the current settings to settings.json.

    Raises OSError if the file cannot be written.
    """
    data = {
        "language": config.LANGUAGE,
        "pause_threshold": config.PAUSE_THRESHOLD,
        "phrase_time_limit": config.PHRASE_TIME_LIMIT,
        "microphone": config.MIC_NAME,
    }
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def reset_to_defaults():
    """Put every setting back to its default value (does not save)."""
    apply_settings(DEFAULTS)