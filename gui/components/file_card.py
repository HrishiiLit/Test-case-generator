"""Reusable card component for solution.cpp, spec.py, and checker.py."""
import os
import re
import sys
import shutil
import subprocess
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
import pyperclip
from typing import Optional, Callable

from gui.components.toast import ToastNotification
from gui.components.dialogs import ConfirmDialog
from gui.components.code_viewer import CodeViewerDialog


class FileCard(ctk.CTkFrame):
    """Card widget representing a single problem file with paste/view/import actions."""

    def __init__(
        self,
        parent,
        filename: str,
        problem_dir: Path,
        is_required: bool = True,
        description: str = "",
        on_file_changed: Optional[Callable[[], None]] = None,
        **kwargs,
    ):
        super().__init__(parent, corner_radius=10, border_width=1, border_color=("gray80", "gray30"), **kwargs)
        self.filename = filename
        self.problem_dir = Path(problem_dir)
        self.is_required = is_required
        self.description = description
        self.on_file_changed = on_file_changed

        self._build_ui()
        self.refresh()

    @property
    def file_path(self) -> Path:
        return self.problem_dir / self.filename

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        # Header: File Name + Required/Optional Tag
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=14, pady=(12, 4))

        file_icon = "📄"
        if self.filename.endswith(".cpp"):
            file_icon = "⚡"
        elif self.filename.endswith(".py"):
            file_icon = "🐍"

        title_lbl = ctk.CTkLabel(
            hdr,
            text=f"{file_icon} {self.filename}",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        title_lbl.pack(side="left")

        tag_text = "REQUIRED" if self.is_required else "OPTIONAL"
        tag_fg = ("#D0E4FF", "#133C64") if self.is_required else ("gray85", "gray25")
        tag_col = ("#005FB8", "#5EA0F8") if self.is_required else "gray"

        tag = ctk.CTkLabel(
            hdr,
            text=tag_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=tag_col,
            fg_color=tag_fg,
            corner_radius=4,
            padx=6,
            pady=2,
        )
        tag.pack(side="right")

        # Description
        if self.description:
            desc_lbl = ctk.CTkLabel(
                self,
                text=self.description,
                font=ctk.CTkFont(size=11),
                text_color="gray",
                anchor="w",
            )
            desc_lbl.pack(fill="x", padx=14, pady=(0, 6))

        # Status row
        self.status_frame = ctk.CTkFrame(self, fg_color=("gray90", "gray18"), corner_radius=6)
        self.status_frame.pack(fill="x", padx=14, pady=6)

        self.status_icon_lbl = ctk.CTkLabel(
            self.status_frame,
            text="●",
            font=ctk.CTkFont(size=12),
        )
        self.status_icon_lbl.pack(side="left", padx=(10, 4), pady=6)

        self.status_text_lbl = ctk.CTkLabel(
            self.status_frame,
            text="Checking...",
            font=ctk.CTkFont(size=12),
        )
        self.status_text_lbl.pack(side="left", padx=4, pady=6)

        self.info_lbl = ctk.CTkLabel(
            self.status_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        )
        self.info_lbl.pack(side="right", padx=(4, 10), pady=6)

        # Primary Paste Button
        self.paste_btn = ctk.CTkButton(
            self,
            text=f"📋 Paste from Clipboard",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=self._paste_from_clipboard,
        )
        self.paste_btn.pack(fill="x", padx=14, pady=(8, 4))

        # Secondary Actions Row
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=14, pady=(4, 12))

        self.view_btn = ctk.CTkButton(
            actions,
            text="👁 View/Edit",
            font=ctk.CTkFont(size=11),
            height=28,
            width=80,
            command=self._view_or_edit,
        )
        self.view_btn.pack(side="left", padx=(0, 4), expand=True, fill="x")

        self.import_btn = ctk.CTkButton(
            actions,
            text="📂 Import...",
            font=ctk.CTkFont(size=11),
            height=28,
            width=75,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._import_from_file,
        )
        self.import_btn.pack(side="left", padx=4, expand=True, fill="x")

        self.open_ext_btn = ctk.CTkButton(
            actions,
            text="🚀 Editor",
            font=ctk.CTkFont(size=11),
            height=28,
            width=65,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_in_external_editor,
        )
        self.open_ext_btn.pack(side="left", padx=4, expand=True, fill="x")

        self.clear_btn = ctk.CTkButton(
            actions,
            text="🗑",
            font=ctk.CTkFont(size=12),
            height=28,
            width=32,
            fg_color="transparent",
            hover_color=("#FCD9D7", "#4D1B17"),
            text_color="#C42B1C",
            command=self._clear_file,
        )
        self.clear_btn.pack(side="left", padx=(4, 0))

    def refresh(self):
        """Update file status on card."""
        target = self.file_path
        if target.exists() and target.is_file():
            size_bytes = target.stat().st_size
            try:
                content = target.read_text(encoding="utf-8", errors="replace")
                lines = len(content.splitlines())
            except Exception:
                lines = "?"

            if size_bytes < 1024:
                size_str = f"{size_bytes} B"
            else:
                size_str = f"{size_bytes / 1024:.1f} KB"

            self.status_icon_lbl.configure(text="✓", text_color="#107C41")
            self.status_text_lbl.configure(text="Present", text_color="#107C41")
            self.info_lbl.configure(text=f"{lines} lines • {size_str}")

            self.view_btn.configure(state="normal")
            self.clear_btn.configure(state="normal")
            self.open_ext_btn.configure(state="normal")
        else:
            if self.is_required:
                self.status_icon_lbl.configure(text="✕", text_color="#C42B1C")
                self.status_text_lbl.configure(text="Missing", text_color="#C42B1C")
            else:
                self.status_icon_lbl.configure(text="○", text_color="gray")
                self.status_text_lbl.configure(text="Not Created", text_color="gray")
            self.info_lbl.configure(text="No file yet")

            self.view_btn.configure(state="normal")  # allows opening empty to write
            self.clear_btn.configure(state="disabled")
            self.open_ext_btn.configure(state="disabled")

    def _paste_from_clipboard(self):
        try:
            content = pyperclip.paste()
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Clipboard error: {e}", "error")
            return

        if not content or not content.strip():
            ToastNotification.show(
                self.winfo_toplevel(),
                f"Clipboard is empty! Copy your {self.filename} content first.",
                "warning",
            )
            return

        # Intelligent extraction of code inside markdown code fences (e.g. from ChatGPT/Claude)
        cleaned = content.strip()
        code_block_match = re.search(r"```(?:cpp|c\+\+|py|python)?\s*\n([\s\S]*?)\n```", cleaned, re.IGNORECASE)
        if code_block_match:
            cleaned = code_block_match.group(1).strip()
        elif cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 2:
                last_idx = len(lines) - 1
                while last_idx > 0 and lines[last_idx].strip() != "```":
                    last_idx -= 1
                if last_idx > 0:
                    cleaned = "\n".join(lines[1:last_idx]).strip()

        try:
            self.problem_dir.mkdir(parents=True, exist_ok=True)
            self.file_path.write_text(cleaned, encoding="utf-8")
            self.refresh()
            line_count = len(cleaned.splitlines())
            ToastNotification.show(
                self.winfo_toplevel(),
                f"Pasted into {self.filename} ({line_count} lines) ✓",
                "success",
            )
            if self.on_file_changed:
                self.on_file_changed()
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Failed to write file: {e}", "error")

    def _import_from_file(self):
        ext_filter = "*.cpp;*.cc;*.cxx" if self.filename.endswith(".cpp") else "*.py"
        file_types = [("Source Files", ext_filter), ("All Files", "*.*")]
        chosen = filedialog.askopenfilename(
            title=f"Select source for {self.filename}",
            filetypes=file_types,
        )
        if chosen:
            try:
                self.problem_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(chosen, self.file_path)
                self.refresh()
                ToastNotification.show(
                    self.winfo_toplevel(),
                    f"Imported {Path(chosen).name} into {self.filename} ✓",
                    "success",
                )
                if self.on_file_changed:
                    self.on_file_changed()
            except Exception as e:
                ToastNotification.show(self.winfo_toplevel(), f"Import failed: {e}", "error")

    def _view_or_edit(self):
        CodeViewerDialog(
            self.winfo_toplevel(),
            file_path=self.file_path,
            title=f"Edit {self.filename}",
            read_only=False,
            on_save=self._on_saved_from_viewer,
        )

    def _on_saved_from_viewer(self):
        self.refresh()
        if self.on_file_changed:
            self.on_file_changed()

    def _open_in_external_editor(self):
        if not self.file_path.exists():
            self.file_path.touch()
        try:
            if sys.platform == "win32":
                os.startfile(str(self.file_path))
            elif sys.platform == "darwin":
                subprocess.run(["open", str(self.file_path)])
            else:
                subprocess.run(["xdg-open", str(self.file_path)])
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Could not launch editor: {e}", "error")

    def _clear_file(self):
        if not self.file_path.exists():
            return

        def _do_delete():
            try:
                self.file_path.unlink()
                self.refresh()
                ToastNotification.show(
                    self.winfo_toplevel(),
                    f"Removed {self.filename}",
                    "info",
                )
                if self.on_file_changed:
                    self.on_file_changed()
            except Exception as e:
                ToastNotification.show(self.winfo_toplevel(), f"Error deleting: {e}", "error")

        ConfirmDialog(
            self.winfo_toplevel(),
            title="Delete File",
            message=f"Are you sure you want to delete {self.filename}?",
            confirm_text="Delete",
            is_danger=True,
            on_confirm=_do_delete,
        )
