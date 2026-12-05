"""Main application window and screen navigation controller."""
import os
import sys
from pathlib import Path
import customtkinter as ctk

from gui.utils.config import load_config, save_config, update_config_key
from gui.utils import deps
from gui.utils.prompt import DEFAULT_TESTCASE_COUNT, parse_testcase_count
from gui.setup_wizard import SetupWizard
from gui.contest_manager import ContestManager
from gui.problem_manager import ProblemManager
from gui.problem_workspace import ProblemWorkspace
from gui.components.toast import ToastNotification


class TestcaseGeneratorApp(ctk.CTk):
    """Main window coordinating screens and global state."""

    def __init__(self):
        super().__init__()

        self.config = load_config()
        self._init_theme()

        self.title("Testcase Generator — Competitive Programming GUI")
        self.geometry("1150x760")
        self.minsize(980, 650)

        # Main container
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_topbar()

        # Content frame where screens are mounted
        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.grid(row=1, column=0, sticky="nsew")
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
        self.topbar = ctk.CTkFrame(self, height=48, corner_radius=0, fg_color=("gray90", "gray14"))
        self.topbar.grid(row=0, column=0, sticky="ew")

        left = ctk.CTkFrame(self.topbar, fg_color="transparent")
        left.pack(side="left", padx=16, pady=6)

        # App branding
        brand_btn = ctk.CTkButton(
            left,
            text="⚡ Testcase Generator",
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="transparent",
            text_color=("gray10", "gray95"),
            hover=False,
            command=self.show_contests,
        )
        brand_btn.pack(side="left")

        # Top Bar Right Controls
        right = ctk.CTkFrame(self.topbar, fg_color="transparent")
        right.pack(side="right", padx=16, pady=6)

        # Theme selector
        self.theme_menu = ctk.CTkOptionMenu(
            right,
            values=["Dark", "Light", "System"],
            width=85,
            height=28,
            font=ctk.CTkFont(size=11),
            command=self._change_appearance_mode,
        )
        self.theme_menu.set(self.config.get("appearance_mode", "Dark"))
        self.theme_menu.pack(side="left", padx=6)

        # Settings button
        settings_btn = ctk.CTkButton(
            right,
            text="⚙ Settings",
            width=85,
            height=28,
            font=ctk.CTkFont(size=11),
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_settings_modal,
        )
        settings_btn.pack(side="left", padx=4)

    def _init_first_screen(self):
        # If setup is not completed or core deps are missing, start on Setup Wizard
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
        self.current_screen = SetupWizard(self.content_area, on_complete=self.show_contests)
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def show_contests(self):
        self._clear_screen()
        self.current_screen = ContestManager(
            self.content_area,
            on_open_contest=self.show_problems,
            on_goto_setup=self.show_setup_wizard,
        )
        self.current_screen.grid(row=0, column=0, sticky="nsew")

    def show_problems(self, contest_name: str):
        update_config_key("last_contest", contest_name)
        self._clear_screen()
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
        super().__init__(parent)
        self.parent_app = parent
        self.on_save = on_save
        self.title("Settings")
        self.geometry("480x420")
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
            text="⚙ Application Preferences",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=24, pady=(20, 14))

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24)

        # Default Seed
        row1 = ctk.CTkFrame(container, fg_color="transparent")
        row1.pack(fill="x", pady=6)
        ctk.CTkLabel(row1, text="Default Random Seed:", width=180, anchor="w").pack(side="left")
        self.seed_entry = ctk.CTkEntry(row1, width=120)
        self.seed_entry.insert(0, str(cfg.get("default_seed", 12345)))
        self.seed_entry.pack(side="left")

        # Default Timeout
        row2 = ctk.CTkFrame(container, fg_color="transparent")
        row2.pack(fill="x", pady=6)
        ctk.CTkLabel(row2, text="Default Timeout (seconds):", width=180, anchor="w").pack(side="left")
        self.timeout_entry = ctk.CTkEntry(row2, width=120)
        self.timeout_entry.insert(0, str(cfg.get("default_timeout", 30)))
        self.timeout_entry.pack(side="left")

        # Default Testcases Count
        row_tc = ctk.CTkFrame(container, fg_color="transparent")
        row_tc.pack(fill="x", pady=6)
        ctk.CTkLabel(row_tc, text="Default Testcases Count:", width=180, anchor="w").pack(side="left")
        self.testcases_entry = ctk.CTkEntry(row_tc, width=120)
        self.testcases_entry.insert(0, str(cfg.get("default_testcases", DEFAULT_TESTCASE_COUNT)))
        self.testcases_entry.pack(side="left")

        # Docker Mode
        row3 = ctk.CTkFrame(container, fg_color="transparent")
        row3.pack(fill="x", pady=8)
        self.docker_var = ctk.BooleanVar(value=cfg.get("use_docker", False))
        self.docker_cb = ctk.CTkCheckBox(
            row3,
            text="Run via Docker container (testcase-generator image)",
            variable=self.docker_var,
        )
        self.docker_cb.pack(anchor="w")

        # Diagnostics button
        row4 = ctk.CTkFrame(container, fg_color="transparent")
        row4.pack(fill="x", pady=12)
        diag_btn = ctk.CTkButton(
            row4,
            text="🛠 Open Environment Diagnostics / Setup",
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self._open_setup_from_settings,
        )
        diag_btn.pack(fill="x")

        # Footer Buttons
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=24, pady=(0, 16))

        cancel_btn = ctk.CTkButton(
            footer,
            text="Cancel",
            width=80,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        save_btn = ctk.CTkButton(
            footer,
            text="Save Settings",
            width=100,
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
