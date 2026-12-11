# ui/dashboard.py
# The main dashboard screen: status cards, text area, buttons, counters.
# Phase 5: Save Transcript writes a real TXT file.

import queue
import time

import customtkinter as ctk
import speech_recognition as sr

import config
from modules import file_manager
from modules.audio_handler import AudioHandler
from modules.speech_engine import SpeechEngine
from ui.components import StatusCard, StatCard, make_button


class Dashboard(ctk.CTkFrame):
    """The Speech to Text dashboard."""

    def __init__(self, master):
        super().__init__(master, corner_radius=0, fg_color=config.BG_COLOR)

        # State: "idle", "recording", "paused" or "stopping"
        self.state = "idle"
        self.message_job = None  # used to hide feedback messages after a few seconds

        # The two background workers
        self.audio = AudioHandler()     # microphone
        self.engine = SpeechEngine()    # speech recognition

        # Recording information
        self.elapsed = 0.0        # recording seconds (pauses are not counted)
        self.phrase_count = 0     # phrases captured in this session
        self.pending = 0          # phrases still being converted to text
        self.last_tick = time.monotonic()

        # Layout: one stretchy column; row 2 (text area) takes the extra space
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.build_header()
        self.build_status_cards()
        self.build_text_area()
        self.build_buttons()
        self.build_bottom_bar()

        self.set_state("idle")
        self.check_microphone()
        self.update_counters()

        # Start the loop that reads events from the background threads
        self.process_events()

    # ------------------------------------------------------------------
    # Building the interface
    # ------------------------------------------------------------------
    def build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=30, pady=(25, 10))

        ctk.CTkLabel(
            header,
            text="Welcome to " + config.APP_NAME,
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=config.TEXT_COLOR,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Speak and watch your words turn into text.",
            font=ctk.CTkFont(size=13),
            text_color=config.MUTED_TEXT,
        ).pack(anchor="w")

    def build_status_cards(self):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=30, pady=(5, 10))
        row.grid_columnconfigure((0, 1), weight=1, uniform="cards")

        self.mic_card = StatusCard(row, "MICROPHONE")
        self.mic_card.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.record_card = StatusCard(row, "RECORDING STATUS", "Idle")
        self.record_card.grid(row=0, column=1, sticky="ew", padx=(8, 0))

    def build_text_area(self):
        self.textbox = ctk.CTkTextbox(
            self,
            fg_color=config.SECONDARY_BG,
            text_color=config.TEXT_COLOR,
            corner_radius=14,
            border_width=0,
            font=ctk.CTkFont(size=16),
            wrap="word",
        )
        self.textbox.grid(row=2, column=0, sticky="nsew", padx=30, pady=5)

        # Update the counters every time a key is released (typing, paste, delete)
        self.textbox.bind("<KeyRelease>", lambda event: self.update_counters())

    def build_buttons(self):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=3, column=0, sticky="ew", padx=30, pady=(10, 0))

        self.start_button = make_button(
            row, "🎙  Start Recording", self.on_start, primary=True, width=170
        )
        self.start_button.pack(side="left", padx=(0, 8))

        self.pause_button = make_button(row, "⏸  Pause", self.on_pause, width=120)
        self.pause_button.pack(side="left", padx=8)

        self.stop_button = make_button(row, "⏹  Stop", self.on_stop, width=120)
        self.stop_button.pack(side="left", padx=8)

        # Right side: text tools
        self.clear_button = make_button(row, "Clear Text", self.on_clear, width=110)
        self.clear_button.pack(side="right", padx=(8, 0))

        self.save_button = make_button(row, "Save Transcript", self.on_save, width=140)
        self.save_button.pack(side="right", padx=8)

        self.copy_button = make_button(row, "Copy Text", self.on_copy, width=110)
        self.copy_button.pack(side="right", padx=8)

    def build_bottom_bar(self):
        # A line for short feedback messages (e.g. "Text copied!")
        self.message_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT
        )
        self.message_label.grid(row=4, column=0, sticky="w", padx=34, pady=(6, 0))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=5, column=0, sticky="ew", padx=30, pady=(4, 20))
        bar.grid_columnconfigure((0, 1, 2), weight=1, uniform="stats")

        self.words_card = StatCard(bar, "TOTAL WORDS", "0")
        self.words_card.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.chars_card = StatCard(bar, "TOTAL CHARACTERS", "0")
        self.chars_card.grid(row=0, column=1, sticky="ew", padx=8)

        self.info_card = StatCard(bar, "RECORDING INFORMATION", "Not started")
        self.info_card.grid(row=0, column=2, sticky="ew", padx=(8, 0))

    # ------------------------------------------------------------------
    # Microphone check (a REAL check using PyAudio)
    # ------------------------------------------------------------------
    def check_microphone(self):
        try:
            names = sr.Microphone.list_microphone_names()
        except Exception:
            self.mic_card.set_status("Audio system error", config.ERROR_COLOR)
            self.show_message(
                "Could not access audio devices. Is PyAudio installed?",
                config.ERROR_COLOR,
            )
            return

        if names:
            self.mic_card.set_status("Connected", config.SUCCESS_COLOR)
        else:
            self.mic_card.set_status("Not detected", config.ERROR_COLOR)
            self.show_message(
                "No microphone found. Plug one in and restart the app.",
                config.ERROR_COLOR,
            )

    # ------------------------------------------------------------------
    # State handling
    # ------------------------------------------------------------------
    def set_state(self, state):
        """Update buttons and labels for: idle, recording, paused, stopping."""
        self.state = state
        self.last_tick = time.monotonic()  # prevents time jumps in the timer

        if state == "idle":
            self.start_button.configure(state="normal")
            self.pause_button.configure(state="disabled", text="⏸  Pause")
            self.stop_button.configure(state="disabled")
            self.record_card.set_status("Idle", config.MUTED_TEXT)

        elif state == "recording":
            self.start_button.configure(state="disabled")
            self.pause_button.configure(state="normal", text="⏸  Pause")
            self.stop_button.configure(state="normal")
            self.record_card.set_status("Recording", config.ERROR_COLOR)

        elif state == "paused":
            self.start_button.configure(state="disabled")
            self.pause_button.configure(state="normal", text="▶  Resume")
            self.stop_button.configure(state="normal")
            self.record_card.set_status("Paused", config.WARNING_COLOR)

        elif state == "stopping":
            # Waiting for the audio thread to finish (takes up to ~1 second)
            self.start_button.configure(state="disabled")
            self.pause_button.configure(state="disabled")
            self.stop_button.configure(state="disabled")
            self.record_card.set_status("Stopping...", config.WARNING_COLOR)

        self.update_info()

    # ------------------------------------------------------------------
    # Button actions
    # ------------------------------------------------------------------
    def on_start(self):
        self.elapsed = 0.0
        self.phrase_count = 0

        if not self.audio.start():
            self.show_message("Recording is still shutting down. Try again.", config.WARNING_COLOR)
            return

        self.set_state("recording")
        self.show_message("Starting microphone...", config.MUTED_TEXT)

    def on_pause(self):
        if self.state == "recording":
            self.audio.pause()
            self.set_state("paused")
            self.show_message("Recording paused. Microphone released.", config.WARNING_COLOR)
        elif self.state == "paused":
            self.audio.resume()
            self.set_state("recording")
            self.show_message("Resuming...", config.MUTED_TEXT)

    def on_stop(self):
        self.audio.stop()
        self.set_state("stopping")

    def on_copy(self):
        text = self.get_text()
        if not text.strip():
            self.show_message("Nothing to copy: the text area is empty.", config.WARNING_COLOR)
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.show_message("Text copied to clipboard!", config.SUCCESS_COLOR)

    def on_clear(self):
        if not self.get_text().strip():
            self.show_message("The text area is already empty.", config.WARNING_COLOR)
            return
        self.textbox.delete("1.0", "end")
        self.update_counters()
        self.show_message("Text cleared.", config.SUCCESS_COLOR)

    def on_save(self):
        """Save the text area content as a TXT file."""
        text = self.get_text()

        try:
            path = file_manager.save_transcript(text)

        except ValueError:
            # Empty transcript
            self.show_message(
                "Nothing to save: the transcript is empty.", config.WARNING_COLOR
            )

        except PermissionError:
            self.show_message(
                "Could not save: permission denied for the transcripts folder.",
                config.ERROR_COLOR,
                milliseconds=8000,
            )

        except OSError as error:
            # Disk full, invalid path, folder problem, etc.
            self.show_message(
                f"Could not save the file: {error}",
                config.ERROR_COLOR,
                milliseconds=8000,
            )

        except Exception as error:
            # Safety net: saving must never crash the app
            self.show_message(
                f"Unexpected error while saving: {error}",
                config.ERROR_COLOR,
                milliseconds=8000,
            )

        else:
            self.show_message(
                f"Saved: {config.TRANSCRIPT_FOLDER}/{path.name}",
                config.SUCCESS_COLOR,
                milliseconds=8000,
            )

    # ------------------------------------------------------------------
    # Reading events from the background threads (runs every 0.1 second)
    # ------------------------------------------------------------------
    def process_events(self):
        # Update the timer and the blinking indicator
        self.tick()

        # 1) Events from the microphone thread
        try:
            while True:
                event = self.audio.events.get_nowait()
                self.handle_event(event)
        except queue.Empty:
            pass

        # 2) Results from the speech recognition thread
        try:
            while True:
                result = self.engine.results.get_nowait()
                self.handle_result(result)
        except queue.Empty:
            pass

        self.after(100, self.process_events)

    def handle_event(self, event):
        kind = event[0]

        if kind == "status":
            if event[1] == "calibrating":
                self.show_message(
                    "Calibrating for background noise... stay quiet for a moment.",
                    config.WARNING_COLOR,
                    milliseconds=6000,
                )
            elif event[1] == "listening":
                self.mic_card.set_status("Connected", config.SUCCESS_COLOR)
                self.show_message("Listening... speak now.", config.SUCCESS_COLOR)

        elif kind == "phrase":
            # Give the captured audio to the speech engine
            audio = event[1]
            self.phrase_count += 1
            self.pending += 1
            self.engine.submit(audio, self.phrase_count)
            self.show_message(
                f"Phrase #{self.phrase_count} captured. Converting to text...",
                config.MUTED_TEXT,
            )

        elif kind == "error":
            self.mic_card.set_status("Problem", config.ERROR_COLOR)
            self.show_message(event[1], config.ERROR_COLOR, milliseconds=10000)

        elif kind == "stopped":
            # The audio thread has ended (after Stop, or after an error)
            self.set_state("idle")

    def handle_result(self, result):
        """Process one result from the speech engine."""
        kind = result[0]
        number = result[1]
        self.pending = max(0, self.pending - 1)

        if kind == "text":
            self.append_text(result[2])
            self.show_message(f"Phrase #{number} converted.", config.SUCCESS_COLOR)

        elif kind == "unclear":
            self.show_message(
                f"Phrase #{number}: speech was unclear and could not be understood. "
                "Speak clearly and closer to the microphone.",
                config.WARNING_COLOR,
                milliseconds=6000,
            )

        elif kind == "error":
            self.show_message(
                f"Phrase #{number}: {result[2]}",
                config.ERROR_COLOR,
                milliseconds=10000,
            )

        self.update_info()

    def tick(self):
        """Count recording time and blink the red indicator."""
        now = time.monotonic()
        if self.state == "recording":
            self.elapsed += now - self.last_tick

            # Blink twice per second
            visible = int(self.elapsed * 2) % 2 == 0
            color = config.ERROR_COLOR if visible else config.ERROR_COLOR_DIM
            self.record_card.set_status("Recording", color)
        self.last_tick = now

        self.update_info()

    def update_info(self):
        """Refresh the 'Recording Information' card."""
        minutes, seconds = divmod(int(self.elapsed), 60)
        clock = f"{minutes:02d}:{seconds:02d}"
        phrases = f"{self.phrase_count} phrase" + ("" if self.phrase_count == 1 else "s")

        if self.state == "recording":
            text = f"{clock}  •  {phrases}"
        elif self.state == "paused":
            text = f"Paused at {clock}  •  {phrases}"
        elif self.state == "stopping":
            text = "Stopping..."
        elif self.elapsed > 0:
            text = f"Last session: {clock}  •  {phrases}"
        else:
            text = "Not started"

        # Show how many phrases are still waiting for Google
        if self.pending > 0:
            text += f"  •  converting {self.pending}..."

        self.info_card.set_value(text)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def append_text(self, text):
        """Add recognized words at the end of the text area."""
        text = text.strip()
        if not text:
            return

        # Capitalize the first letter and add a full stop if there is no punctuation
        text = text[0].upper() + text[1:]
        if text[-1] not in ".!?":
            text += "."

        # Put a space between this sentence and the previous text
        existing = self.get_text()
        if existing and not existing.endswith((" ", "\n")):
            text = " " + text

        self.textbox.insert("end", text)
        self.textbox.see("end")  # scroll down to the newest text
        self.update_counters()

    def get_text(self):
        """Return everything typed in the text area."""
        return self.textbox.get("1.0", "end-1c")

    def update_counters(self):
        """Recalculate the word and character totals."""
        text = self.get_text()
        self.words_card.set_value(str(len(text.split())))
        self.chars_card.set_value(str(len(text)))

    def show_message(self, text, color=config.MUTED_TEXT, milliseconds=4000):
        """Show a short message above the bottom bar, then hide it."""
        if self.message_job is not None:
            self.after_cancel(self.message_job)
        self.message_label.configure(text=text, text_color=color)
        self.message_job = self.after(
            milliseconds, lambda: self.message_label.configure(text="")
        )