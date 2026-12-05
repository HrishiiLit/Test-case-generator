"""Problem Workspace Screen: The core workflow hub for a single problem."""
import os
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
import pyperclip
from typing import Callable, Optional

from gui.components.file_card import FileCard
from gui.components.log_panel import LogPanel
from gui.components.toast import ToastNotification
from gui.components.code_viewer import CodeViewerDialog
from gui.components.dialogs import CopyPromptDialog
from gui.utils.runner import CommandRunner
from gui.utils.config import load_config
from gui.utils.prompt import (
    DEFAULT_TESTCASE_COUNT,
    build_prompt_with_testcase_count,
    format_failure_mode_summary,
)


class ProblemWorkspace(ctk.CTkFrame):
    """Problem Workspace: Manage files, copy prompt, paste solutions/specs, and generate tests."""

    def __init__(
        self,
        parent,
        contest_name: str,
        problem_name: str,
        on_back: Callable[[], None],
        **kwargs,
    ):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.contest_name = contest_name
        self.problem_name = problem_name
        self.on_back = on_back

        self.project_root = Path(__file__).resolve().parent.parent
        self.problem_dir = self.project_root / "contests" / contest_name / problem_name
        self.problem_dir.mkdir(parents=True, exist_ok=True)
        self.prompt_md_path = self.project_root / "PROMPT.md"
        self.runner = CommandRunner()

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        # 1. Top Bar: Back button, Breadcrumb & Prominent Action Buttons
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=24, pady=(16, 8))

        left_nav = ctk.CTkFrame(top_bar, fg_color="transparent")
        left_nav.pack(side="left")

        back_btn = ctk.CTkButton(
            left_nav,
            text=f"← {self.contest_name}",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=100,
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.on_back,
        )
        back_btn.pack(side="left", padx=(0, 12))

        title_box = ctk.CTkFrame(left_nav, fg_color="transparent")
        title_box.pack(side="left")

        self.title_lbl = ctk.CTkLabel(
            title_box,
            text=f"📄 {self.problem_name}",
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.breadcrumb_lbl = ctk.CTkLabel(
            title_box,
            text=f"contests / {self.contest_name} / {self.problem_name}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        self.breadcrumb_lbl.pack(anchor="w")

        # Right-side actions: PROMPT.md Copy + Folder Opening
        right_actions = ctk.CTkFrame(top_bar, fg_color="transparent")
        right_actions.pack(side="right")

        # COPY PROMPT.MD BUTTON (Prominent primary UI feature)
        self.copy_prompt_btn = ctk.CTkButton(
            right_actions,
            text="📋 Copy PROMPT.md",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=34,
            fg_color="#0078D4",
            hover_color="#005A9E",
            command=self._copy_prompt_md,
        )
        self.copy_prompt_btn.pack(side="left", padx=4)

        open_folder_btn = ctk.CTkButton(
            right_actions,
            text="📂 Problem Folder",
            font=ctk.CTkFont(size=12),
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_problem_folder,
        )
        open_folder_btn.pack(side="left", padx=4)

        self.open_zip_btn = ctk.CTkButton(
            right_actions,
            text="📦 Open ZIP",
            font=ctk.CTkFont(size=12),
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._reveal_zip,
        )
        self.open_zip_btn.pack(side="left", padx=(4, 0))

        # 2. Main Scrollable Container for Files & Generator
        self.content_frame = ctk.CTkScrollableFrame(self, corner_radius=10)
        self.content_frame.pack(fill="both", expand=True, padx=24, pady=4)

        # File Cards Section
        section_hdr = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        section_hdr.pack(fill="x", padx=4, pady=(6, 8))

        ctk.CTkLabel(
            section_hdr,
            text="Problem Source Files",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            section_hdr,
            text="Paste your code into each card directly from your clipboard",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(side="left", padx=10)

        # 3 File Cards Grid
        cards_container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        cards_container.pack(fill="x", padx=4, pady=(0, 10))
        cards_container.grid_columnconfigure((0, 1, 2), weight=1, uniform="card")

        self.card_solution = FileCard(
            cards_container,
            filename="solution.cpp",
            problem_dir=self.problem_dir,
            is_required=True,
            description="Oracle solution used to generate and verify expected outputs.",
            on_file_changed=self._on_files_updated,
        )
        self.card_solution.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")

        self.card_spec = FileCard(
            cards_container,
            filename="spec.py",
            problem_dir=self.problem_dir,
            is_required=True,
            description="Testcase generator specification & boundary test strategies.",
            on_file_changed=self._on_files_updated,
        )
        self.card_spec.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")

        self.card_checker = FileCard(
            cards_container,
            filename="checker.py",
            problem_dir=self.problem_dir,
            is_required=False,
            description="Optional custom judge for HackerRank (partial credit / floats).",
            on_file_changed=self._on_files_updated,
        )
        self.card_checker.grid(row=0, column=2, padx=5, pady=5, sticky="nsew")

        # 3. Execution Toolbar Section
        exec_box = ctk.CTkFrame(self.content_frame, corner_radius=8, fg_color=("gray92", "gray17"))
        exec_box.pack(fill="x", padx=4, pady=(6, 12))

        exec_top = ctk.CTkFrame(exec_box, fg_color="transparent")
        exec_top.pack(fill="x", padx=16, pady=(12, 6))

        # Main Generation Buttons
        self.gen_btn = ctk.CTkButton(
            exec_top,
            text="▶ Generate Testcases",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            width=170,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=lambda: self._start_run(dry_run=False),
        )
        self.gen_btn.pack(side="left", padx=(0, 6))

        self.dry_btn = ctk.CTkButton(
            exec_top,
            text="👁 Dry Run",
            font=ctk.CTkFont(size=12),
            height=36,
            width=100,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda: self._start_run(dry_run=True),
        )
        self.dry_btn.pack(side="left", padx=6)

        self.stop_btn = ctk.CTkButton(
            exec_top,
            text="⏹ Stop",
            font=ctk.CTkFont(size=12, weight="bold"),
            height=36,
            width=80,
            fg_color="#C42B1C",
            hover_color="#8A180E",
            command=self._stop_run,
        )
        # Not packed initially; shown only while running

        self.report_btn = ctk.CTkButton(
            exec_top,
            text="📊 View Report",
            font=ctk.CTkFont(size=12),
            height=36,
            width=110,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._view_report,
        )
        self.report_btn.pack(side="left", padx=6)

        # Options on right
        opts_frame = ctk.CTkFrame(exec_top, fg_color="transparent")
        opts_frame.pack(side="right")

        # Seed option
        ctk.CTkLabel(opts_frame, text="Seed:", font=ctk.CTkFont(size=11), text_color="gray").pack(side="left", padx=(6, 2))
        self.seed_entry = ctk.CTkEntry(opts_frame, width=65, height=28, font=ctk.CTkFont(size=11))
        self.seed_entry.insert(0, "12345")
        self.seed_entry.pack(side="left", padx=(0, 8))

        # Timeout option
        ctk.CTkLabel(opts_frame, text="Timeout (s):", font=ctk.CTkFont(size=11), text_color="gray").pack(side="left", padx=(6, 2))
        self.timeout_entry = ctk.CTkEntry(opts_frame, width=50, height=28, font=ctk.CTkFont(size=11))
        self.timeout_entry.insert(0, "30")
        self.timeout_entry.pack(side="left", padx=(0, 8))

        # Checkboxes
        self.no_solve_var = ctk.BooleanVar(value=False)
        self.no_solve_cb = ctk.CTkCheckBox(
            opts_frame,
            text="No-solve (inputs only)",
            variable=self.no_solve_var,
            font=ctk.CTkFont(size=11),
            checkbox_width=16,
            checkbox_height=16,
        )
        self.no_solve_cb.pack(side="left", padx=6)

        # 4. Real-time Output Log
        self.log_panel = LogPanel(self, title=f"Run Output — {self.problem_name}", height=180)
        self.log_panel.pack(fill="x", padx=24, pady=(4, 16))

    def refresh_all(self):
        """Refresh file cards and zip status."""
        self.card_solution.refresh()
        self.card_spec.refresh()
        self.card_checker.refresh()

        zip_file = self.problem_dir / f"{self.problem_name}.zip"
        if zip_file.exists():
            size_kb = zip_file.stat().st_size / 1024
            self.open_zip_btn.configure(
                text=f"📦 ZIP ({size_kb:.1f} KB)",
                state="normal",
                text_color="#107C41",
            )
        else:
            self.open_zip_btn.configure(
                text="📦 No ZIP",
                state="disabled",
                text_color="gray",
            )

        report_file = self.problem_dir / "report.txt"
        self.report_btn.configure(state="normal" if report_file.exists() else "disabled")

    def _on_files_updated(self):
        self.refresh_all()

    def _copy_prompt_md(self):
        """Prompt user for testcase count, update prompt text, and copy to clipboard."""
        if not self.prompt_md_path.exists():
            ToastNotification.show(self.winfo_toplevel(), "PROMPT.md not found in project root!", "error")
            return

        cfg = load_config()
        default_count = cfg.get("default_testcases", DEFAULT_TESTCASE_COUNT)
        CopyPromptDialog(
            self.winfo_toplevel(),
            default_count=default_count,
            on_copy=self._perform_copy_prompt,
        )

    def _perform_copy_prompt(
        self,
        testcase_count: int,
        target_tle: bool = False,
        target_mle: bool = False,
    ):
        """Read PROMPT.md, inject testcase count and TLE/MLE targets, and copy to clipboard."""
        if not self.prompt_md_path.exists():
            ToastNotification.show(self.winfo_toplevel(), "PROMPT.md not found in project root!", "error")
            return

        try:
            raw_text = self.prompt_md_path.read_text(encoding="utf-8")
            prompt_text = build_prompt_with_testcase_count(
                raw_text,
                testcase_count,
                target_tle=target_tle,
                target_mle=target_mle,
            )
            pyperclip.copy(prompt_text)
            unit = "testcase" if testcase_count == 1 else "testcases"
            mode_summary = format_failure_mode_summary(target_tle, target_mle)
            details = f"{testcase_count} {unit}, {mode_summary}" if mode_summary else f"{testcase_count} {unit}"
            ToastNotification.show(
                self.winfo_toplevel(),
                f"Copied PROMPT.md ({details}) to clipboard! Paste into your LLM.",
                "success",
                duration_ms=3500,
            )
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Failed to copy PROMPT.md: {e}", "error")

    def _open_problem_folder(self):
        try:
            if sys.platform == "win32":
                os.startfile(str(self.problem_dir))
            elif sys.platform == "darwin":
                subprocess.run(["open", str(self.problem_dir)])
            else:
                subprocess.run(["xdg-open", str(self.problem_dir)])
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Could not open folder: {e}", "error")

    def _reveal_zip(self):
        zip_file = self.problem_dir / f"{self.problem_name}.zip"
        if not zip_file.exists():
            ToastNotification.show(self.winfo_toplevel(), "ZIP file does not exist yet. Run generation first.", "warning")
            return

        try:
            if sys.platform == "win32":
                subprocess.run(["explorer.exe", f"/select,{zip_file.resolve()}"])
            elif sys.platform == "darwin":
                subprocess.run(["open", "-R", str(zip_file)])
            else:
                subprocess.run(["xdg-open", str(zip_file.parent)])
        except Exception:
            self._open_problem_folder()

    def _view_report(self):
        report_file = self.problem_dir / "report.txt"
        if not report_file.exists():
            ToastNotification.show(self.winfo_toplevel(), "No report.txt found. Run generation with report.", "info")
            return

        CodeViewerDialog(
            self.winfo_toplevel(),
            file_path=report_file,
            title=f"Report — {self.problem_name}",
            read_only=True,
        )

    def _stop_run(self):
        if self.runner.is_running:
            self.runner.cancel()
            self.log_panel.append_line("\n[CANCELLATION REQUESTED BY USER]\n")
            ToastNotification.show(self.winfo_toplevel(), "Cancelling execution...", "warning")

    def destroy(self):
        if self.runner.is_running:
            self.runner.cancel()
        super().destroy()

    def _start_run(self, dry_run: bool = False):
        if self.runner.is_running:
            ToastNotification.show(self.winfo_toplevel(), "A task is already running!", "warning")
            return

        # Check required files
        sol = self.problem_dir / "solution.cpp"
        spec = self.problem_dir / "spec.py"

        if not spec.exists():
            ToastNotification.show(self.winfo_toplevel(), "spec.py is missing! Paste it into the spec.py card.", "warning")
            return

        if not dry_run and not self.no_solve_var.get() and not sol.exists():
            ToastNotification.show(self.winfo_toplevel(), "solution.cpp is missing! Paste it into the solution card.", "warning")
            return

        try:
            seed = int(self.seed_entry.get().strip() or 12345)
        except ValueError:
            seed = 12345

        try:
            timeout = int(self.timeout_entry.get().strip() or 30)
        except ValueError:
            timeout = 30

        cfg = load_config()
        self.log_panel.clear()
        self.log_panel.set_status("RUNNING", "running")
        self.gen_btn.configure(state="disabled")
        self.dry_btn.configure(state="disabled")
        self.stop_btn.pack(side="left", padx=6, after=self.dry_btn)

        def _line(text: str):
            self.log_panel.append_line(text)

        def _done(success: bool, code: int):
            def _apply():
                if not self.winfo_exists():
                    return
                self.stop_btn.pack_forget()
                self.gen_btn.configure(state="normal")
                self.dry_btn.configure(state="normal")
                self.log_panel.set_status("SUCCESS" if success else "FAILED", "success" if success else "error")
                self.refresh_all()
                if success and not dry_run:
                    ToastNotification.show(
                        self.winfo_toplevel(),
                        f"Test cases & {self.problem_name}.zip generated successfully!",
                        "success",
                        duration_ms=4000,
                    )
            self.after(0, _apply)
