# modules/speech_engine.py
# Converts captured audio into text using Google Speech Recognition.
# It runs in its own background thread so the window never freezes while
# waiting for the internet.
#
# Results put in the results queue (tuples):
#   ("text", number, "recognized words")
#   ("unclear", number)             - speech could not be understood
#   ("error", number, "message")    - internet or service problem

import queue
import socket
import threading

import speech_recognition as sr

import config


class SpeechEngine:
    """Receives audio phrases and returns recognized text."""

    def __init__(self):
        self.jobs = queue.Queue()      # audio waiting to be converted
        self.results = queue.Queue()   # finished results for the interface

        self.recognizer = sr.Recognizer()
        # Do not wait forever if the connection is very slow
        self.recognizer.operation_timeout = config.RECOGNITION_TIMEOUT

        # daemon=True means the thread closes automatically with the app
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------
    # Public method (called by the dashboard)
    # ------------------------------------------------------------------
    def submit(self, audio, number):
        """Add one audio phrase to the conversion queue."""
        self.jobs.put((number, audio))

    # ------------------------------------------------------------------
    # Background thread
    # ------------------------------------------------------------------
    def _worker(self):
        while True:
            number, audio = self.jobs.get()  # waits here until audio arrives

            try:
                text = self.recognizer.recognize_google(
                    audio, language=config.LANGUAGE
                )
                self.results.put(("text", number, text))

            except sr.UnknownValueError:
                # Google received the audio but could not understand it
                self.results.put(("unclear", number))

            except sr.RequestError as error:
                # Internet down, or Google refused / failed
                self.results.put(("error", number, self._network_message(error)))

            except (socket.timeout, TimeoutError):
                self.results.put(
                    ("error", number,
                     "The speech service took too long to respond. "
                     "Check your internet speed and try again.")
                )

            except Exception as error:
                # Safety net: no ordinary error is allowed to crash the app
                self.results.put(
                    ("error", number, f"Unexpected recognition error: {error}")
                )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def has_internet():
        """Quick check: can we open a connection to Google?"""
        try:
            connection = socket.create_connection(("www.google.com", 443), timeout=3)
            connection.close()
            return True
        except OSError:
            return False

    def _network_message(self, error):
        """Decide whether the problem is the internet or the Google service."""
        if not self.has_internet():
            return (
                "No internet connection. Google Speech Recognition needs "
                "internet. Reconnect and say the phrase again."
            )
        return (
            "The speech recognition service is unavailable right now "
            f"({error}). Please try again in a moment."
        )