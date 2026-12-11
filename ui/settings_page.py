# ui/settings_page.py
# The "Settings" page: microphone, language, pause length, longest phrase.

import customtkinter as ctk
import speech_recognition as sr

import config
from modules import device_manager, settings_manager
from modules.audio_handler import AudioHandler
from ui.components import make_button

DEFAULT_MIC_LABEL = "System default"


class SettingsPage(ctk.CTkFrame):
    """Lets the user change settings and saves them to settings.json."""

    def __init__(self, master, dashboard):
        super().__init__(master, corner_radius=0, fg_color=config.BG_COLOR)

        self.dashboard = dashboard
        self.message_job = None
        self.devices = {}   # microphone name -> device index

        # Everything sits inside a scrollable area so it fits small windows
        body = ctk.CTkScrollableFrame(self, fg_color=config.BG_COLOR, corner_radius=0)
        body.pack(fill="both", expand=True)

        # ----- Header -----
        ctk.CTkLabel(
            body, text="Settings",
            font=ctk.CTkFont(size=26, weight="bold"), text_color=config.TEXT_COLOR,
        ).pack(anchor="w", padx=30, pady=(20, 0))
        ctk.CTkLabel(
            body, text="Changes apply the next time you start recording.",
            font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT,
        ).pack(anchor="w", padx=30, pady=(0, 10))

        # ----- Microphone card -----
        mic_card = ctk.CTkFrame(body, fg_color=config.SECONDARY_BG, corner_radius=14)
        mic_card.pack(fill="x", padx=30, pady=10)

        self.add_title(mic_card, "Microphone")

        row = ctk.CTkFrame(mic_card, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(0, 5))

        self.mic_menu = ctk.CTkOptionMenu(
            row, values=[DEFAULT_MIC_LABEL], width=360, height=36,
            fg_color=config.BG_COLOR, button_color=config.ACCENT_COLOR,
            button_hover_color="#A8723F", text_color=config.TEXT_COLOR,
        )
        self.mic_menu.pack(side="left", padx=(0, 8))

        make_button(row, "Refresh", self.refresh_devices, width=90).pack(side="left", padx=4)
        make_button(row, "Test", self.on_test_mic, width=80).pack(side="left", padx=4)

        self.mic_info = ctk.CTkLabel(
            mic_card, text="", justify="left", wraplength=650,
            font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT,
        )
        self.mic_info.pack(anchor="w", padx=20, pady=(0, 15))

        # ----- Speech card -----
        card = ctk.CTkFrame(body, fg_color=config.SECONDARY_BG, corner_radius=14)
        card.pack(fill="x", padx=30, pady=10)

        # Language
        self.add_title(card, "Recognition language")
        self.language_menu = ctk.CTkOptionMenu(
            card, values=list(config.LANGUAGES.keys()), width=260, height=36,
            fg_color=config.BG_COLOR, button_color=config.ACCENT_COLOR,
            button_hover_color="#A8723F", text_color=config.TEXT_COLOR,
        )
        self.language_menu.pack(anchor="w", padx=20, pady=(0, 15))

        # Pause length
        self.pause_label = self.add_title(card, "")
        self.pause_slider = ctk.CTkSlider(
            card, from_=0.5, to=2.0, number_of_steps=15, width=320,
            progress_color=config.ACCENT_COLOR, button_color=config.ACCENT_COLOR,
            button_hover_color="#A8723F", command=self.on_pause_slide,
        )
        self.pause_slider.pack(anchor="w", padx=20, pady=(0, 2))
        ctk.CTkLabel(
            card, text="Shorter = text appears faster. Longer = fewer cut-off sentences.",
            font=ctk.CTkFont(size=12), text_color=config.MUTED_TEXT,
        ).pack(anchor="w", padx=20, pady=(0, 15))

        # Longest phrase
        self.limit_label = self.add_title(card, "")
        self.limit_slider = ctk.CTkSlider(
            card, from_=5, to=30, number_of_steps=25, width=320,
            progress_color=config.ACCENT_COLOR, button_color=config.ACCENT_COLOR,
            button_hover_color="#A8723F", command=self.on_limit_slide,
        )
        self.limit_slider.pack(anchor="w", padx=20, pady=(0, 20))

        # ----- Buttons -----
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(anchor="w", padx=30, pady=5)
        make_button(buttons, "Save Settings", self.on_save, primary=True, width=150
                    ).pack(side="left", padx=(0, 8))
        make_button(buttons, "Reset to Defaults", self.on_reset, width=160
                    ).pack(side="left", padx=8)

        self.message_label = ctk.CTkLabel(
            body, text="", font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT
        )
        self.message_label.pack(anchor="w", padx=34, pady=(8, 20))

        self.load_values()

    # ------------------------------------------------------------------
    def add_title(self, parent, text):
        label = ctk.CTkLabel(
            parent, text=text,
            font=ctk.CTkFont(size=14, weight="bold"), text_color=config.TEXT_COLOR,
        )
        label.pack(anchor="w", padx=20, pady=(15, 6))
        return label

    def on_show(self):
        """Called every time this page is shown."""
        self.load_values()

    def load_values(self):
        """Show the current settings in the controls."""
        names = {code: name for name, code in config.LANGUAGES.items()}
        self.language_menu.set(names.get(config.LANGUAGE, "English (US)"))

        self.pause_slider.set(config.PAUSE_THRESHOLD)
        self.on_pause_slide(config.PAUSE_THRESHOLD)

        self.limit_slider.set(config.PHRASE_TIME_LIMIT)
        self.on_limit_slide(config.PHRASE_TIME_LIMIT)

        self.refresh_devices()

    # ------------------------------------------------------------------
    # Microphone list
    # ------------------------------------------------------------------
    def refresh_devices(self):
        """Read the real input devices and fill the dropdown."""
        try:
            found = device_manager.list_input_devices()
        except Exception:
            self.devices = {}
            self.mic_menu.configure(values=[DEFAULT_MIC_LABEL])
            self.mic_menu.set(DEFAULT_MIC_LABEL)
            self.mic_info.configure(
                text="Could not read audio devices. Is PyAudio installed?",
                text_color=config.ERROR_COLOR,
            )
            return

        self.devices = {name: index for index, name in found}
        self.mic_menu.configure(values=[DEFAULT_MIC_LABEL] + list(self.devices.keys()))

        if not found:
            self.mic_menu.set(DEFAULT_MIC_LABEL)
            self.mic_info.configure(
                text="No microphones found. Plug one in and click Refresh.",
                text_color=config.ERROR_COLOR,
            )
        elif config.MIC_NAME and config.MIC_NAME not in self.devices:
            # The saved microphone is not connected right now
            self.mic_menu.set(DEFAULT_MIC_LABEL)
            self.mic_info.configure(
                text=f'Saved microphone "{config.MIC_NAME}" is not connected. '
                     "The Windows default will be used.",
                text_color=config.WARNING_COLOR,
            )
        else:
            self.mic_menu.set(config.MIC_NAME if config.MIC_NAME else DEFAULT_MIC_LABEL)
            self.mic_info.configure(
                text=f"{len(found)} microphone(s) detected. Choose one, click Test, "
                     "then Save Settings.",
                text_color=config.MUTED_TEXT,
            )

    def on_test_mic(self):
        """Open the selected microphone for a moment to prove it works."""
        if self.dashboard.state != "idle":
            self.show_message(
                "Stop recording before testing a microphone.", config.WARNING_COLOR
            )
            return

        choice = self.mic_menu.get()
        index = None if choice == DEFAULT_MIC_LABEL else self.devices.get(choice)

        try:
            with sr.Microphone(device_index=index):
                pass  # opening it successfully is the test
        except Exception as error:
            self.show_message(
                "Test failed: " + AudioHandler.friendly_error(error),
                config.ERROR_COLOR, milliseconds=8000,
            )
            return

        self.show_message(f'Test passed: "{choice}" opened correctly.', config.SUCCESS_COLOR)

    # ----- Slider labels -----
    def on_pause_slide(self, value):
        self.pause_label.configure(text=f"Pause that ends a sentence: {float(value):.1f} sec")

    def on_limit_slide(self, value):
        self.limit_label.configure(text=f"Longest single phrase: {int(round(float(value)))} sec")

    # ----- Save and reset -----
    def on_save(self):
        choice = self.mic_menu.get()
        settings_manager.apply_settings({
            "language": config.LANGUAGES[self.language_menu.get()],
            "pause_threshold": self.pause_slider.get(),
            "phrase_time_limit": self.limit_slider.get(),
            "microphone": "" if choice == DEFAULT_MIC_LABEL else choice,
        })
        # Apply the new pause length to the microphone right away
        self.dashboard.audio.recognizer.pause_threshold = config.PAUSE_THRESHOLD

        try:
            settings_manager.save_settings()
        except OSError as error:
            self.show_message(
                f"Applied, but could not save to settings.json: {error}", config.ERROR_COLOR
            )
            return
        self.load_values()
        self.show_message("Settings saved.", config.SUCCESS_COLOR)

    def on_reset(self):
        settings_manager.reset_to_defaults()
        self.dashboard.audio.recognizer.pause_threshold = config.PAUSE_THRESHOLD
        self.load_values()
        try:
            settings_manager.save_settings()
        except OSError as error:
            self.show_message(f"Reset, but could not save: {error}", config.ERROR_COLOR)
            return
        self.show_message("Settings reset to defaults.", config.SUCCESS_COLOR)

    def show_message(self, text, color=config.MUTED_TEXT, milliseconds=5000):
        if self.message_job is not None:
            self.after_cancel(self.message_job)
        self.message_label.configure(text=text, text_color=color)
        self.message_job = self.after(
            milliseconds, lambda: self.message_label.configure(text="")
        )