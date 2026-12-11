# ui/about_page.py
# The "About" page: describes the application and the technology used.

import customtkinter as ctk

import config

# ---- Change these two lines to your own details ----
AUTHOR = "YOUR NAME"
COLLEGE = "YOUR COLLEGE"


class AboutPage(ctk.CTkFrame):
    """Information about the application."""

    def __init__(self, master):
        super().__init__(master, corner_radius=0, fg_color=config.BG_COLOR)

        ctk.CTkLabel(
            self, text="About",
            font=ctk.CTkFont(size=26, weight="bold"), text_color=config.TEXT_COLOR,
        ).pack(anchor="w", padx=40, pady=(25, 10))

        card = ctk.CTkFrame(self, fg_color=config.SECONDARY_BG, corner_radius=14)
        card.pack(fill="x", padx=40, pady=10)

        ctk.CTkLabel(
            card, text="🎙  " + config.APP_NAME,
            font=ctk.CTkFont(size=22, weight="bold"), text_color=config.ACCENT_COLOR,
        ).pack(anchor="w", padx=24, pady=(20, 0))
        ctk.CTkLabel(
            card, text=f"Speech to Text Converter  •  Version {config.APP_VERSION}",
            font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT,
        ).pack(anchor="w", padx=24, pady=(0, 15))

        rows = [
            ("What it does",
             "Records your voice from the microphone, converts it to text, and lets "
             "you edit, copy and save the transcript."),
            ("Speech recognition",
             "Google Speech Recognition through the SpeechRecognition library. "
             "An internet connection is required."),
            ("Audio input", "PyAudio, using the default Windows microphone."),
            ("Interface", "Python with CustomTkinter."),
            ("Developed by", f"{AUTHOR}, {COLLEGE}"),
        ]
        for title, text in rows:
            ctk.CTkLabel(
                card, text=title,
                font=ctk.CTkFont(size=13, weight="bold"), text_color=config.TEXT_COLOR,
            ).pack(anchor="w", padx=24, pady=(6, 0))
            ctk.CTkLabel(
                card, text=text, justify="left", wraplength=700,
                font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT,
            ).pack(anchor="w", padx=24, pady=(0, 4))

        ctk.CTkLabel(card, text="").pack(pady=6)