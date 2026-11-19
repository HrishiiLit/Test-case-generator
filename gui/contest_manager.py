"""Contest Manager Screen: View, create, open, and run contests."""
import os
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
from gui.utils.config import load_config, update_config_key


class ContestManager(ctk.CTkFrame):
    """Contest management screen listing all contests in contests/ directory."""

    def __init__(
        self,
        parent,
        on_open_contest: Callable[[str], None],
        on_goto_setup: Callable[[], None],
        **kwargs,
    ):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_open_contest = on_open_contest
        self.on_goto_setup = on_goto_setup
        self.contests_dir = Path(__file__).resolve().parent.parent / "contests"
        self.contests_dir.mkdir(parents=True, exist_ok=True)
        self.runner = CommandRunner()

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Top Header Bar
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=28, pady=(20, 12))

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left")

        title = ctk.CTkLabel(
            left,
            text="🏆 Contest Manager",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        title.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            left,
            text=f"Location: {self.contests_dir}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        subtitle.pack(anchor="w")

        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.pack(side="right")

        new_btn = ctk.CTkButton(
            right,
            text="+ New Contest",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=34,
            command=self._create_contest_dialog,
        )
        new_btn.pack(side="left", padx=4)

        refresh_btn = ctk.CTkButton(
            right,
            text="🔄 Refresh",
            width=80,
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.refresh,
        )
        refresh_btn.pack(side="left", padx=4)

        setup_btn = ctk.CTkButton(
            right,
            text="⚙ Setup",
            width=70,
            height=34,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.on_goto_setup,
        )
        setup_btn.pack(side="left", padx=4)

        # Scrollable Contest Cards List
        self.list_frame = ctk.CTkScrollableFrame(self, corner_radius=10)
        self.list_frame.pack(fill="both", expand=True, padx=28, pady=(0, 10))

        # Bottom Log Console
        self.log_panel = LogPanel(self, title="Contest Run Console", height=160)
        self.log_panel.pack(fill="x", padx=28, pady=(0, 16))

    def refresh(self):
        """Scan contests/ directory and rebuild contest cards."""
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not self.contests_dir.exists():
            self.contests_dir.mkdir(parents=True, exist_ok=True)

        contests = [
            d for d in sorted(self.contests_dir.iterdir())
            if d.is_dir() and not d.name.startswith(".") and d.name != "__pycache__"
        ]

        if not contests:
            empty_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True, pady=60)

            ctk.CTkLabel(
                empty_frame,
                text="📂 No Contests Found",
                font=ctk.CTkFont(size=18, weight="bold"),
            ).pack()

            ctk.CTkLabel(
                empty_frame,
                text="Create a new contest to get started generating test cases.",
                font=ctk.CTkFont(size=13),
                text_color="gray",
            ).pack(pady=(4, 14))

            ctk.CTkButton(
                empty_frame,
                text="+ Create First Contest",
                width=180,
                height=36,
                command=self._create_contest_dialog,
            ).pack()
            return

        for contest in contests:
            self._render_contest_card(contest)

    def _render_contest_card(self, contest_path: Path):
        card = ctk.CTkFrame(self.list_frame, corner_radius=8, border_width=1, border_color=("gray80", "gray30"))
        card.pack(fill="x", pady=6, padx=4)

        # Count problems
        problems = [
            p for p in sorted(contest_path.iterdir())
            if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"
        ]
        prob_count = len(problems)

        # Count ZIPs
        zips = [p for p in problems if (p / f"{p.name}.zip").exists()]
        zip_count = len(zips)

        left = ctk.CTkFrame(card, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=16, pady=12)

        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(fill="x")

        c_name = ctk.CTkLabel(
            title_row,
            text=f"📁 {contest_path.name}",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )
        c_name.pack(side="left")

        # Status badge
        if prob_count == 0:
            badge_text = "EMPTY"
            badge_col = "gray"
            badge_fg = ("gray85", "gray25")
        elif zip_count == prob_count:
            badge_text = f"ALL READY ({zip_count}/{prob_count} ZIPS)"
            badge_col = "#107C41"
            badge_fg = ("#D3F4D9", "#114620")
        elif zip_count > 0:
            badge_text = f"PARTIAL ({zip_count}/{prob_count} ZIPS)"
            badge_col = "#D83B01"
            badge_fg = ("#FFE8D6", "#4A2410")
        else:
            badge_text = f"{prob_count} PROBLEM{'S' if prob_count > 1 else ''} (NO ZIPS)"
            badge_col = "#005FB8"
            badge_fg = ("#D0E4FF", "#133C64")

        badge = ctk.CTkLabel(
            title_row,
            text=badge_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=badge_col,
            fg_color=badge_fg,
            corner_radius=4,
            padx=8,
            pady=2,
        )
        badge.pack(side="left", padx=10)

        # Problem preview
        if problems:
            preview_names = ", ".join(p.name for p in problems[:5])
            if len(problems) > 5:
                preview_names += f" +{len(problems) - 5} more"
            sub_text = f"Problems: {preview_names}"
        else:
            sub_text = "No problems added yet. Click Open to add problems."

        sub = ctk.CTkLabel(
            left,
            text=sub_text,
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        )
        sub.pack(anchor="w", pady=(4, 0))

        # Right Action Buttons
        right = ctk.CTkFrame(card, fg_color="transparent")
        right.pack(side="right", padx=16, pady=12)

        open_btn = ctk.CTkButton(
            right,
            text="Open Contest ➔",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=120,
            height=32,
            command=lambda c=contest_path.name: self.on_open_contest(c),
        )
        open_btn.pack(side="left", padx=4)

        gen_btn = ctk.CTkButton(
            right,
            text="▶ Run All",
            font=ctk.CTkFont(size=12),
            width=85,
            height=32,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=lambda c=contest_path.name: self._generate_contest(c, dry_run=False),
        )
        gen_btn.pack(side="left", padx=4)

        dry_btn = ctk.CTkButton(
            right,
            text="👁 Dry Run",
            font=ctk.CTkFont(size=12),
            width=75,
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda c=contest_path.name: self._generate_contest(c, dry_run=True),
        )
        dry_btn.pack(side="left", padx=4)

        explorer_btn = ctk.CTkButton(
            right,
            text="📂",
            width=32,
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=lambda c=contest_path: self._open_in_explorer(c),
        )
        explorer_btn.pack(side="left", padx=4)

        del_btn = ctk.CTkButton(
            right,
            text="🗑",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=("#FCD9D7", "#4D1B17"),
            text_color="#C42B1C",
            command=lambda c=contest_path: self._delete_contest(c),
        )
        del_btn.pack(side="left", padx=(4, 0))

    def _create_contest_dialog(self):
        def _on_create(name: str):
            c_dir = self.contests_dir / name
            if c_dir.exists():
                ToastNotification.show(self.winfo_toplevel(), f"Contest '{name}' already exists!", "warning")
                return
            c_dir.mkdir(parents=True, exist_ok=True)
            self.refresh()
            ToastNotification.show(self.winfo_toplevel(), f"Contest '{name}' created!", "success")
            self.on_open_contest(name)

        InputDialog(
            self.winfo_toplevel(),
            title="Create New Contest",
            prompt="Enter contest name (e.g. CodeSprint_2025):",
            placeholder="Contest_Name",
            disallow_spaces=True,
            on_submit=_on_create,
        )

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

    def _delete_contest(self, folder: Path):
        def _do_del():
            try:
                shutil.rmtree(folder)
                self.refresh()
                ToastNotification.show(self.winfo_toplevel(), f"Deleted {folder.name}", "info")
            except Exception as e:
                ToastNotification.show(self.winfo_toplevel(), f"Failed to delete: {e}", "error")

        ConfirmDialog(
            self.winfo_toplevel(),
            title="Delete Contest",
            message=f"Are you sure you want to delete contest '{folder.name}' and all its problems?",
            confirm_text="Delete All",
            is_danger=True,
            on_confirm=_do_del,
        )

    def destroy(self):
        if self.runner.is_running:
            self.runner.cancel()
        super().destroy()

    def _generate_contest(self, contest_name: str, dry_run: bool = False):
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
            contest_name=contest_name,
            problem_filter=None,
            seed=cfg.get("default_seed", 12345),
            timeout=cfg.get("default_timeout", 30),
            dry_run=dry_run,
            report=True,
            use_docker=cfg.get("use_docker", False),
            line_callback=_line,
            done_callback=_done,
        )
