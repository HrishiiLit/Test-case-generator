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
from gui.theme import (
    PALETTE,
    PAD_PAGE_X,
    RADIUS_BADGE,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_badge,
    font_body,
    font_caption,
    font_heading,
    font_mono,
    font_subheading,
    font_title,
    make_badge_colors,
    bind_double_click,
)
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
        self._search_query = ""

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Top Navigation & Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=PAD_PAGE_X, pady=(20, 10))

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left")

        back_btn = ctk.CTkButton(
            left,
            text="← Contests",
            font=font_caption(),
            width=90,
            height=32,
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

        title_box = ctk.CTkFrame(left, fg_color="transparent")
        title_box.pack(side="left")

        self.title_lbl = ctk.CTkLabel(
            title_box,
            text=self.contest_name,
            font=font_title(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        )
        self.title_lbl.pack(anchor="w")

        self.sub_lbl = ctk.CTkLabel(
            title_box,
            text=str(self.contest_dir),
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        )
        self.sub_lbl.pack(anchor="w")

        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.pack(side="right")

        ctk.CTkButton(
            right,
            text="+ New Problem",
            font=font_subheading(),
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._create_problem_dialog,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="▸ Run Contest",
            font=font_caption(),
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda: self._generate(None, dry_run=False),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="Folder",
            font=font_caption(),
            width=70,
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._open_contest_folder,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="↻",
            width=36,
            height=34,
            corner_radius=RADIUS_CONTROL,
            font=font_body(),
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.refresh,
        ).pack(side="left", padx=(4, 0))

        # Toolbar: Problem stats + search filter
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 10))

        self.summary_lbl = ctk.CTkLabel(
            toolbar,
            text="",
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        )
        self.summary_lbl.pack(side="left")

        self.search_entry = ctk.CTkEntry(
            toolbar,
            placeholder_text="Filter problems...",
            width=220,
            height=30,
            corner_radius=RADIUS_CONTROL,
            font=font_caption(),
            fg_color=PALETTE["bg_card"],
            border_color=PALETTE["border"],
            text_color=PALETTE["text_primary"],
        )
        self.search_entry.pack(side="right")
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        # Problem List Container
        self.list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_surface"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.list_frame.pack(fill="both", expand=True, padx=PAD_PAGE_X, pady=(0, 12))

        # Bottom Console
        self.log_panel = LogPanel(
            self,
            title=f"{self.contest_name} Output Console",
            height=165,
            on_stop=self._stop_run,
        )
        self.log_panel.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 18))

    def _on_search_changed(self, _event=None):
        self._search_query = self.search_entry.get().strip().lower()
        self.refresh()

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

        all_problems = [
            p for p in sorted(self.contest_dir.iterdir())
            if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"
        ]
        ready_zips = sum(1 for p in all_problems if (p / f"{p.name}.zip").exists())
        self.summary_lbl.configure(
            text=f"{len(all_problems)} problem{'s' if len(all_problems) != 1 else ''}  ·  "
                 f"{ready_zips}/{len(all_problems)} ZIPs generated"
        )

        problems = [
            p for p in all_problems
            if not self._search_query
            or self._search_query in p.name.lower()
            or self._search_query in self._extract_problem_name(p).lower()
        ]

        if not problems:
            empty_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True, pady=56)

            if self._search_query:
                ctk.CTkLabel(
                    empty_frame,
                    text=f"No problems matching '{self._search_query}'",
                    font=font_heading(),
                    text_color=PALETTE["text_primary"],
                ).pack()
                return

            ctk.CTkLabel(
                empty_frame,
                text="No Problems Yet",
                font=font_heading(),
                text_color=PALETTE["text_primary"],
            ).pack()

            ctk.CTkLabel(
                empty_frame,
                text=f"Contest '{self.contest_name}' has no problem folders yet.",
                font=font_body(),
                text_color=PALETTE["text_secondary"],
            ).pack(pady=(4, 16))

            ctk.CTkButton(
                empty_frame,
                text="+ Create First Problem",
                width=200,
                height=36,
                corner_radius=RADIUS_CONTROL,
                fg_color=PALETTE["primary"],
                hover_color=PALETTE["primary_hover"],
                text_color=PALETTE["on_accent"],
                font=font_subheading(),
                cursor="hand2",
                command=self._create_problem_dialog,
            ).pack()
            return

        for p in problems:
            self._render_problem_card(p)

    def _render_problem_card(self, prob_dir: Path):
        card = ctk.CTkFrame(
            self.list_frame,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        card.pack(fill="x", pady=5, padx=6)
        card.bind("<Enter>", lambda _e, w=card: w.configure(border_color=PALETTE["border_hover"]))
        card.bind("<Leave>", lambda _e, w=card: w.configure(border_color=PALETTE["border"]))

        has_sol = (prob_dir / "solution.cpp").exists()
        has_spec = (prob_dir / "spec.py").exists()
        has_checker = (prob_dir / "checker.py").exists()
        zip_path = prob_dir / f"{prob_dir.name}.zip"
        has_zip = zip_path.exists()
        problem_title = self._extract_problem_name(prob_dir)

        left = ctk.CTkFrame(card, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=16, pady=13)

        # Title row
        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(fill="x")

        ctk.CTkLabel(
            title_row,
            text=prob_dir.name,
            font=font_heading(),
            text_color=PALETTE["text_primary"],
        ).pack(side="left")

        if problem_title:
            ctk.CTkLabel(
                title_row,
                text=f"·  {problem_title}",
                font=font_body(),
                text_color=PALETTE["text_secondary"],
            ).pack(side="left", padx=8)

        # Status indicators row
        status_row = ctk.CTkFrame(left, fg_color="transparent")
        status_row.pack(fill="x", pady=(7, 0))

        def _pill(label, ok, optional=False):
            if ok:
                txt, kind = f"✓ {label}", "success"
            elif optional:
                txt, kind = f"○ {label}", "neutral"
            else:
                txt, kind = f"✕ {label}", "danger"
            col, bg = make_badge_colors(kind)
            return ctk.CTkLabel(
                status_row,
                text=txt,
                font=font_badge(),
                text_color=col,
                fg_color=bg,
                corner_radius=RADIUS_BADGE,
                padx=7,
                pady=2,
            )

        _pill("solution.cpp", has_sol).pack(side="left", padx=(0, 6))
        _pill("spec.py", has_spec).pack(side="left", padx=4)
        _pill("checker.py", has_checker, optional=True).pack(side="left", padx=4)

        if has_zip:
            try:
                zip_size = zip_path.stat().st_size / 1024
                zip_lbl = f"ZIP {zip_size:.1f} KB"
            except Exception:
                zip_lbl = "ZIP Ready"
            col, bg = make_badge_colors("info")
            ctk.CTkLabel(
                status_row,
                text=zip_lbl,
                font=font_badge(),
                text_color=col,
                fg_color=bg,
                corner_radius=RADIUS_BADGE,
                padx=7,
                pady=2,
            ).pack(side="left", padx=6)

        # Right actions
        right = ctk.CTkFrame(card, fg_color="transparent")
        right.pack(side="right", padx=16, pady=12)

        ctk.CTkButton(
            right,
            text="Workspace →",
            font=font_subheading(),
            width=118,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda p=prob_dir.name: self.on_open_problem(self.contest_name, p),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="▸",
            font=font_subheading(),
            width=36,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda p=prob_dir.name: self._generate(p, dry_run=False),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="Folder",
            font=font_caption(),
            width=62,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=lambda p=prob_dir: self._open_in_explorer(p),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="✕",
            font=font_body(),
            width=32,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            hover_color=PALETTE["danger_soft"],
            text_color=PALETTE["danger_text"],
            cursor="hand2",
            command=lambda p=prob_dir: self._delete_problem(p),
        ).pack(side="left", padx=(4, 0))

        bind_double_click(
            card,
            lambda p=prob_dir.name: self.on_open_problem(self.contest_name, p),
        )

    def _create_problem_dialog(self):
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

    def _stop_run(self):
        if self.runner.is_running:
            self.runner.cancel()
            self.log_panel.append_line("\n[CANCELLATION REQUESTED BY USER]\n")
            ToastNotification.show(self.winfo_toplevel(), "Cancelling execution...", "warning")
        else:
            self.log_panel.set_status("IDLE", "neutral")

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
