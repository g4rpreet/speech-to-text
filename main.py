# main.py
# Entry point of the application. Run this file to start the app.
# Final version: sidebar navigation + all pages.

import customtkinter as ctk

import config
from modules import settings_manager
from ui.about_page import AboutPage
from ui.components import SidebarButton
from ui.dashboard import Dashboard
from ui.saved_transcripts import SavedTranscriptsPage
from ui.settings_page import SettingsPage


class App(ctk.CTk):
    """The main application window."""

    def __init__(self):
        super().__init__()

        # ----- Window settings -----
        ctk.set_appearance_mode("dark")
        self.title(config.APP_TITLE)
        self.geometry(f"{config.WINDOW_WIDTH}x{config.WINDOW_HEIGHT}")
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self.configure(fg_color=config.BG_COLOR)

        # ----- Layout: column 0 = sidebar, column 1 = content -----
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.nav_buttons = {}
        self.pages = {}

        self.create_sidebar()
        self.create_pages()
        self.show_page("Dashboard")

        # Stop the microphone cleanly when the window is closed
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_sidebar(self):
        sidebar = ctk.CTkFrame(
            self, width=220, corner_radius=0, fg_color=config.SECONDARY_BG
        )
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="🎙  " + config.APP_NAME,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=config.ACCENT_COLOR,
        ).pack(padx=20, pady=(30, 30))

        menu = [
            ("Dashboard", "🏠"),
            ("Speech to Text", "🎤"),
            ("Saved Transcripts", "📁"),
            ("Settings", "⚙"),
            ("About", "ℹ"),
        ]
        for name, icon in menu:
            button = SidebarButton(
                sidebar,
                text=f"  {icon}   {name}",
                command=lambda n=name: self.show_page(n),
            )
            button.pack(fill="x", padx=14, pady=3)
            self.nav_buttons[name] = button

        ctk.CTkLabel(
            sidebar,
            text=f"Version {config.APP_VERSION}",
            font=ctk.CTkFont(size=11),
            text_color=config.MUTED_TEXT,
        ).pack(side="bottom", pady=15)

    def create_pages(self):
        # Container where pages are stacked on top of each other
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=config.BG_COLOR)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # "Dashboard" and "Speech to Text" share the same screen
        self.dashboard = Dashboard(self.content)
        self.pages["Dashboard"] = self.dashboard
        self.pages["Speech to Text"] = self.dashboard

        self.pages["Saved Transcripts"] = SavedTranscriptsPage(
            self.content,
            dashboard=self.dashboard,
            go_to_dashboard=lambda: self.show_page("Dashboard"),
        )
        self.pages["Settings"] = SettingsPage(self.content, dashboard=self.dashboard)
        self.pages["About"] = AboutPage(self.content)

        # Place every unique page in the same grid cell
        for page in set(self.pages.values()):
            page.grid(row=0, column=0, sticky="nsew")

    def show_page(self, name):
        """Bring the chosen page to the front and highlight its menu button."""
        page = self.pages[name]
        page.tkraise()
        if hasattr(page, "on_show"):
            page.on_show()  # lets a page refresh itself when opened
        for key, button in self.nav_buttons.items():
            button.set_active(key == name)

    def on_close(self):
        """Stop recording, then close the window."""
        try:
            self.dashboard.audio.stop()
        except Exception:
            pass
        self.destroy()


if __name__ == "__main__":
    # Load saved settings BEFORE the window is built
    settings_manager.load_settings()
    app = App()
    app.mainloop()