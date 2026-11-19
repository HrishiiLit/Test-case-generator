"""Modal dialogs for inputs and confirmations."""
import re
import customtkinter as ctk
from typing import Optional, Callable


WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
}


class InputDialog(ctk.CTkToplevel):
    """Modern input dialog for naming contests or problems."""

    def __init__(
        self,
        parent,
        title: str,
        prompt: str,
        default_value: str = "",
        placeholder: str = "",
        disallow_spaces: bool = True,
        on_submit: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(parent)
        self.title(title)
        self.geometry("450x220")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.disallow_spaces = disallow_spaces
        self.on_submit = on_submit
        self.result: Optional[str] = None

        self._build_ui(prompt, default_value, placeholder)
        self.center_window(parent)

    def center_window(self, parent):
        self.update_idletasks()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        px = parent.winfo_x()
        py = parent.winfo_y()
        w = self.winfo_width()
        h = self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _build_ui(self, prompt: str, default_value: str, placeholder: str):
        self.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            self,
            text=prompt,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        )
        title_lbl.pack(padx=24, pady=(20, 10), fill="x")

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            font=ctk.CTkFont(size=13),
            height=38,
        )
        if default_value:
            self.entry.insert(0, default_value)
        self.entry.pack(padx=24, pady=5, fill="x")
        self.entry.focus_set()
        self.entry.bind("<Return>", lambda e: self._confirm())
        self.entry.bind("<Escape>", lambda e: self.destroy())

        self.error_lbl = ctk.CTkLabel(
            self,
            text="",
            text_color="#E81123",
            font=ctk.CTkFont(size=11),
            anchor="w",
        )
        self.error_lbl.pack(padx=24, pady=(2, 10), fill="x")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(padx=24, pady=(0, 16), fill="x")

        cancel_btn = ctk.CTkButton(
            btn_row,
            text="Cancel",
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            width=90,
            height=32,
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        ok_btn = ctk.CTkButton(
            btn_row,
            text="Create",
            width=90,
            height=32,
            command=self._confirm,
        )
        ok_btn.pack(side="right")

    def _confirm(self):
        val = self.entry.get().strip()
        if not val:
            self.error_lbl.configure(text="Name cannot be empty.")
            return

        if self.disallow_spaces and " " in val:
            # Auto convert spaces to underscores
            val = val.replace(" ", "_")

        if val.upper() in WINDOWS_RESERVED_NAMES:
            self.error_lbl.configure(text=f"'{val}' is a Windows reserved system name.")
            return

        # Validate alphanumeric and underscore/dash
        if not re.match(r"^[A-Za-z0-9_\-]+$", val):
            self.error_lbl.configure(text="Only letters, numbers, hyphens and underscores allowed.")
            return

        self.result = val
        if self.on_submit:
            self.on_submit(val)
        self.destroy()


class ConfirmDialog(ctk.CTkToplevel):
    """Modern confirmation dialog."""

    def __init__(
        self,
        parent,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        is_danger: bool = False,
        on_confirm: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent)
        self.title(title)
        self.geometry("420x180")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.on_confirm = on_confirm

        msg_lbl = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=13),
            wraplength=380,
            justify="left",
        )
        msg_lbl.pack(padx=24, pady=(24, 20), fill="both", expand=True)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(padx=24, pady=(0, 16), fill="x")

        cancel_btn = ctk.CTkButton(
            btn_row,
            text="Cancel",
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            width=85,
            height=32,
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        btn_color = "#C42B1C" if is_danger else None
        hover_color = "#8A180E" if is_danger else None
        ok_btn = ctk.CTkButton(
            btn_row,
            text=confirm_text,
            fg_color=btn_color,
            hover_color=hover_color,
            width=85,
            height=32,
            command=self._do_confirm,
        )
        ok_btn.pack(side="right")

        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self._do_confirm())

        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 2)}")

    def _do_confirm(self):
        try:
            self.grab_release()
        except Exception:
            pass
        if self.on_confirm:
            self.on_confirm()
        self.destroy()
