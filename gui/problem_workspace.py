"""Problem Workspace Screen: The core workflow hub for a single problem."""
import os
import re
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
import pyperclip
from typing import Callable

from gui.components.file_card import FileCard
from gui.components.log_panel import LogPanel
from gui.components.toast import ToastNotification
from gui.components.code_viewer import CodeViewerDialog
from gui.components.dialogs import CopyPromptDialog
from gui.theme import (
    PALETTE,
    PAD_PAGE_X,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_body,
    font_caption,
    font_heading,
    font_mono,
    font_subheading,
    font_title,
)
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

    def _extract_spec_title(self) -> str:
        spec_file = self.problem_dir / "spec.py"
        if not spec_file.exists():
            return ""
        try:
            content = spec_file.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r'Problem\s*\(\s*name\s*=\s*["\']([^"\']+)["\']', content)
            if m:
                return m.group(1).strip()
        except Exception:
            pass
        return ""

    def _build_ui(self):
        # 1. Top Bar: Back button, Title/Breadcrumb & Prominent Action Buttons
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=PAD_PAGE_X, pady=(18, 10))

        left_nav = ctk.CTkFrame(top_bar, fg_color="transparent")
        left_nav.pack(side="left")

        back_btn = ctk.CTkButton(
            left_nav,
            text=f"← {self.contest_name}",
            font=font_caption(),
            width=108,
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.on_back,
        )
        back_btn.pack(side="left", padx=(0, 14))

        title_box = ctk.CTkFrame(left_nav, fg_color="transparent")
        title_box.pack(side="left")

        self.title_lbl = ctk.CTkLabel(
            title_box,
            text=self.problem_name,
            font=font_title(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.breadcrumb_lbl = ctk.CTkLabel(
            title_box,
            text=f"contests / {self.contest_name} / {self.problem_name}",
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        )
        self.breadcrumb_lbl.pack(anchor="w")

        # Right-side actions: PROMPT.md Copy + Folder + ZIP Reveal
        right_actions = ctk.CTkFrame(top_bar, fg_color="transparent")
        right_actions.pack(side="right")

        self.copy_prompt_btn = ctk.CTkButton(
            right_actions,
            text="Copy PROMPT.md",
            font=font_subheading(),
            height=36,
            width=142,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._copy_prompt_md,
        )
        self.copy_prompt_btn.pack(side="left", padx=4)

        ctk.CTkButton(
            right_actions,
            text="Problem Folder",
            font=font_caption(),
            height=36,
            width=112,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._open_problem_folder,
        ).pack(side="left", padx=4)

        self.open_zip_btn = ctk.CTkButton(
            right_actions,
            text="No ZIP",
            font=font_caption(),
            height=36,
            width=120,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_secondary"],
            cursor="hand2",
            command=self._reveal_zip,
        )
        self.open_zip_btn.pack(side="left", padx=(4, 0))

        # 2. Main Scrollable Container for Files & Execution Controls
        self.content_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_surface"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.content_frame.pack(fill="both", expand=True, padx=PAD_PAGE_X, pady=(0, 12))

        # Section header + compact workflow steps
        section_hdr = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        section_hdr.pack(fill="x", padx=8, pady=(8, 8))

        ctk.CTkLabel(
            section_hdr,
            text="Problem Source Files",
            font=font_heading(),
            text_color=PALETTE["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            section_hdr,
            text="1. Copy PROMPT.md   →   2. Paste files below   →   3. Generate Testcases",
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
        ).pack(side="right")

        # 3 File Cards Grid
        cards_container = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        cards_container.pack(fill="x", padx=4, pady=(0, 10))
        cards_container.grid_columnconfigure((0, 1, 2), weight=1, uniform="card")

        self.card_solution = FileCard(
            cards_container,
            filename="solution.cpp",
            problem_dir=self.problem_dir,
            is_required=True,
            description="Oracle C++17 solution used to compute and verify expected outputs.",
            on_file_changed=self._on_files_updated,
        )
        self.card_solution.grid(row=0, column=0, padx=6, pady=4, sticky="nsew")

        self.card_spec = FileCard(
            cards_container,
            filename="spec.py",
            problem_dir=self.problem_dir,
            is_required=True,
            description="Testcase generator specification, constraints, and strategies.",
            on_file_changed=self._on_files_updated,
        )
        self.card_spec.grid(row=0, column=1, padx=6, pady=4, sticky="nsew")

        self.card_checker = FileCard(
            cards_container,
            filename="checker.py",
            problem_dir=self.problem_dir,
            is_required=False,
            description="Optional HackerRank custom judge for partial scoring or floats.",
            on_file_changed=self._on_files_updated,
        )
        self.card_checker.grid(row=0, column=2, padx=6, pady=4, sticky="nsew")

        # 3. Elevated Execution Toolbar Section
        exec_box = ctk.CTkFrame(
            self.content_frame,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        exec_box.pack(fill="x", padx=10, pady=(6, 10))

        exec_top = ctk.CTkFrame(exec_box, fg_color="transparent")
        exec_top.pack(fill="x", padx=16, pady=12)

        # Primary Generation Buttons
        self.gen_btn = ctk.CTkButton(
            exec_top,
            text="▸ Generate Testcases",
            font=font_subheading(),
            height=38,
            width=182,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda: self._start_run(dry_run=False),
        )
        self.gen_btn.pack(side="left", padx=(0, 8))

        self.dry_btn = ctk.CTkButton(
            exec_top,
            text="Dry Run",
            font=font_body(),
            height=38,
            width=96,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=lambda: self._start_run(dry_run=True),
        )
        self.dry_btn.pack(side="left", padx=4)

        self.stop_btn = ctk.CTkButton(
            exec_top,
            text="■ Stop",
            font=font_subheading(),
            height=38,
            width=84,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["danger"],
            hover_color=PALETTE["danger_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._stop_run,
        )
        # Packed only while running

        self.report_btn = ctk.CTkButton(
            exec_top,
            text="View Report",
            font=font_body(),
            height=38,
            width=106,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._view_report,
        )
        self.report_btn.pack(side="left", padx=6)

        # Run Options on right
        opts_frame = ctk.CTkFrame(exec_top, fg_color="transparent")
        opts_frame.pack(side="right")

        cfg = load_config()

        ctk.CTkLabel(
            opts_frame,
            text="Seed",
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
        ).pack(side="left", padx=(6, 4))
        self.seed_entry = ctk.CTkEntry(
            opts_frame,
            width=72,
            height=30,
            corner_radius=RADIUS_CONTROL,
            font=font_mono(11),
            fg_color=PALETTE["bg_elevated"],
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
        )
        self.seed_entry.insert(0, str(cfg.get("default_seed", 12345)))
        self.seed_entry.pack(side="left", padx=(0, 10))

        ctk.CTkLabel(
            opts_frame,
            text="Timeout (s)",
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
        ).pack(side="left", padx=(4, 4))
        self.timeout_entry = ctk.CTkEntry(
            opts_frame,
            width=54,
            height=30,
            corner_radius=RADIUS_CONTROL,
            font=font_mono(11),
            fg_color=PALETTE["bg_elevated"],
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
        )
        self.timeout_entry.insert(0, str(cfg.get("default_timeout", 30)))
        self.timeout_entry.pack(side="left", padx=(0, 12))

        self.no_solve_var = ctk.BooleanVar(value=False)
        self.no_solve_cb = ctk.CTkCheckBox(
            opts_frame,
            text="No-solve (inputs only)",
            variable=self.no_solve_var,
            font=font_caption(),
            text_color=PALETTE["text_primary"],
            checkbox_width=16,
            checkbox_height=16,
            border_width=2,
        )
        self.no_solve_cb.pack(side="left")

        # 4. Real-time Output Log Console
        self.log_panel = LogPanel(
            self,
            title=f"Run Output — {self.problem_name}",
            height=190,
            on_stop=self._stop_run,
        )
        self.log_panel.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 18))

    def refresh_all(self):
        """Refresh file cards, problem header title, and ZIP/report status."""
        self.card_solution.refresh()
        self.card_spec.refresh()
        self.card_checker.refresh()

        spec_title = self._extract_spec_title()
        display_title = f"{self.problem_name}  ·  {spec_title}" if spec_title else self.problem_name
        self.title_lbl.configure(text=display_title)

        zip_file = self.problem_dir / f"{self.problem_name}.zip"
        if zip_file.exists():
            size_kb = zip_file.stat().st_size / 1024
            self.open_zip_btn.configure(
                text=f"Open ZIP ({size_kb:.1f} KB)",
                state="normal",
                fg_color=PALETTE["success_soft"],
                border_color=PALETTE["success_border"],
                text_color=PALETTE["success_text"],
            )
        else:
            self.open_zip_btn.configure(
                text="No ZIP Yet",
                state="disabled",
                fg_color="transparent",
                border_color=PALETTE["border"],
                text_color=PALETTE["text_muted"],
            )

        report_file = self.problem_dir / "report.txt"
        self.report_btn.configure(state="normal" if report_file.exists() else "disabled")

    def _on_files_updated(self):
        self.refresh_all()

    def _copy_prompt_md(self):
        """Prompt user for testcase count & targets, update prompt text, and copy to clipboard."""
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
            ToastNotification.show(self.winfo_toplevel(), "No report.txt found. Run generation first.", "info")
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
        else:
            self.stop_btn.pack_forget()
            self.gen_btn.configure(state="normal")
            self.dry_btn.configure(state="normal")
            self.log_panel.set_status("IDLE", "neutral")

    def destroy(self):
        if self.runner.is_running:
            self.runner.cancel()
        super().destroy()

    def _start_run(self, dry_run: bool = False):
        if self.runner.is_running:
            ToastNotification.show(self.winfo_toplevel(), "A task is already running!", "warning")
            return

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
        self.stop_btn.pack(side="left", padx=(0, 8), after=self.dry_btn)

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

        self.runner.run(
            contest_name=self.contest_name,
            problem_filter=self.problem_name,
            seed=seed,
            timeout=timeout,
            dry_run=dry_run,
            no_solve=self.no_solve_var.get(),
            report=True,
            use_docker=cfg.get("use_docker", False),
            line_callback=_line,
            done_callback=_done,
        )
