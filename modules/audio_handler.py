# modules/audio_handler.py
# Handles the real microphone: opens it, listens for phrases in a background
# thread, and sends events to the interface through a queue.
#
# Events put in the queue (tuples):
#   ("status", "calibrating")   - measuring background noise
#   ("status", "listening")     - ready, speak now
#   ("phrase", audio, seconds)  - one phrase was captured
#   ("error", "message")        - something went wrong
#   ("stopped",)                - the background thread has finished

import queue
import threading
import time

import speech_recognition as sr

import config
from modules import device_manager


class AudioHandler:
    """Controls microphone recording in a background thread."""

    def __init__(self):
        self.events = queue.Queue()

        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = config.PAUSE_THRESHOLD
        self.recognizer.dynamic_energy_threshold = True  # adapts to noise changes

        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._thread = None

    # ------------------------------------------------------------------
    # Public methods (called by the dashboard)
    # ------------------------------------------------------------------
    def is_running(self):
        """True while the background thread is alive."""
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        """Start recording. Returns False if it is already running."""
        if self.is_running():
            return False

        # Remove leftover events from an earlier session
        while not self.events.empty():
            try:
                self.events.get_nowait()
            except queue.Empty:
                break

        self._stop_event.clear()
        self._pause_event.clear()
        # daemon=True means the thread closes automatically with the app
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def pause(self):
        self._pause_event.set()

    def resume(self):
        self._pause_event.clear()

    def stop(self):
        self._stop_event.set()
        self._pause_event.clear()

    # ------------------------------------------------------------------
    # Background thread
    # ------------------------------------------------------------------
    def _run(self):
        calibrated = False
        try:
            while not self._stop_event.is_set():

                # While paused, the microphone is closed. We just wait.
                if self._pause_event.is_set():
                    time.sleep(0.1)
                    continue

                # Look up the microphone chosen in Settings.
                # None means "Windows default" (also used if it was unplugged).
                device_index = device_manager.find_index(config.MIC_NAME)

                # Open the microphone (closed automatically after "with")
                with sr.Microphone(device_index=device_index) as source:
                    if not calibrated:
                        self.events.put(("status", "calibrating"))
                        self.recognizer.adjust_for_ambient_noise(
                            source, duration=config.CALIBRATION_SECONDS
                        )
                        calibrated = True
                    self.events.put(("status", "listening"))

                    while not self._stop_event.is_set() and not self._pause_event.is_set():
                        try:
                            # Waits up to LISTEN_TIMEOUT seconds for speech to begin.
                            # The timeout lets us regularly check Stop and Pause.
                            audio = self.recognizer.listen(
                                source,
                                timeout=config.LISTEN_TIMEOUT,
                                phrase_time_limit=config.PHRASE_TIME_LIMIT,
                            )
                        except sr.WaitTimeoutError:
                            continue  # nobody spoke yet, keep listening

                        seconds = len(audio.frame_data) / (
                            audio.sample_rate * audio.sample_width
                        )
                        self.events.put(("phrase", audio, seconds))

        except Exception as error:
            self.events.put(("error", self.friendly_error(error)))

        finally:
            # Always tell the interface that the thread has ended
            self.events.put(("stopped",))

    @staticmethod
    def friendly_error(error):
        """Turn technical errors into messages a normal user can understand."""
        text = str(error).lower()

        if "no default input" in text or "no microphone" in text:
            return "No microphone detected. Plug one in and try again."
        if "pyaudio" in text:
            return "PyAudio is missing or broken. Run: pip install pyaudio"
        if "invalid input device" in text or "-9996" in text:
            return "Microphone not available. Check that it is connected and enabled."
        if "host error" in text or "-9999" in text or "permission" in text:
            return (
                "Microphone blocked or in use. Check Windows microphone "
                "permissions and close apps like Zoom or Teams."
            )
        return f"Microphone error: {error}"