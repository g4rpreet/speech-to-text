# ui/saved_transcripts.py
# The "Saved Transcripts" page: list of saved files on the left,
# preview on the right, and buttons to load, copy, delete or open the folder.

import os
from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

import config
from modules import file_manager
from ui.components import make_button


class SavedTranscriptsPage(ctk.CTkFrame):
    """Browse, preview, load and delete saved transcripts."""

    def __init__(self, master, dashboard, go_to_dashboard):
        super().__init__(master, corner_radius=0, fg_color=config.BG_COLOR)

        self.dashboard = dashboard              # to load text into its editor
        self.go_to_dashboard = go_to_dashboard  # function that switches page
        self.selected = None                    # Path of the selected file
        self.item_buttons = {}                  # Path -> list button
        self.message_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ----- Header -----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=30, pady=(25, 10))
        ctk.CTkLabel(
            header, text="Saved Transcripts",
            font=ctk.CTkFont(size=26, weight="bold"), text_color=config.TEXT_COLOR,
        ).pack(anchor="w")
        ctk.CTkLabel(
            header, text="Files saved in the transcripts folder, newest first.",
            font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT,
        ).pack(anchor="w")

        # ----- Left: list of files -----
        self.file_list = ctk.CTkScrollableFrame(
            self, width=300, fg_color=config.SECONDARY_BG, corner_radius=14
        )
        self.file_list.grid(row=1, column=0, sticky="ns", padx=(30, 10), pady=5)

        # ----- Right: preview -----
        self.preview = ctk.CTkTextbox(
            self, fg_color=config.SECONDARY_BG, text_color=config.TEXT_COLOR,
            corner_radius=14, font=ctk.CTkFont(size=15), wrap="word",
        )
        self.preview.grid(row=1, column=1, sticky="nsew", padx=(10, 30), pady=5)
        self.preview.configure(state="disabled")

        # ----- Buttons -----
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=2, column=0, columnspan=2, sticky="ew", padx=30, pady=(10, 0))

        make_button(buttons, "Load into Editor", self.on_load, primary=True, width=150
                    ).pack(side="left", padx=(0, 8))
        make_button(buttons, "Copy Text", self.on_copy, width=110).pack(side="left", padx=8)
        make_button(buttons, "Delete", self.on_delete, width=100).pack(side="left", padx=8)

        make_button(buttons, "Open Folder", self.on_open_folder, width=120
                    ).pack(side="right", padx=(8, 0))
        make_button(buttons, "Refresh", self.refresh, width=100).pack(side="right", padx=8)

        # ----- Message line -----
        self.message_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13), text_color=config.MUTED_TEXT
        )
        self.message_label.grid(
            row=3, column=0, columnspan=2, sticky="w", padx=34, pady=(8, 20)
        )

    # ------------------------------------------------------------------
    # Called by main.py every time this page is shown
    # ------------------------------------------------------------------
    def on_show(self):
        self.refresh()

    # ------------------------------------------------------------------
    # List handling
    # ------------------------------------------------------------------
    def refresh(self):
        """Rebuild the list of files from the transcripts folder."""
        for widget in self.file_list.winfo_children():
            widget.destroy()
        self.item_buttons = {}

        try:
            files = file_manager.list_transcripts()
        except OSError as error:
            self.show_message(f"Could not read the folder: {error}", config.ERROR_COLOR)
            files = []

        if not files:
            ctk.CTkLabel(
                self.file_list, text="No saved transcripts yet.",
                text_color=config.MUTED_TEXT, font=ctk.CTkFont(size=13),
            ).pack(padx=10, pady=20)
            self.selected = None
            self.set_preview("")
            return

        for path in files:
            try:
                saved_at = datetime.fromtimestamp(path.stat().st_mtime)
                label = saved_at.strftime("%d %b %Y, %H:%M:%S")
            except OSError:
                label = "Unknown date"

            button = ctk.CTkButton(
                self.file_list,
                text=f"{label}\n{path.name}",
                anchor="w", height=52, corner_radius=10,
                fg_color="transparent", hover_color=config.BG_COLOR,
                text_color=config.TEXT_COLOR, font=ctk.CTkFont(size=12),
                command=lambda p=path: self.select(p),
            )
            button.pack(fill="x", padx=4, pady=3)
            self.item_buttons[path] = button

        # Keep the previous selection if it still exists, else select the newest
        if self.selected in self.item_buttons:
            self.select(self.selected)
        else:
            self.select(files[0])

    def select(self, path):
        """Highlight a file and show its content in the preview."""
        self.selected = path
        for item_path, button in self.item_buttons.items():
            if item_path == path:
                button.configure(fg_color=config.ACCENT_COLOR, text_color=config.BG_COLOR)
            else:
                button.configure(fg_color="transparent", text_color=config.TEXT_COLOR)

        try:
            self.set_preview(file_manager.read_transcript(path))
        except OSError as error:
            self.set_preview("")
            self.show_message(f"Could not open the file: {error}", config.ERROR_COLOR)

    def set_preview(self, text):
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")

    # ------------------------------------------------------------------
    # Button actions
    # ------------------------------------------------------------------
    def on_load(self):
        if self.selected is None:
            self.show_message("Select a transcript first.", config.WARNING_COLOR)
            return

        try:
            text = file_manager.read_transcript(self.selected)
        except OSError as error:
            self.show_message(f"Could not open the file: {error}", config.ERROR_COLOR)
            return

        # Ask before replacing text that is already in the editor
        if self.dashboard.get_text().strip():
            replace = messagebox.askyesno(
                "Replace current text?",
                "The editor already contains text.\n"
                "Replace it with this saved transcript?",
            )
            if not replace:
                return

        self.dashboard.textbox.delete("1.0", "end")
        self.dashboard.textbox.insert("1.0", text.rstrip("\n"))
        self.dashboard.update_counters()
        self.go_to_dashboard()
        self.dashboard.show_message("Transcript loaded into the editor.", config.SUCCESS_COLOR)

    def on_copy(self):
        if self.selected is None:
            self.show_message("Select a transcript first.", config.WARNING_COLOR)
            return
        try:
            text = file_manager.read_transcript(self.selected)
        except OSError as error:
            self.show_message(f"Could not open the file: {error}", config.ERROR_COLOR)
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.show_message("Transcript copied to clipboard!", config.SUCCESS_COLOR)

    def on_delete(self):
        if self.selected is None:
            self.show_message("Select a transcript first.", config.WARNING_COLOR)
            return

        sure = messagebox.askyesno(
            "Delete transcript?",
            f"Permanently delete this file?\n\n{self.selected.name}",
        )
        if not sure:
            return

        try:
            file_manager.delete_transcript(self.selected)
        except OSError as error:
            self.show_message(f"Could not delete the file: {error}", config.ERROR_COLOR)
            return

        self.selected = None
        self.refresh()
        self.show_message("Transcript deleted.", config.SUCCESS_COLOR)

    def on_open_folder(self):
        folder = file_manager.get_transcript_folder()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))  # opens File Explorer (Windows only)
        except (OSError, AttributeError) as error:
            self.show_message(f"Could not open the folder: {error}", config.ERROR_COLOR)

    # ------------------------------------------------------------------
    def show_message(self, text, color=config.MUTED_TEXT, milliseconds=5000):
        if self.message_job is not None:
            self.after_cancel(self.message_job)
        self.message_label.configure(text=text, text_color=color)
        self.message_job = self.after(
            milliseconds, lambda: self.message_label.configure(text="")
        )