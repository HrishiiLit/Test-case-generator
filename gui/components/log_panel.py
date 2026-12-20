"""Real-time log output console widget."""
import time
import customtkinter as ctk
import pyperclip
from typing import Callable, Optional

from gui.components.toast import ToastNotification
from gui.theme import (
    PALETTE,
    RADIUS_BADGE,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_badge,
    font_caption,
    font_mono,
    font_subheading,
    make_badge_colors,
)


class LogPanel(ctk.CTkFrame):
    """Real-time scrolling log console for subprocess output."""

    def __init__(
        self,
        parent,
        title: str = "Execution Log",
        height: int = 220,
        on_stop: Optional[Callable[[], None]] = None,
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
        self.height = height
        self.on_stop = on_stop
        self._run_started_at: Optional[float] = None
        self._timer_job: Optional[str] = None
        self._line_count = 0

        self._build_ui(title)

    def _build_ui(self, title: str):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(10, 6))

        self.title_lbl = ctk.CTkLabel(
            header,
            text=title,
            font=font_subheading(),
            text_color=PALETTE["text_primary"],
        )
        self.title_lbl.pack(side="left")

        text_col, bg_col = make_badge_colors("neutral")
        self.status_badge = ctk.CTkLabel(
            header,
            text="IDLE",
            font=font_badge(),
            text_color=text_col,
            fg_color=bg_col,
            corner_radius=RADIUS_BADGE,
            padx=8,
            pady=2,
        )
        self.status_badge.pack(side="left", padx=(10, 8))

        self.meta_lbl = ctk.CTkLabel(
            header,
            text="",
            font=font_mono(11),
            text_color=PALETTE["text_muted"],
        )
        self.meta_lbl.pack(side="left")

        # Right-side action buttons
        btn_box = ctk.CTkFrame(header, fg_color="transparent")
        btn_box.pack(side="right")

        self.stop_btn = ctk.CTkButton(
            btn_box,
            text="■ Stop",
            font=font_caption(),
            width=68,
            height=26,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["danger"],
            hover_color=PALETTE["danger_hover"],
            text_color=PALETTE["on_accent"],
            command=self._handle_stop,
        )
        # Packed only while running if on_stop callback is supplied

        self.autoscroll_var = ctk.BooleanVar(value=True)
        self.autoscroll_cb = ctk.CTkCheckBox(
            btn_box,
            text="Auto-scroll",
            variable=self.autoscroll_var,
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
            checkbox_width=16,
            checkbox_height=16,
            border_width=2,
        )
        self.autoscroll_cb.pack(side="left", padx=(6, 8))

        copy_btn = ctk.CTkButton(
            btn_box,
            text="Copy Log",
            font=font_caption(),
            width=74,
            height=26,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            command=self._copy_log,
        )
        copy_btn.pack(side="left", padx=4)

        clear_btn = ctk.CTkButton(
            btn_box,
            text="Clear",
            font=font_caption(),
            width=58,
            height=26,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_secondary"],
            command=self.clear,
        )
        clear_btn.pack(side="left", padx=(4, 0))

        # Read-only terminal text area (temporarily unlocked for appends/clears)
        self.textbox = ctk.CTkTextbox(
            self,
            wrap="none",
            font=font_mono(12),
            height=self.height,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["bg_terminal"],
            text_color=PALETTE["text_primary"],
            border_width=1,
            border_color=PALETTE["border_subtle"],
            state="disabled",
        )
        self.textbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _handle_stop(self):
        if self.on_stop:
            self.on_stop()

    def _tick_timer(self):
        try:
            if not self.winfo_exists() or self._run_started_at is None:
                return
            elapsed = time.monotonic() - self._run_started_at
            self.meta_lbl.configure(text=f"{elapsed:.1f}s  •  {self._line_count} lines")
            self._timer_job = self.after(200, self._tick_timer)
        except Exception:
            self._timer_job = None

    def _stop_timer(self):
        if self._timer_job is not None:
            try:
                self.after_cancel(self._timer_job)
            except Exception:
                pass
            self._timer_job = None

    def append_line(self, line: str):
        """Append line safely from any thread."""
        def _append():
            if not self.winfo_exists() or not self.textbox.winfo_exists():
                return
            self.textbox.configure(state="normal")
            self.textbox.insert("end", line)
            self.textbox.configure(state="disabled")
            self._line_count += line.count("\n") or 1
            if self.autoscroll_var.get():
                self.textbox.see("end")

        try:
            self.after(0, _append)
        except Exception:
            pass

    def set_status(self, status: str, kind: str = "neutral"):
        """Update the status pill (e.g. RUNNING, SUCCESS, FAILED, IDLE)."""
        text_col, bg_col = make_badge_colors(kind)

        def _update():
            if not self.winfo_exists() or not self.status_badge.winfo_exists():
                return
            self.status_badge.configure(
                text=status.upper(),
                text_color=text_col,
                fg_color=bg_col,
            )
            if kind == "running":
                self._run_started_at = time.monotonic()
                self._stop_timer()
                self._tick_timer()
                if self.on_stop:
                    self.stop_btn.pack(side="left", padx=(0, 8))
            else:
                self._stop_timer()
                if self.on_stop:
                    self.stop_btn.pack_forget()
                if self._run_started_at is not None:
                    elapsed = time.monotonic() - self._run_started_at
                    self.meta_lbl.configure(text=f"{elapsed:.1f}s  •  {self._line_count} lines")
                    self._run_started_at = None

        try:
            self.after(0, _update)
        except Exception:
            pass

    def clear(self):
        if self.winfo_exists() and self.textbox.winfo_exists():
            self.textbox.configure(state="normal")
            self.textbox.delete("1.0", "end")
            self.textbox.configure(state="disabled")
            self._line_count = 0
            self._run_started_at = None
            self._stop_timer()
            self.meta_lbl.configure(text="")
            self.set_status("IDLE", "neutral")

    def _copy_log(self):
        content = self.textbox.get("1.0", "end-1c")
        if content:
            pyperclip.copy(content)
            ToastNotification.show(self.winfo_toplevel(), "Log copied to clipboard!", "info")
