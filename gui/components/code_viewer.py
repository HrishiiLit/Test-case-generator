"""Modal code/text viewer and editor."""
import os
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
import pyperclip
from typing import Optional, Callable
from gui.components.toast import ToastNotification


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
        super().__init__(parent)
        self.file_path = Path(file_path)
        self.on_save = on_save
        self.read_only = read_only

        display_title = title or f"Viewing: {self.file_path.name}"
        self.title(display_title)
        self.geometry("850x600")
        self.minsize(600, 400)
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
        header.pack(fill="x", padx=16, pady=(12, 6))

        info_frame = ctk.CTkFrame(header, fg_color="transparent")
        info_frame.pack(side="left", fill="x", expand=True)

        self.title_lbl = ctk.CTkLabel(
            info_frame,
            text=self.file_path.name,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.path_lbl = ctk.CTkLabel(
            info_frame,
            text=str(self.file_path),
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        self.path_lbl.pack(anchor="w")

        btn_row = ctk.CTkFrame(header, fg_color="transparent")
        btn_row.pack(side="right")

        copy_btn = ctk.CTkButton(
            btn_row,
            text="📋 Copy All",
            width=90,
            height=28,
            command=self._copy_all,
        )
        copy_btn.pack(side="left", padx=4)

        ext_btn = ctk.CTkButton(
            btn_row,
            text="🚀 Open in Editor",
            width=110,
            height=28,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_external,
        )
        ext_btn.pack(side="left", padx=4)

        if not self.read_only:
            self.save_btn = ctk.CTkButton(
                btn_row,
                text="💾 Save",
                width=80,
                height=28,
                fg_color="#107C41",
                hover_color="#0B5A2F",
                command=self._save_file,
            )
            self.save_btn.pack(side="left", padx=4)

        # Text Editor
        text_frame = ctk.CTkFrame(self)
        text_frame.pack(fill="both", expand=True, padx=16, pady=6)

        self.textbox = ctk.CTkTextbox(
            text_frame,
            wrap="none",
            font=ctk.CTkFont(family="Consolas", size=13),
            corner_radius=6,
        )
        self.textbox.pack(fill="both", expand=True, padx=4, pady=4)

        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=(4, 12))

        self.status_lbl = ctk.CTkLabel(
            footer,
            text="Lines: 0 | Size: 0 bytes",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        )
        self.status_lbl.pack(side="left")

        close_btn = ctk.CTkButton(
            footer,
            text="Close",
            width=80,
            height=28,
            command=self.destroy,
        )
        close_btn.pack(side="right")

    def _load_file(self):
        if not self.file_path.exists():
            self.textbox.insert("1.0", f"# File does not exist yet: {self.file_path.name}\n")
            return

        try:
            content = self.file_path.read_text(encoding="utf-8", errors="replace")
            self.textbox.insert("1.0", content)
            line_count = len(content.splitlines())
            size_kb = len(content.encode("utf-8")) / 1024
            self.status_lbl.configure(text=f"Lines: {line_count} | Size: {size_kb:.2f} KB | Path: {self.file_path.name}")
            if self.read_only:
                self.textbox.configure(state="disabled")
        except Exception as e:
            self.textbox.insert("1.0", f"Error reading file: {e}")

    def _copy_all(self):
        content = self.textbox.get("1.0", "end-1c")
        pyperclip.copy(content)
        ToastNotification.show(self, f"Copied {self.file_path.name} to clipboard!", "success")

    def _save_file(self):
        content = self.textbox.get("1.0", "end-1c")
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            self.file_path.write_text(content, encoding="utf-8")
            line_count = len(content.splitlines())
            size_kb = len(content.encode("utf-8")) / 1024
            self.status_lbl.configure(text=f"Lines: {line_count} | Size: {size_kb:.2f} KB (Saved ✓)")
            ToastNotification.show(self, f"Saved {self.file_path.name} successfully!", "success")
            if self.on_save:
                self.on_save()
        except Exception as e:
            ToastNotification.show(self, f"Failed to save: {e}", "error")

    def _open_external(self):
        if not self.file_path.exists():
            # Create an empty file first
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
