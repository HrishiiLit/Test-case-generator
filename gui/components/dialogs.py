"""Modal dialogs for inputs and confirmations."""
import re
import customtkinter as ctk
from typing import Optional, Callable

from gui.utils.prompt import (
    DEFAULT_TESTCASE_COUNT,
    MIN_TESTCASE_COUNT,
    MAX_TESTCASE_COUNT,
    format_failure_mode_summary,
    parse_testcase_count,
)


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


class CopyPromptDialog(ctk.CTkToplevel):
    """Dialog for selecting testcase count and TLE/MLE targets before copying PROMPT.md."""

    PRESETS = (10, 15, 20, 25, 30, 50)

    def __init__(
        self,
        parent,
        default_count: int = DEFAULT_TESTCASE_COUNT,
        on_copy: Optional[Callable[[int, bool, bool], None]] = None,
    ):
        super().__init__(parent)
        self.title("Copy PROMPT.md — Customize Options")
        self.geometry("530x465")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.on_copy = on_copy
        self.result: Optional[tuple] = None
        self._preset_buttons = {}
        self.tle_var = ctk.BooleanVar(value=False)
        self.mle_var = ctk.BooleanVar(value=False)

        if not isinstance(default_count, int) or default_count < MIN_TESTCASE_COUNT:
            default_count = DEFAULT_TESTCASE_COUNT

        self._build_ui(default_count)
        self._center_window(parent)

        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self._confirm())

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass
        super().destroy()

    def _center_window(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 2)}")

    def _build_ui(self, default_count: int):
        ctk.CTkLabel(
            self,
            text="Select Number of Testcases to Generate",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(padx=24, pady=(20, 4), fill="x")

        ctk.CTkLabel(
            self,
            text="PROMPT.md will be updated with your chosen count before copying to clipboard.",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        ).pack(padx=24, pady=(0, 14), fill="x")

        # Stepper & Entry Row
        selector_row = ctk.CTkFrame(self, fg_color="transparent")
        selector_row.pack(padx=24, pady=(0, 10), fill="x")

        ctk.CTkLabel(
            selector_row,
            text="Testcases:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left", padx=(0, 12))

        minus_btn = ctk.CTkButton(
            selector_row,
            text="−",
            width=36,
            height=36,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda: self._step(-1),
        )
        minus_btn.pack(side="left", padx=(0, 6))

        self.count_entry = ctk.CTkEntry(
            selector_row,
            width=90,
            height=36,
            font=ctk.CTkFont(size=15, weight="bold"),
            justify="center",
        )
        self.count_entry.insert(0, str(default_count))
        self.count_entry.pack(side="left")
        self.count_entry.focus_set()
        self.count_entry.select_range(0, "end")
        self.count_entry.bind("<KeyRelease>", lambda e: self._on_value_changed())

        plus_btn = ctk.CTkButton(
            selector_row,
            text="+",
            width=36,
            height=36,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda: self._step(1),
        )
        plus_btn.pack(side="left", padx=(6, 12))

        ctk.CTkLabel(
            selector_row,
            text=f"(Default: {DEFAULT_TESTCASE_COUNT})",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(side="left")

        # Quick Presets Row
        presets_row = ctk.CTkFrame(self, fg_color="transparent")
        presets_row.pack(padx=24, pady=(0, 10), fill="x")

        ctk.CTkLabel(
            presets_row,
            text="Presets:",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(side="left", padx=(0, 8))

        for val in self.PRESETS:
            btn = ctk.CTkButton(
                presets_row,
                text=str(val),
                width=42,
                height=26,
                font=ctk.CTkFont(size=11, weight="bold"),
                border_width=1,
                command=lambda v=val: self._set_count(v),
            )
            btn.pack(side="left", padx=3)
            self._preset_buttons[val] = btn

        # Stress / Failure Mode Targeting (TLE / MLE)
        stress_box = ctk.CTkFrame(self, corner_radius=8, fg_color=("gray92", "gray16"))
        stress_box.pack(padx=24, pady=(2, 8), fill="x")

        ctk.CTkLabel(
            stress_box,
            text="Stress / Failure Mode Target (Optional):",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        ).pack(padx=12, pady=(8, 4), fill="x")

        checks_row = ctk.CTkFrame(stress_box, fg_color="transparent")
        checks_row.pack(padx=12, pady=(0, 8), fill="x")

        self.tle_cb = ctk.CTkCheckBox(
            checks_row,
            text="⏱ TLE (Time Limit Exceeded)",
            variable=self.tle_var,
            font=ctk.CTkFont(size=12),
            checkbox_width=18,
            checkbox_height=18,
            command=self._on_value_changed,
        )
        self.tle_cb.pack(side="left", padx=(0, 18))

        self.mle_cb = ctk.CTkCheckBox(
            checks_row,
            text="🧠 MLE (Memory Limit Exceeded)",
            variable=self.mle_var,
            font=ctk.CTkFont(size=12),
            checkbox_width=18,
            checkbox_height=18,
            command=self._on_value_changed,
        )
        self.mle_cb.pack(side="left")

        # Validation Error Label
        self.error_lbl = ctk.CTkLabel(
            self,
            text="",
            text_color="#E81123",
            font=ctk.CTkFont(size=11),
            anchor="w",
        )
        self.error_lbl.pack(padx=24, pady=(0, 4), fill="x")

        # Live Prompt Preview Card
        preview_box = ctk.CTkFrame(self, corner_radius=8, fg_color=("gray90", "gray17"))
        preview_box.pack(padx=24, pady=(0, 14), fill="both", expand=True)

        ctk.CTkLabel(
            preview_box,
            text="Prompt Updates Applied:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="gray",
            anchor="w",
        ).pack(padx=12, pady=(8, 4), fill="x")

        self.preview_lbl = ctk.CTkLabel(
            preview_box,
            text="",
            font=ctk.CTkFont(family="Consolas", size=11),
            justify="left",
            anchor="nw",
        )
        self.preview_lbl.pack(padx=12, pady=(0, 10), fill="both", expand=True)

        # Action Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(padx=24, pady=(0, 16), fill="x")

        cancel_btn = ctk.CTkButton(
            btn_row,
            text="Cancel",
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            width=90,
            height=34,
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        self.copy_btn = ctk.CTkButton(
            btn_row,
            text=f"📋 Copy Prompt ({default_count} testcases)",
            height=34,
            fg_color="#0078D4",
            hover_color="#005A9E",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._confirm,
        )
        self.copy_btn.pack(side="right")

        self._on_value_changed()

    def _step(self, delta: int):
        try:
            current = parse_testcase_count(self.count_entry.get())
        except ValueError:
            current = DEFAULT_TESTCASE_COUNT
        new_val = max(MIN_TESTCASE_COUNT, min(MAX_TESTCASE_COUNT, current + delta))
        self._set_count(new_val)

    def _set_count(self, value: int):
        self.count_entry.delete(0, "end")
        self.count_entry.insert(0, str(value))
        self._on_value_changed()

    def _on_value_changed(self):
        try:
            count = parse_testcase_count(self.count_entry.get())
            target_tle = bool(self.tle_var.get())
            target_mle = bool(self.mle_var.get())
            mode_summary = format_failure_mode_summary(target_tle, target_mle)
            unit = "testcase" if count == 1 else "testcases"

            self.error_lbl.configure(text="")
            btn_suffix = f" • {mode_summary}" if mode_summary else ""
            self.copy_btn.configure(
                state="normal",
                text=f"📋 Copy Prompt ({count} {unit}{btn_suffix})",
            )

            preview_lines = [
                f'• Target: exactly {count} test cases (testcases={count})',
                f'• API:    spec = Problem(name="Problem Name", testcases={count})',
                f"• Rule:   10. testcases count: Set to {count} test cases total.",
            ]
            if target_tle:
                preview_lines.append("• TLE:    Force dedicated case_tle_* cases (overrides Step 3 skip)")
            if target_mle:
                preview_lines.append("• MLE:    Inject MLE Considerations + require case_mle_* cases")

            self.preview_lbl.configure(
                text="\n".join(preview_lines),
                text_color=("gray15", "gray85"),
            )
            self._highlight_preset(count)
        except ValueError as err:
            self.error_lbl.configure(text=str(err))
            self.copy_btn.configure(state="disabled", text="📋 Copy Prompt")
            self.preview_lbl.configure(
                text="Enter a valid testcase count to preview prompt changes.",
                text_color="gray",
            )
            self._highlight_preset(None)

    def _highlight_preset(self, active_value: Optional[int]):
        for val, btn in self._preset_buttons.items():
            if val == active_value:
                btn.configure(fg_color="#0078D4", text_color="white", border_color="#0078D4")
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=("gray10", "gray90"),
                    border_color=("gray65", "gray40"),
                )

    def _confirm(self):
        try:
            count = parse_testcase_count(self.count_entry.get())
        except ValueError as err:
            self.error_lbl.configure(text=str(err))
            return

        target_tle = bool(self.tle_var.get())
        target_mle = bool(self.mle_var.get())
        self.result = (count, target_tle, target_mle)
        on_copy = self.on_copy
        self.destroy()
        if on_copy:
            on_copy(count, target_tle, target_mle)
