"""Real-time log output console widget."""
import customtkinter as ctk
import pyperclip
from typing import Optional
from gui.components.toast import ToastNotification


class LogPanel(ctk.CTkFrame):
    """Real-time scrolling log console for subprocess output."""

    def __init__(self, parent, title: str = "Execution Log", height: int = 220, **kwargs):
        super().__init__(parent, **kwargs)
        self.height = height

        self._build_ui(title)

    def _build_ui(self, title: str):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=(8, 4))

        self.title_lbl = ctk.CTkLabel(
            header,
            text=f"📋 {title}",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.title_lbl.pack(side="left")

        self.status_badge = ctk.CTkLabel(
            header,
            text="IDLE",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="gray",
            fg_color=("gray85", "gray25"),
            corner_radius=4,
            padx=8,
            pady=2,
        )
        self.status_badge.pack(side="left", padx=10)

        # Right-side action buttons
        btn_box = ctk.CTkFrame(header, fg_color="transparent")
        btn_box.pack(side="right")

        self.autoscroll_var = ctk.BooleanVar(value=True)
        self.autoscroll_cb = ctk.CTkCheckBox(
            btn_box,
            text="Auto-scroll",
            variable=self.autoscroll_var,
            font=ctk.CTkFont(size=11),
            checkbox_width=18,
            checkbox_height=18,
        )
        self.autoscroll_cb.pack(side="left", padx=6)

        copy_btn = ctk.CTkButton(
            btn_box,
            text="Copy Log",
            font=ctk.CTkFont(size=11),
            width=70,
            height=24,
            command=self._copy_log,
        )
        copy_btn.pack(side="left", padx=4)

        clear_btn = ctk.CTkButton(
            btn_box,
            text="Clear",
            font=ctk.CTkFont(size=11),
            width=55,
            height=24,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.clear,
        )
        clear_btn.pack(side="left", padx=4)

        # Text area
        self.textbox = ctk.CTkTextbox(
            self,
            wrap="none",
            font=ctk.CTkFont(family="Consolas", size=12),
            height=self.height,
            corner_radius=6,
        )
        self.textbox.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def append_line(self, line: str):
        """Append line safely from any thread."""
        def _append():
            if not self.winfo_exists() or not self.textbox.winfo_exists():
                return
            self.textbox.insert("end", line)
            if self.autoscroll_var.get():
                self.textbox.see("end")

        try:
            self.after(0, _append)
        except Exception:
            pass

    def set_status(self, status: str, kind: str = "neutral"):
        """Update the status pill (e.g. RUNNING, SUCCESS, FAILED, IDLE)."""
        color_map = {
            "neutral": ("gray", ("gray85", "gray25")),
            "running": ("#1F6AA5", ("#D0E4FF", "#133C64")),
            "success": ("#107C41", ("#D3F4D9", "#114620")),
            "error": ("#C42B1C", ("#FCD9D7", "#4D1B17")),
        }
        text_col, bg_col = color_map.get(kind, color_map["neutral"])

        def _update():
            if not self.winfo_exists() or not self.status_badge.winfo_exists():
                return
            self.status_badge.configure(
                text=status.upper(),
                text_color=text_col,
                fg_color=bg_col,
            )

        try:
            self.after(0, _update)
        except Exception:
            pass

    def clear(self):
        if self.winfo_exists() and self.textbox.winfo_exists():
            self.textbox.delete("1.0", "end")
            self.set_status("IDLE", "neutral")

    def _copy_log(self):
        content = self.textbox.get("1.0", "end-1c")
        if content:
            pyperclip.copy(content)
            ToastNotification.show(self.winfo_toplevel(), "Log copied to clipboard!", "info")
