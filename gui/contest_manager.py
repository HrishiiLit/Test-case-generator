"""Contest Manager Screen: View, create, open, and run contests."""
import os
import shutil
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
from typing import Callable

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
        self._search_query = ""

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Top Header Bar
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=PAD_PAGE_X, pady=(20, 10))

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left")

        ctk.CTkLabel(
            left,
            text="Contests",
            font=font_title(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            left,
            text=str(self.contests_dir),
            font=font_mono(11),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        right = ctk.CTkFrame(hdr, fg_color="transparent")
        right.pack(side="right")

        new_btn = ctk.CTkButton(
            right,
            text="+ New Contest",
            font=font_subheading(),
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._create_contest_dialog,
        )
        new_btn.pack(side="left", padx=4)

        refresh_btn = ctk.CTkButton(
            right,
            text="↻ Refresh",
            width=88,
            height=34,
            corner_radius=RADIUS_CONTROL,
            font=font_caption(),
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.refresh,
        )
        refresh_btn.pack(side="left", padx=4)

        setup_btn = ctk.CTkButton(
            right,
            text="Setup",
            width=72,
            height=34,
            corner_radius=RADIUS_CONTROL,
            font=font_caption(),
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.on_goto_setup,
        )
        setup_btn.pack(side="left", padx=(4, 0))

        # Toolbar: Stats summary + Search filter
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
            placeholder_text="Filter contests...",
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

        # Scrollable Contest Cards List
        self.list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_surface"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.list_frame.pack(fill="both", expand=True, padx=PAD_PAGE_X, pady=(0, 12))

        # Bottom Log Console
        self.log_panel = LogPanel(
            self,
            title="Contest Run Console",
            height=165,
            on_stop=self._stop_run,
        )
        self.log_panel.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 18))

    def _on_search_changed(self, _event=None):
        self._search_query = self.search_entry.get().strip().lower()
        self.refresh()

    def refresh(self):
        """Scan contests/ directory and rebuild contest cards."""
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not self.contests_dir.exists():
            self.contests_dir.mkdir(parents=True, exist_ok=True)

        all_contests = [
            d for d in sorted(self.contests_dir.iterdir())
            if d.is_dir() and not d.name.startswith(".") and d.name != "__pycache__"
        ]
        contests = [
            c for c in all_contests
            if not self._search_query or self._search_query in c.name.lower()
        ]

        total_probs = 0
        total_zips = 0
        for c in all_contests:
            probs = [p for p in c.iterdir() if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"]
            total_probs += len(probs)
            total_zips += sum(1 for p in probs if (p / f"{p.name}.zip").exists())

        self.summary_lbl.configure(
            text=f"{len(all_contests)} contest{'s' if len(all_contests) != 1 else ''}  ·  "
                 f"{total_probs} problem{'s' if total_probs != 1 else ''}  ·  "
                 f"{total_zips} ZIP{'s' if total_zips != 1 else ''} ready"
        )

        if not contests:
            empty_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            empty_frame.pack(fill="both", expand=True, pady=56)

            if self._search_query:
                ctk.CTkLabel(
                    empty_frame,
                    text=f"No contests matching '{self._search_query}'",
                    font=font_heading(),
                    text_color=PALETTE["text_primary"],
                ).pack()
                return

            ctk.CTkLabel(
                empty_frame,
                text="No Contests Found",
                font=font_heading(),
                text_color=PALETTE["text_primary"],
            ).pack()

            ctk.CTkLabel(
                empty_frame,
                text="Create a contest folder to start organizing problems and generating testcases.",
                font=font_body(),
                text_color=PALETTE["text_secondary"],
            ).pack(pady=(4, 16))

            ctk.CTkButton(
                empty_frame,
                text="+ Create First Contest",
                width=190,
                height=36,
                corner_radius=RADIUS_CONTROL,
                fg_color=PALETTE["primary"],
                hover_color=PALETTE["primary_hover"],
                text_color=PALETTE["on_accent"],
                font=font_subheading(),
                cursor="hand2",
                command=self._create_contest_dialog,
            ).pack()
            return

        for contest in contests:
            self._render_contest_card(contest)

    def _render_contest_card(self, contest_path: Path):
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

        problems = [
            p for p in sorted(contest_path.iterdir())
            if p.is_dir() and not p.name.startswith(".") and p.name != "__pycache__"
        ]
        prob_count = len(problems)
        zip_count = sum(1 for p in problems if (p / f"{p.name}.zip").exists())

        left = ctk.CTkFrame(card, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=16, pady=13)

        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(fill="x")

        ctk.CTkLabel(
            title_row,
            text=contest_path.name,
            font=font_heading(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        ).pack(side="left")

        if prob_count == 0:
            badge_text, badge_kind = "EMPTY", "neutral"
        elif zip_count == prob_count:
            badge_text, badge_kind = f"ALL READY ({zip_count}/{prob_count} ZIPS)", "success"
        elif zip_count > 0:
            badge_text, badge_kind = f"PARTIAL ({zip_count}/{prob_count} ZIPS)", "warning"
        else:
            badge_text, badge_kind = f"{prob_count} PROBLEM{'S' if prob_count > 1 else ''}", "info"

        badge_col, badge_fg = make_badge_colors(badge_kind)
        ctk.CTkLabel(
            title_row,
            text=badge_text,
            font=font_badge(),
            text_color=badge_col,
            fg_color=badge_fg,
            corner_radius=RADIUS_BADGE,
            padx=8,
            pady=2,
        ).pack(side="left", padx=10)

        if problems:
            preview_names = " · ".join(p.name for p in problems[:5])
            if len(problems) > 5:
                preview_names += f"  +{len(problems) - 5} more"
            sub_text = preview_names
        else:
            sub_text = "No problems added yet — click Open Contest to begin."

        ctk.CTkLabel(
            left,
            text=sub_text,
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))

        # Right Action Buttons
        right = ctk.CTkFrame(card, fg_color="transparent")
        right.pack(side="right", padx=16, pady=12)

        ctk.CTkButton(
            right,
            text="Open →",
            font=font_subheading(),
            width=96,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda c=contest_path.name: self.on_open_contest(c),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="▸ Run All",
            font=font_caption(),
            width=86,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=lambda c=contest_path.name: self._generate_contest(c, dry_run=False),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right,
            text="Dry Run",
            font=font_caption(),
            width=74,
            height=32,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=lambda c=contest_path.name: self._generate_contest(c, dry_run=True),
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
            command=lambda c=contest_path: self._open_in_explorer(c),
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
            command=lambda c=contest_path: self._delete_contest(c),
        ).pack(side="left", padx=(4, 0))

        bind_double_click(card, lambda c=contest_path.name: self.on_open_contest(c))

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
