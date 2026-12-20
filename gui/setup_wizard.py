"""Setup Wizard and Dependency Checker/Installer."""
import threading
import customtkinter as ctk
from typing import Callable

from gui.utils import deps
from gui.utils.config import update_config_key
from gui.theme import (
    PALETTE,
    PAD_PAGE_X,
    RADIUS_BADGE,
    RADIUS_CARD,
    RADIUS_CONTROL,
    font_badge,
    font_body,
    font_caption,
    font_mono,
    font_subheading,
    font_title,
    make_badge_colors,
)


class SetupWizard(ctk.CTkFrame):
    """Setup wizard screen that checks and automates installing dependencies."""

    def __init__(self, parent, on_complete: Callable[[], None], **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.on_complete = on_complete
        self.check_results = None
        self._is_installing = False

        self._build_ui()
        self.run_checks()

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=PAD_PAGE_X, pady=(24, 14))

        ctk.CTkLabel(
            hdr,
            text="Environment & Dependency Setup",
            font=font_title(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            hdr,
            text="Verify required tools before generating testcases: Python 3.10+, g++ (C++17), and core libraries.",
            font=font_body(),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))

        # Checklist container
        self.cards_frame = ctk.CTkScrollableFrame(
            self,
            height=270,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_surface"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.cards_frame.pack(fill="both", expand=True, padx=PAD_PAGE_X, pady=(0, 12))

        # Log Output Box (for installation progress)
        self.log_frame = ctk.CTkFrame(
            self,
            corner_radius=RADIUS_CARD,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.log_frame.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 14))

        ctk.CTkLabel(
            self.log_frame,
            text="Installation & Diagnostic Log",
            font=font_subheading(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        ).pack(anchor="w", padx=14, pady=(10, 4))

        self.log_box = ctk.CTkTextbox(
            self.log_frame,
            height=105,
            wrap="none",
            font=font_mono(11),
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["bg_terminal"],
            text_color=PALETTE["text_primary"],
            border_width=1,
            border_color=PALETTE["border_subtle"],
            state="disabled",
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Footer Actions
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=PAD_PAGE_X, pady=(0, 20))

        self.recheck_btn = ctk.CTkButton(
            footer,
            text="↻ Re-Check",
            width=112,
            height=36,
            corner_radius=RADIUS_CONTROL,
            font=font_body(),
            fg_color="transparent",
            border_width=1,
            border_color=PALETTE["border"],
            hover_color=PALETTE["btn_ghost_hover"],
            text_color=PALETTE["text_primary"],
            cursor="hand2",
            command=self.run_checks,
        )
        self.recheck_btn.pack(side="left")

        self.install_all_btn = ctk.CTkButton(
            footer,
            text="Install Missing",
            width=140,
            height=36,
            corner_radius=RADIUS_CONTROL,
            font=font_subheading(),
            fg_color=PALETTE["warning"],
            hover_color=PALETTE["warning_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._install_missing,
        )
        self.install_all_btn.pack(side="left", padx=10)

        self.continue_btn = ctk.CTkButton(
            footer,
            text="Continue to Contests →",
            font=font_subheading(),
            width=190,
            height=36,
            corner_radius=RADIUS_CONTROL,
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            text_color=PALETTE["on_accent"],
            cursor="hand2",
            command=self._finish_setup,
        )
        self.continue_btn.pack(side="right")

    def log(self, text: str):
        """Append log text from any thread."""
        def _app():
            if not self.winfo_exists() or not self.log_box.winfo_exists():
                return
            self.log_box.configure(state="normal")
            self.log_box.insert("end", text)
            self.log_box.configure(state="disabled")
            self.log_box.see("end")

        try:
            self.after(0, _app)
        except Exception:
            pass

    def run_checks(self):
        """Run all dependency checks and render checklist."""
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        loading_lbl = ctk.CTkLabel(
            self.cards_frame,
            text="Scanning system environment...",
            font=font_body(),
            text_color=PALETTE["text_secondary"],
        )
        loading_lbl.pack(pady=32)
        self.update_idletasks()

        self.check_results = deps.run_all_checks()
        loading_lbl.destroy()

        has_missing = False
        for item in self.check_results["items"]:
            self._render_item_row(item)
            if not item["valid"] and item.get("name") != "Docker (Optional)":
                has_missing = True

        if has_missing:
            self.install_all_btn.pack(side="left", padx=10)
            self.continue_btn.configure(
                text="Skip & Continue →",
                fg_color=PALETTE["bg_elevated"],
                hover_color=PALETTE["btn_ghost_hover"],
                text_color=PALETTE["text_primary"],
                border_width=1,
                border_color=PALETTE["border"],
            )
        else:
            self.install_all_btn.pack_forget()
            self.continue_btn.configure(
                text="Continue to Contests →",
                fg_color=PALETTE["success"],
                hover_color=PALETTE["success_hover"],
                text_color=PALETTE["on_accent"],
                border_width=0,
            )

        self.log("Dependency scan completed.\n")

    def _render_item_row(self, item: dict):
        row = ctk.CTkFrame(
            self.cards_frame,
            fg_color=PALETTE["bg_card"],
            border_width=1,
            border_color=PALETTE["border_subtle"],
            corner_radius=RADIUS_CONTROL,
        )
        row.pack(fill="x", pady=4, padx=6)

        is_optional = item.get("name") == "Docker (Optional)"
        if item["valid"]:
            icon, badge_kind, status_text = "✓", "success", "READY"
        elif is_optional:
            icon, badge_kind, status_text = "○", "neutral", "OPTIONAL"
        else:
            icon, badge_kind, status_text = "✕", "danger", "MISSING"

        col, bg = make_badge_colors(badge_kind)

        ctk.CTkLabel(
            row,
            text=icon,
            font=font_subheading(),
            text_color=col,
            width=30,
        ).pack(side="left", padx=(12, 4), pady=10)

        details = ctk.CTkFrame(row, fg_color="transparent")
        details.pack(side="left", fill="x", expand=True, padx=4, pady=8)

        ctk.CTkLabel(
            details,
            text=item["name"],
            font=font_subheading(),
            text_color=PALETTE["text_primary"],
            anchor="w",
        ).pack(anchor="w")

        info_text = item.get("detail") or item.get("version") or ""
        ctk.CTkLabel(
            details,
            text=info_text,
            font=font_caption(),
            text_color=PALETTE["text_secondary"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            row,
            text=status_text,
            font=font_badge(),
            text_color=col,
            fg_color=bg,
            corner_radius=RADIUS_BADGE,
            padx=8,
            pady=3,
        ).pack(side="right", padx=(8, 14))

    def _install_missing(self):
        if self._is_installing:
            return

        def _worker():
            self._is_installing = True
            self.after(0, lambda: self.install_all_btn.configure(state="disabled"))
            self.log("Starting automated installation of missing requirements...\n")

            missing_pip = []
            for pkg in ["customtkinter", "pyperclip", "pygments"]:
                if not deps.check_pip_package(pkg)["valid"]:
                    missing_pip.append(pkg)

            if missing_pip:
                self.log(f"Installing Python packages: {', '.join(missing_pip)}...\n")
                deps.install_pip_packages(missing_pip, log_callback=self.log)

            if not deps.check_gpp()["valid"]:
                self.log("Attempting to install g++ via winget...\n")
                deps.install_gpp_windows(log_callback=self.log)

            self.log("Installation process finished. Refreshing checks...\n")
            self._is_installing = False
            self.after(0, lambda: self.install_all_btn.configure(state="normal"))
            self.after(500, self.run_checks)

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_setup(self):
        update_config_key("setup_completed", True)
        self.on_complete()
