"""Modal code/text viewer and editor."""
import os
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
import pyperclip
from typing import Optional, Callable

from gui.components.toast import ToastNotification
from gui.theme import (
    PALETTE,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_caption,
    font_heading,
    font_mono,
    font_subheading,
)


class CodeViewerDialog(ctk.CTkToplevel):
    """View and optionally edit a file directly in the GUI."""

    def __init__(
        self,
        parent,
        file_path: Path,
        title: Optional[str] = None,
        read_only: bool = False,
        on_save: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent, fg_color=PALETTE["bg_surface"])
        self.file_path = Path(file_path)
        self.on_save = on_save
        self.read_only = read_only

        display_title = title or f"Viewing: {self.file_path.name}"
        self.title(display_title)
        self.geometry("880x620")
        self.minsize(620, 420)
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._load_file()
        self._center(parent)

        self.bind("<Escape>", lambda e: self.destroy())
        if not self.read_only:
            self.bind("<Control-s>", lambda e: (self._save_file(), "break")[1])

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass
        super().destroy()

    def _center(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 2)}")

    def _build_ui(self):
        # Header bar
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(14, 8))

        info_frame = ctk.CTkFrame(header, fg_color="transparent")
        info_frame.pack(side="left", fill="x", expand=True)

        self.title_lbl = ctk.CTkLabel(
            info_frame,
            text=self.file_path.name,
            font=font_heading(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.path_lbl = ctk.CTkLabel(
            info_frame,
            text=str(self.file_path),
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        )
        self.path_lbl.pack(anchor="w")

        btn_row = ctk.CTkFrame(header, fg_color="transparent")
        btn_row.pack(side="right")

        copy_btn = ctk.CTkButton(
            btn_row,
            text="Copy All",
            font=font_caption(),
            width=84,
            height=30,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["bg_elevated"],
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._copy_all,
        )
        copy_btn.pack(side="left", padx=4)

        ext_btn = ctk.CTkButton(
            btn_row,
            text="Open External",
            font=font_caption(),
            width=106,
            height=30,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._open_external,
        )
        ext_btn.pack(side="left", padx=4)

        if not self.read_only:
            self.save_btn = ctk.CTkButton(
                btn_row,
                text="Save (Ctrl+S)",
                font=font_subheading(),
                width=112,
                height=30,
                corner_radius=RADIUS_CONTROL,
                fg_color=PALETTE["success"],
                hover_color=PALETTE["success_hover"],
                text_color=PALETTE["on_accent"],
                cursor="hand2",
                command=self._save_file,
            )
            self.save_btn.pack(side="left", padx=(4, 0))

        # Text Editor
        text_frame = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        text_frame.pack(fill="both", expand=True, padx=18, pady=4)

        self.textbox = ctk.CTkTextbox(
            text_frame,
            wrap="none",
            font=font_mono(13),
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["bg_terminal"],
            text_color=PALETTE["text_primary"],
        )
        self.textbox.pack(fill="both", expand=True, padx=6, pady=6)

        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=18, pady=(6, 14))

        self.status_lbl = ctk.CTkLabel(
            footer,
            text="Lines: 0 · Size: 0 bytes",
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
        )
        self.status_lbl.pack(side="left")

        close_btn = ctk.CTkButton(
            footer,
            text="Close (Esc)",
            font=font_caption(),
            width=96,
            height=30,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.destroy,
        )
        close_btn.pack(side="right")

    def _load_file(self):
        if not self.file_path.exists():
            self.textbox.insert("1.0", f"# File does not exist yet: {self.file_path.name}\n")
            if self.read_only:
                self.textbox.configure(state="disabled")
            return

        try:
            content = self.file_path.read_text(encoding="utf-8", errors="replace")
            self.textbox.insert("1.0", content)
            line_count = len(content.splitlines())
            size_kb = len(content.encode("utf-8")) / 1024
            mode_tag = "Read-only" if self.read_only else "Editable"
            self.status_lbl.configure(
                text=f"Lines: {line_count}  ·  Size: {size_kb:.2f} KB  ·  {mode_tag}"
            )
            if self.read_only:
                self.textbox.configure(state="disabled")
        except Exception as e:
            self.textbox.insert("1.0", f"Error reading file: {e}")

    def _copy_all(self):
        content = self.textbox.get("1.0", "end-1c")
        pyperclip.copy(content)
        ToastNotification.show(self, f"Copied {self.file_path.name} to clipboard!", "success")

    def _save_file(self):
        if self.read_only:
            return
        content = self.textbox.get("1.0", "end-1c")
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            self.file_path.write_text(content, encoding="utf-8")
            line_count = len(content.splitlines())
            size_kb = len(content.encode("utf-8")) / 1024
            self.status_lbl.configure(text=f"Lines: {line_count}  ·  Size: {size_kb:.2f} KB  ·  Saved ✓")
            ToastNotification.show(self, f"Saved {self.file_path.name}!", "success")
            if self.on_save:
                self.on_save()
        except Exception as e:
            ToastNotification.show(self, f"Failed to save: {e}", "error")

    def _open_external(self):
        if not self.file_path.exists():
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            self.file_path.touch()

        try:
            if sys.platform == "win32":
                os.startfile(str(self.file_path))
            elif sys.platform == "darwin":
                subprocess.run(["open", str(self.file_path)])
            else:
                subprocess.run(["xdg-open", str(self.file_path)])
        except Exception as e:
            ToastNotification.show(self, f"Could not launch editor: {e}", "error")
