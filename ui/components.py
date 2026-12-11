# ui/components.py
# Small reusable interface pieces (cards, buttons) used by the dashboard.

import customtkinter as ctk
import config


class SidebarButton(ctk.CTkButton):
    """A menu button for the sidebar. Highlights when it is the active page."""

    def __init__(self, master, text, command):
        super().__init__(
            master,
            text=text,
            command=command,
            anchor="w",
            height=42,
            corner_radius=10,
            fg_color="transparent",
            text_color=config.TEXT_COLOR,
            hover_color=config.BG_COLOR,
            font=ctk.CTkFont(size=14),
        )

    def set_active(self, active):
        """Show or remove the highlight."""
        if active:
            self.configure(fg_color=config.ACCENT_COLOR, text_color=config.BG_COLOR)
        else:
            self.configure(fg_color="transparent", text_color=config.TEXT_COLOR)


class StatusCard(ctk.CTkFrame):
    """A rounded card showing a title and a colored status (e.g. Microphone)."""

    def __init__(self, master, title, value="Checking..."):
        super().__init__(master, fg_color=config.SECONDARY_BG, corner_radius=14)

        self.title_label = ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(size=12), text_color=config.MUTED_TEXT
        )
        self.title_label.pack(anchor="w", padx=18, pady=(14, 0))

        self.value_label = ctk.CTkLabel(
            self,
            text="● " + value,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=config.MUTED_TEXT,
        )
        self.value_label.pack(anchor="w", padx=18, pady=(2, 14))

    def set_status(self, text, color):
        """Change the status text and its color."""
        self.value_label.configure(text="● " + text, text_color=color)


class StatCard(ctk.CTkFrame):
    """A small card showing a label and a number (e.g. Total Words)."""

    def __init__(self, master, title, value="0"):
        super().__init__(master, fg_color=config.SECONDARY_BG, corner_radius=12)

        self.title_label = ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(size=12), text_color=config.MUTED_TEXT
        )
        self.title_label.pack(anchor="w", padx=16, pady=(10, 0))

        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=config.TEXT_COLOR,
        )
        self.value_label.pack(anchor="w", padx=16, pady=(0, 10))

    def set_value(self, value):
        """Change the displayed value."""
        self.value_label.configure(text=value)


def make_button(master, text, command, primary=False, width=150):
    """Create a rounded button. primary=True gives the bronze accent style."""
    if primary:
        return ctk.CTkButton(
            master,
            text=text,
            command=command,
            width=width,
            height=42,
            corner_radius=12,
            fg_color=config.ACCENT_COLOR,
            hover_color="#A8723F",
            text_color=config.BG_COLOR,
            text_color_disabled="#5A4A3A",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=42,
        corner_radius=12,
        fg_color=config.SECONDARY_BG,
        hover_color="#202833",
        border_width=1,
        border_color="#2A323D",
        text_color=config.TEXT_COLOR,
        text_color_disabled="#555C66",
        font=ctk.CTkFont(size=14),
    )