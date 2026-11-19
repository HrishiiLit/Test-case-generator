"""Problem Manager Screen: Manage problems within a selected contest."""
import os
import re
import shutil
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
from typing import Callable, Optional

from gui.components.dialogs import InputDialog, ConfirmDialog
from gui.components.toast import ToastNotification
from gui.components.log_panel import LogPanel
from gui.utils.runner import CommandRunner
from gui.utils.config import load_config


class ProblemManager(ctk.CTkFrame):
    """Problem list screen for a single contest."""

    def __init__(
        self,
        parent,
        contest_name: str,
        on_back: Callable[[], None],
        on_open_problem: Callable[[str, str], None],
        **kwargs,
    ):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.contest_name = contest_name
        self.on_back = on_back
        self.on_open_problem = on_open_problem
        self.contest_dir = Path(__file__).resolve().parent.parent / "contests" / contest_name
        self.contest_dir.mkdir(parents=True, exist_ok=True)
        self.runner = CommandRunner()

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Top Navigation & Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=28, pady=(20, 12))

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left")

        back_btn = ctk.CTkButton(
            left,
            text="← Contests",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=90,
            height=30,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.on_back,
        )
        back_btn.pack(side="left", padx=(0, 12))

        title_box = ctk.CTkFrame(left, fg_color="transparent")
        title_box.pack(side="left")

        self.title_lbl = ctk.CTkLabel(
            title_box,
            text=f"📁 {self.contest_name}",
            font=ctk.CTkFont(size=20, weight="bold"),
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.sub_lbl = ctk.CTkLabel(
            title_box,
            text=f"Path: {self.contest_dir}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        self.sub_lbl.pack(anchor="w")

        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.pack(side="right")

        new_btn = ctk.CTkButton(
            right,
            text="+ New Problem",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=34,
            command=self._create_problem_dialog,
        )
        new_btn.pack(side="left", padx=4)

        run_all_btn = ctk.CTkButton(
            right,
            text="▶ Run Contest",
            font=ctk.CTkFont(size=12),
            height=34,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=lambda: self._generate(None, dry_run=False),
        )
        run_all_btn.pack(side="left", padx=4)

        folder_btn = ctk.CTkButton(
            right,
            text="📂 Open Folder",
            font=ctk.CTkFont(size=12),
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_contest_folder,
        )
        folder_btn.pack(side="left", padx=4)

        refresh_btn = ctk.CTkButton(
            right,
            text="🔄",
            width=36,
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.refresh,
        )
        refresh_btn.pack(side="left", padx=(4, 0))

        # Problem List Container
        self.list_frame = ctk.CTkScrollableFrame(self, corner_radius=10)
        self.list_frame.pack(fill="both", expand=True, padx=28, pady=(0, 10))

        # Bottom Console
        self.log_panel = LogPanel(self, title=f"{self.contest_name} Output Console", height=160)
        self.log_panel.pack(fill="x", padx=28, pady=(0, 16))

    def _extract_problem_name(self, prob_dir: Path) -> str:
        """Extract problem title from spec.py if present."""
        spec_file = prob_dir / "spec.py"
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

    def refresh(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not self.contest_dir.exists():
            self.contest_dir.mkdir(parents=True, exist_ok=True)

        problems = [
            p for p in sorted(self.contest_dir.iterdir())
            if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"
        ]

        if not problems:
            empty_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True, pady=60)

            ctk.CTkLabel(
                empty_frame,
                text="📄 No Problems Yet",
                font=ctk.CTkFont(size=18, weight="bold"),
            ).pack()

            ctk.CTkLabel(
                empty_frame,
                text=f"Contest '{self.contest_name}' has no problem folders yet.",
                font=ctk.CTkFont(size=13),
                text_color="gray",
            ).pack(pady=(4, 14))

            ctk.CTkButton(
                empty_frame,
                text="+ Create Problem (e.g. Problem_1)",
                width=220,
                height=36,
                command=self._create_problem_dialog,
            ).pack()
            return

        for p in problems:
            self._render_problem_card(p)

    def _render_problem_card(self, prob_dir: Path):
        card = ctk.CTkFrame(self.list_frame, corner_radius=8, border_width=1, border_color=("gray80", "gray30"))
        card.pack(fill="x", pady=5, padx=4)

        has_sol = (prob_dir / "solution.cpp").exists()
        has_spec = (prob_dir / "spec.py").exists()
        has_checker = (prob_dir / "checker.py").exists()
        zip_path = prob_dir / f"{prob_dir.name}.zip"
        has_zip = zip_path.exists()
        problem_title = self._extract_problem_name(prob_dir)

        left = ctk.CTkFrame(card, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=16, pady=12)

        # Title row
        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(fill="x")

        p_name = ctk.CTkLabel(
            title_row,
            text=f"📄 {prob_dir.name}",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        p_name.pack(side="left")

        if problem_title:
            ctk.CTkLabel(
                title_row,
                text=f"— {problem_title}",
                font=ctk.CTkFont(size=14),
                text_color=("gray30", "gray70"),
            ).pack(side="left", padx=8)

        # Status indicators row
        status_row = ctk.CTkFrame(left, fg_color="transparent")
        status_row.pack(fill="x", pady=(6, 0))

        def _pill(label, ok, optional=False):
            if ok:
                txt, col, bg = f"✓ {label}", "#107C41", ("#D3F4D9", "#114620")
            elif optional:
                txt, col, bg = f"○ {label}", "gray", ("gray85", "gray25")
            else:
                txt, col, bg = f"✕ {label}", "#C42B1C", ("#FCD9D7", "#4D1B17")

            return ctk.CTkLabel(
                status_row,
                text=txt,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=col,
                fg_color=bg,
                corner_radius=4,
                padx=6,
                pady=2,
            )

        _pill("solution.cpp", has_sol).pack(side="left", padx=(0, 6))
        _pill("spec.py", has_spec).pack(side="left", padx=6)
        _pill("checker.py", has_checker, optional=True).pack(side="left", padx=6)

        if has_zip:
            try:
                zip_size = zip_path.stat().st_size / 1024
                zip_lbl = f"📦 {prob_dir.name}.zip ({zip_size:.1f} KB)"
            except Exception:
                zip_lbl = f"📦 {prob_dir.name}.zip"
            ctk.CTkLabel(
                status_row,
                text=zip_lbl,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color="#107C41",
                fg_color=("#D3F4D9", "#114620"),
                corner_radius=4,
                padx=6,
                pady=2,
            ).pack(side="left", padx=6)

        # Right actions
        right = ctk.CTkFrame(card, fg_color="transparent")
        right.pack(side="right", padx=16, pady=12)

        open_btn = ctk.CTkButton(
            right,
            text="Open Workspace ➔",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=130,
            height=32,
            command=lambda p=prob_dir.name: self.on_open_problem(self.contest_name, p),
        )
        open_btn.pack(side="left", padx=4)

        gen_btn = ctk.CTkButton(
            right,
            text="▶",
            width=36,
            height=32,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=lambda p=prob_dir.name: self._generate(p, dry_run=False),
        )
        gen_btn.pack(side="left", padx=4)

        folder_btn = ctk.CTkButton(
            right,
            text="📂",
            width=32,
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda p=prob_dir: self._open_in_explorer(p),
        )
        folder_btn.pack(side="left", padx=4)

        del_btn = ctk.CTkButton(
            right,
            text="🗑",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("#FCD9D7", "#4D1B17"),
            text_color="#C42B1C",
            command=lambda p=prob_dir: self._delete_problem(p),
        )
        del_btn.pack(side="left", padx=(4, 0))

    def _create_problem_dialog(self):
        # Suggest next name: e.g. Problem_1, Problem_2, ...
        existing = [
            p.name for p in self.contest_dir.iterdir()
            if p.is_dir() and not p.name.startswith(".")
        ]
        next_num = len(existing) + 1
        default_name = f"Problem_{next_num}"

        def _on_create(name: str):
            p_dir = self.contest_dir / name
            if p_dir.exists():
                ToastNotification.show(self.winfo_toplevel(), f"Problem '{name}' already exists!", "warning")
                return
            p_dir.mkdir(parents=True, exist_ok=True)
            self.refresh()
            ToastNotification.show(self.winfo_toplevel(), f"Problem '{name}' created!", "success")
            self.on_open_problem(self.contest_name, name)

        InputDialog(
            self.winfo_toplevel(),
            title="Create Problem Folder",
            prompt=f"Enter problem folder name for {self.contest_name}:",
            default_value=default_name,
            placeholder="Problem_1",
            disallow_spaces=True,
            on_submit=_on_create,
        )

    def _open_contest_folder(self):
        self._open_in_explorer(self.contest_dir)

    def _open_in_explorer(self, folder: Path):
        try:
            if sys.platform == "win32":
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                subprocess.run(["open", str(folder)])
            else:
                subprocess.run(["xdg-open", str(folder)])
        except Exception as e:
            ToastNotification.show(self.winfo_toplevel(), f"Error opening folder: {e}", "error")

    def _delete_problem(self, folder: Path):
        def _do_del():
            try:
                shutil.rmtree(folder)
                self.refresh()
                ToastNotification.show(self.winfo_toplevel(), f"Deleted problem '{folder.name}'", "info")
            except Exception as e:
                ToastNotification.show(self.winfo_toplevel(), f"Failed to delete: {e}", "error")

        ConfirmDialog(
            self.winfo_toplevel(),
            title="Delete Problem",
            message=f"Are you sure you want to delete problem '{folder.name}'?",
            confirm_text="Delete",
            is_danger=True,
            on_confirm=_do_del,
        )

    def destroy(self):
        if self.runner.is_running:
            self.runner.cancel()
        super().destroy()

    def _generate(self, problem_filter: Optional[str] = None, dry_run: bool = False):
        if self.runner.is_running:
            ToastNotification.show(self.winfo_toplevel(), "A task is already running!", "warning")
            return

        cfg = load_config()
        self.log_panel.clear()
        self.log_panel.set_status("RUNNING", "running")

        def _line(text: str):
            self.log_panel.append_line(text)

        def _done(success: bool, code: int):
            def _apply():
                if not self.winfo_exists():
                    return
                self.log_panel.set_status("SUCCESS" if success else "FAILED", "success" if success else "error")
                self.refresh()
            self.after(0, _apply)

        self.runner.run(
            contest_name=self.contest_name,
            problem_filter=problem_filter,
            seed=cfg.get("default_seed", 12345),
            timeout=cfg.get("default_timeout", 30),
            dry_run=dry_run,
            report=True,
            use_docker=cfg.get("use_docker", False),
            line_callback=_line,
            done_callback=_done,
        )
