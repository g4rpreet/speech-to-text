# config.py
# Central place for all settings, colors, and sizes.
# Changing a value here changes it everywhere in the app.

# ---------- Application info ----------
APP_NAME = "VOICE TO TEXT"
APP_TITLE = "VOICE TO TEXT - Speech to Text Converter"
APP_VERSION = "1.1.0"

# ---------- Window size ----------
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 700
MIN_WIDTH = 900
MIN_HEIGHT = 600

# ---------- Colors (dark professional theme) ----------
BG_COLOR = "#0B0D10"          # main background
SECONDARY_BG = "#151A20"      # cards and sidebar
ACCENT_COLOR = "#C68A52"      # buttons and highlights
TEXT_COLOR = "#FFFFFF"        # main text
MUTED_TEXT = "#8A929C"        # less important text

# ---------- Status colors ----------
SUCCESS_COLOR = "#4CAF7A"     # green: connected / ok
ERROR_COLOR = "#E5534B"       # red: errors / recording
WARNING_COLOR = "#E0B04A"     # yellow: paused / warnings
ERROR_COLOR_DIM = "#7A2E2A"   # dark red: used for the blinking indicator

# ---------- Audio settings (can be changed in the Settings page) ----------
CALIBRATION_SECONDS = 0.5     # how long to measure background noise at start
LISTEN_TIMEOUT = 1            # seconds to wait for speech before re-checking Stop/Pause
PHRASE_TIME_LIMIT = 10        # longest single phrase (seconds)
PAUSE_THRESHOLD = 0.8         # seconds of silence that end a phrase
MIC_NAME = ""                 # chosen microphone name ("" = Windows default)

# ---------- Speech settings ----------
LANGUAGE = "en-US"            # can be changed in the Settings page
RECOGNITION_TIMEOUT = 10      # seconds to wait for Google before giving up
TRANSCRIPT_FOLDER = "transcripts"

# Languages offered in the Settings page: display name -> Google language code
LANGUAGES = {
    "English (US)": "en-US",
    "English (UK)": "en-GB",
    "English (India)": "en-IN",
    "English (Australia)": "en-AU",
}