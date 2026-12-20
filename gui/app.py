"""Main application window and screen navigation controller."""
import customtkinter as ctk

from gui.utils.config import load_config, save_config, update_config_key
from gui.utils import deps
from gui.utils.prompt import DEFAULT_TESTCASE_COUNT, parse_testcase_count
from gui.setup_wizard import SetupWizard
from gui.contest_manager import ContestManager
from gui.problem_manager import ProblemManager
from gui.problem_workspace import ProblemWorkspace
from gui.components.toast import ToastNotification
from gui.theme import (
    PALETTE,
    RADIUS_BADGE,
    RADIUS_CONTROL,
    font_badge,
    font_body,
    font_caption,
    font_heading,
    font_subheading,
    make_badge_colors,
)


class TestcaseGeneratorApp(ctk.CTk):
    """Main window coordinating screens and global state."""

    def __init__(self):
        super().__init__(fg_color=PALETTE["bg_app"])

        self.config = load_config()
        self._init_theme()

        self.title("Testcase Generator — Competitive Programming Studio")
        self.geometry("1200x800")
        self.minsize(1020, 680)

        # Main container
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_topbar()

        # Crisp 1px topbar divider
        divider = ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=PALETTE["border"])
        divider.grid(row=1, column=0, sticky="ew")

        # Content frame where screens are mounted
        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.grid(row=2, column=0, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.current_screen = None
        self._init_first_screen()

    def _init_theme(self):
        mode = self.config.get("appearance_mode", "Dark")
        theme = self.config.get("color_theme", "blue")
        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme(theme)

    def _build_topbar(self):
        self.topbar = ctk.CTkFrame(
            self,
            height=52,
            corner_radius=0,
            fg_color=PALETTE["bg_topbar"],
        )
        self.topbar.grid(row=0, column=0, sticky="ew")
        self.topbar.grid_propagate(False)

        left = ctk.CTkFrame(self.topbar, fg_color="transparent")
        left.pack(side="left", padx=22, pady=8)

        # Brand Badge + Title
        mark_col, mark_bg = make_badge_colors("info")
        mark = ctk.CTkLabel(
            left,
            text="TC",
            font=font_badge(),
            text_color=mark_col,
            fg_color=mark_bg,
            corner_radius=RADIUS_BADGE,
            width=28,
            height=24,
        )
        mark.pack(side="left", padx=(0, 8))

        brand_btn = ctk.CTkButton(
            left,
            text="Testcase Generator",
            font=font_heading(),
            fg_color="transparent",
            text_color=PALETTE["text_primary"],
            hover=False,
            width=140,
            cursor="hand2",
            command=self.show_contests,
        )
        brand_btn.pack(side="left")

        sep = ctk.CTkLabel(
            left,
            text="/",
            font=font_body(),
            text_color=PALETTE["text_muted"],
        )
        sep.pack(side="left", padx=(4, 6))

        self.nav_context_lbl = ctk.CTkLabel(
            left,
            text="Contests",
            font=font_body(),
            text_color=PALETTE["text_secondary"],
        )
        self.nav_context_lbl.pack(side="left")

        # Top Bar Right Controls
        right = ctk.CTkFrame(self.topbar, fg_color="transparent")
        right.pack(side="right", padx=22, pady=8)

        # Segmented Theme Selector
        self.theme_menu = ctk.CTkSegmentedButton(
            right,
            values=["Dark", "Light", "System"],
            height=30,
            font=font_caption(),
            fg_color=PALETTE["bg_elevated"],
            selected_color=PALETTE["primary"],
            selected_hover_color=PALETTE["primary_hover"],
            unselected_color=PALETTE["bg_elevated"],
            unselected_hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            command=self._change_appearance_mode,
        )
        self.theme_menu.set(self.config.get("appearance_mode", "Dark"))
        self.theme_menu.pack(side="left", padx=(0, 10))

        # Settings button
        settings_btn = ctk.CTkButton(
            right,
            text="Settings",
            width=82,
            height=30,
            corner_radius=RADIUS_CONTROL,
            font=font_caption(),
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self._open_settings_modal,
        )
        settings_btn.pack(side="left")

    def _init_first_screen(self):
        check = deps.run_all_checks()
        if not self.config.get("setup_completed") or not check["all_valid"]:
            self.show_setup_wizard()
        else:
            self.show_contests()

    def _clear_screen(self):
        if self.current_screen and self.current_screen.winfo_exists():
            runner = getattr(self.current_screen, "runner", None)
            if runner and hasattr(runner, "cancel"):
                try:
                    runner.cancel()
                except Exception:
                    pass
            self.current_screen.destroy()
            self.current_screen = None

    def show_setup_wizard(self):
        self._clear_screen()
        self.nav_context_lbl.configure(text="Environment Setup")
        self.current_screen = SetupWizard(self.content_area, on_complete=self.show_contests)
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def show_contests(self):
        self._clear_screen()
        self.nav_context_lbl.configure(text="Contests")
        self.current_screen = ContestManager(
            self.content_area,
            on_open_contest=self.show_problems,
            on_goto_setup=self.show_setup_wizard,
        )
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def show_problems(self, contest_name: str):
        update_config_key("last_contest", contest_name)
        self._clear_screen()
        self.nav_context_lbl.configure(text=f"Contests / {contest_name}")
        self.current_screen = ProblemManager(
            self.content_area,
            contest_name=contest_name,
            on_back=self.show_contests,
            on_open_problem=self.show_workspace,
        )
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def show_workspace(self, contest_name: str, problem_name: str):
        update_config_key("last_contest", contest_name)
        update_config_key("last_problem", problem_name)
        self._clear_screen()
        self.nav_context_lbl.configure(text=f"Contests / {contest_name} / {problem_name}")
        self.current_screen = ProblemWorkspace(
            self.content_area,
            contest_name=contest_name,
            problem_name=problem_name,
            on_back=lambda: self.show_problems(contest_name),
        )
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def _change_appearance_mode(self, mode: str):
        ctk.set_appearance_mode(mode)
        update_config_key("appearance_mode", mode)

    def _open_settings_modal(self):
        SettingsModal(self, on_save=lambda: None)


class SettingsModal(ctk.CTkToplevel):
    """Application settings dialog."""

    def __init__(self, parent: TestcaseGeneratorApp, on_save=None):
        super().__init__(parent, fg_color=PALETTE["bg_surface"])
        self.parent_app = parent
        self.on_save = on_save
        self.title("Settings")
        self.geometry("490x430")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._center(parent)
        self.bind("<Escape>", lambda e: self.destroy())

    def destroy(self):
        try:
            self.grab_release()
        except Exception:
            pass
        super().destroy()

    def _center(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{max(0, px + (pw - w) // 2)}+{max(0, py + (ph - h) // 2)}")

    def _build_ui(self):
        cfg = load_config()

        ctk.CTkLabel(
            self,
            text="Application Preferences",
            font=font_heading(),
            text_color=PALETTE["text_primary"],
        ).pack(anchor="w", padx=24, pady=(22, 16))

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24)

        def _row(label_text: str, default_val: str):
            row = ctk.CTkFrame(container, fg_color="transparent")
            row.pack(fill="x", pady=7)
            ctk.CTkLabel(
                row,
                text=label_text,
                width=200,
                anchor="w",
                font=font_body(),
                text_color=PALETTE["text_primary"],
            ).pack(side="left")
            entry = ctk.CTkEntry(
                row,
                width=140,
                height=34,
                corner_radius=RADIUS_CONTROL,
                fg_color=PALETTE["bg_elevated"],
                border_color=PALETTE["border"],
                text_color=PALETTE["text_primary"],
            )
            entry.insert(0, default_val)
            entry.pack(side="right")
            return entry

        self.seed_entry = _row("Default Random Seed", str(cfg.get("default_seed", 12345)))
        self.timeout_entry = _row("Default Timeout (seconds)", str(cfg.get("default_timeout", 30)))
        self.testcases_entry = _row("Default Testcases Count", str(cfg.get("default_testcases", DEFAULT_TESTCASE_COUNT)))

        # Docker Mode
        row3 = ctk.CTkFrame(container, fg_color="transparent")
        row3.pack(fill="x", pady=(14, 8))
        self.docker_var = ctk.BooleanVar(value=cfg.get("use_docker", False))
        self.docker_cb = ctk.CTkCheckBox(
            row3,
            text="Run via Docker container (testcase-generator image)",
            variable=self.docker_var,
            font=font_body(),
            text_color=PALETTE["text_primary"],
            checkbox_width=18,
            checkbox_height=18,
            border_width=2,
        )
        self.docker_cb.pack(anchor="w")

        # Diagnostics button
        row4 = ctk.CTkFrame(container, fg_color="transparent")
        row4.pack(fill="x", pady=14)
        diag_btn = ctk.CTkButton(
            row4,
            text="Open Environment Diagnostics & Setup",
            height=36,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            font=font_body(),
            cursor="hand2",
            command=self._open_setup_from_settings,
        )
        diag_btn.pack(fill="x")

        # Footer Buttons
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=24, pady=(0, 18))

        cancel_btn = ctk.CTkButton(
            footer,
            text="Cancel",
            width=88,
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        save_btn = ctk.CTkButton(
            footer,
            text="Save Settings",
            width=112,
            height=34,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            text_color=PALETTE["on_accent"],
            font=font_subheading(),
            cursor="hand2",
            command=self._save,
        )
        save_btn.pack(side="right")

    def _open_setup_from_settings(self):
        self.destroy()
        self.parent_app.show_setup_wizard()

    def _save(self):
        cfg = load_config()
        try:
            cfg["default_seed"] = int(self.seed_entry.get().strip())
        except ValueError:
            pass

        try:
            cfg["default_timeout"] = int(self.timeout_entry.get().strip())
        except ValueError:
            pass

        try:
            cfg["default_testcases"] = parse_testcase_count(self.testcases_entry.get())
        except ValueError:
            pass

        cfg["use_docker"] = self.docker_var.get()
        save_config(cfg)
        ToastNotification.show(self.parent_app, "Settings saved!", "success")
        if self.on_save:
            self.on_save()
        self.destroy()
