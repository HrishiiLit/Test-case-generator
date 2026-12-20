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
from gui.theme import (
    PALETTE,
    RADIUS_BADGE,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_badge,
    font_body,
    font_caption,
    font_heading,
    font_mono,
    make_badge_colors,
)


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
        super().__init__(
            parent,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border"],
            **kwargs,
        )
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

        # Header: Language Tag + Filename + Required/Optional Tag
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 4))

        lang_label = "C++" if self.filename.endswith(".cpp") else "PY"
        lang_col, lang_bg = make_badge_colors("info" if self.filename.endswith(".cpp") else "warning")
        lang_pill = ctk.CTkLabel(
            hdr,
            text=lang_label,
            font=font_badge(),
            text_color=lang_col,
            fg_color=lang_bg,
            corner_radius=4,
            padx=6,
            pady=2,
        )
        lang_pill.pack(side="left", padx=(0, 8))

        title_lbl = ctk.CTkLabel(
            hdr,
            text=self.filename,
            font=font_heading(),
            text_color=PALETTE["text_primary"],
        )
        title_lbl.pack(side="left")

        tag_text = "REQUIRED" if self.is_required else "OPTIONAL"
        tag_col, tag_fg = make_badge_colors("info" if self.is_required else "neutral")

        tag = ctk.CTkLabel(
            hdr,
            text=tag_text,
            font=font_badge(),
            text_color=tag_col,
            fg_color=tag_fg,
            corner_radius=RADIUS_BADGE,
            padx=7,
            pady=2,
        )
        tag.pack(side="right")

        # Description
        if self.description:
            desc_lbl = ctk.CTkLabel(
                self,
                text=self.description,
                font=font_caption(),
                text_color=PALETTE["text_secondary"],
                anchor="w",
                justify="left",
                wraplength=290,
            )
            desc_lbl.pack(fill="x", padx=16, pady=(2, 8))

        # Status row
        self.status_frame = ctk.CTkFrame(
            self,
            fg_color=PALETTE["bg_elevated"],
            border_width=1,
            border_color=PALETTE["border_subtle"],
            corner_radius=RADIUS_CONTROL,
        )
        self.status_frame.pack(fill="x", padx=16, pady=4)

        self.status_icon_lbl = ctk.CTkLabel(
            self.status_frame,
            text="●",
            font=font_body(),
        )
        self.status_icon_lbl.pack(side="left", padx=(10, 4), pady=7)

        self.status_text_lbl = ctk.CTkLabel(
            self.status_frame,
            text="Checking...",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.status_text_lbl.pack(side="left", padx=2, pady=7)

        self.info_lbl = ctk.CTkLabel(
            self.status_frame,
            text="",
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
        )
        self.info_lbl.pack(side="right", padx=(4, 10), pady=7)

        # Primary Paste Button (Blue workflow action so Emerald stays reserved for Generate)
        self.paste_btn = ctk.CTkButton(
            self,
            text="Paste from Clipboard",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._paste_from_clipboard,
        )
        self.paste_btn.pack(fill="x", padx=16, pady=(10, 6))

        # Secondary Actions Row
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=16, pady=(2, 14))

        self.view_btn = ctk.CTkButton(
            actions,
            text="Edit",
            font=font_caption(),
            height=28,
            width=66,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["bg_elevated"],
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._view_or_edit,
        )
        self.view_btn.pack(side="left", padx=(0, 4), expand=True, fill="x")

        self.import_btn = ctk.CTkButton(
            actions,
            text="Import...",
            font=font_caption(),
            height=28,
            width=72,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._import_from_file,
        )
        self.import_btn.pack(side="left", padx=4, expand=True, fill="x")

        self.open_ext_btn = ctk.CTkButton(
            actions,
            text="Open IDE",
            font=font_caption(),
            height=28,
            width=72,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["btn_ghost_hover"],
            border_width=1,
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._open_in_external_editor,
        )
        self.open_ext_btn.pack(side="left", padx=4, expand=True, fill="x")

        self.clear_btn = ctk.CTkButton(
            actions,
            text="✕",
            font=font_body(),
            height=28,
            width=30,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["danger_soft"],
            text_color=PALETTE["danger_text"],
            cursor="hand2",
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

            self.configure(border_color=PALETTE["success_border"])
            self.status_icon_lbl.configure(text="✓", text_color=PALETTE["success_text"])
            self.status_text_lbl.configure(text="Ready", text_color=PALETTE["success_text"])
            self.info_lbl.configure(text=f"{lines} lines · {size_str}")

            self.view_btn.configure(state="normal")
            self.clear_btn.configure(state="normal")
            self.open_ext_btn.configure(state="normal")
        else:
            self.configure(border_color=PALETTE["border"])
            if self.is_required:
                self.status_icon_lbl.configure(text="✕", text_color=PALETTE["danger_text"])
                self.status_text_lbl.configure(text="Missing", text_color=PALETTE["danger_text"])
            else:
                self.status_icon_lbl.configure(text="○", text_color=PALETTE["text_muted"])
                self.status_text_lbl.configure(text="Not Created", text_color=PALETTE["text_secondary"])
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
                f"Pasted into {self.filename} ({line_count} lines)",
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
                    f"Imported {Path(chosen).name} into {self.filename}",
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
