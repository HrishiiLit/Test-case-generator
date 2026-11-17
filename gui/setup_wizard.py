"""Setup Wizard and Dependency Checker/Installer."""
import threading
import customtkinter as ctk
from typing import Callable, Optional

from gui.utils import deps
from gui.utils.config import update_config_key
from gui.components.toast import ToastNotification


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
        hdr.pack(fill="x", padx=30, pady=(24, 16))

        title = ctk.CTkLabel(
            hdr,
            text="🛠 Environment & Dependency Setup",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        title.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            hdr,
            text="Verify required tools: Python 3.10+, g++ (C++17), and core libraries.",
            font=ctk.CTkFont(size=13),
            text_color="gray",
            anchor="w",
        )
        subtitle.pack(anchor="w", pady=(2, 0))

        # Checklist container
        self.cards_frame = ctk.CTkScrollableFrame(self, height=270, corner_radius=10)
        self.cards_frame.pack(fill="both", expand=True, padx=30, pady=8)

        # Log Output Box (for installation progress)
        self.log_frame = ctk.CTkFrame(self, corner_radius=8)
        self.log_frame.pack(fill="x", padx=30, pady=(4, 12))

        log_hdr = ctk.CTkLabel(
            self.log_frame,
            text="Installation / Diagnostic Log",
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w",
        )
        log_hdr.pack(anchor="w", padx=12, pady=(6, 2))

        self.log_box = ctk.CTkTextbox(
            self.log_frame,
            height=100,
            wrap="none",
            font=ctk.CTkFont(family="Consolas", size=11),
        )
        self.log_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Footer Actions
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", padx=30, pady=(8, 20))

        self.recheck_btn = ctk.CTkButton(
            footer,
            text="🔄 Re-Check",
            width=110,
            height=36,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            command=self.run_checks,
        )
        self.recheck_btn.pack(side="left")

        self.install_all_btn = ctk.CTkButton(
            footer,
            text="⚡ Install Missing",
            width=140,
            height=36,
            fg_color="#D83B01",
            hover_color="#A42B00",
            command=self._install_missing,
        )
        self.install_all_btn.pack(side="left", padx=10)

        self.continue_btn = ctk.CTkButton(
            footer,
            text="Continue to Contests ➔",
            font=ctk.CTkFont(size=13, weight="bold"),
            width=180,
            height=36,
            fg_color="#107C41",
            hover_color="#0B5A2F",
            command=self._finish_setup,
        )
        self.continue_btn.pack(side="right")

    def log(self, text: str):
        """Append log text from any thread."""
        def _app():
            self.log_box.insert("end", text)
            self.log_box.see("end")

        self.after(0, _app)

    def run_checks(self):
        """Run all dependency checks and render checklist."""
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        loading_lbl = ctk.CTkLabel(
            self.cards_frame,
            text="Scanning system environment...",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        )
        loading_lbl.pack(pady=30)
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
                text="Skip & Continue Anyway ➔",
                fg_color="gray",
                hover_color="gray30",
            )
        else:
            self.install_all_btn.pack_forget()
            self.continue_btn.configure(
                text="Continue to Contests ➔",
                fg_color="#107C41",
                hover_color="#0B5A2F",
            )

        self.log("Dependency scan completed.\n")

    def _render_item_row(self, item: dict):
        row = ctk.CTkFrame(self.cards_frame, fg_color=("gray95", "gray17"), corner_radius=8)
        row.pack(fill="x", pady=4, padx=4)

        icon = "✓" if item["valid"] else "✕"
        col = "#107C41" if item["valid"] else ("#C42B1C" if item.get("name") != "Docker (Optional)" else "gray")

        icon_lbl = ctk.CTkLabel(
            row,
            text=icon,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=col,
            width=28,
        )
        icon_lbl.pack(side="left", padx=(10, 4), pady=10)

        details = ctk.CTkFrame(row, fg_color="transparent")
        details.pack(side="left", fill="x", expand=True, padx=4, pady=6)

        name_lbl = ctk.CTkLabel(
            details,
            text=item["name"],
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        )
        name_lbl.pack(anchor="w")

        info_text = item.get("detail") or item.get("version") or ""
        info_lbl = ctk.CTkLabel(
            details,
            text=info_text,
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        info_lbl.pack(anchor="w")

        status_text = "READY" if item["valid"] else ("MISSING" if item.get("name") != "Docker (Optional)" else "OPTIONAL")
        status_lbl = ctk.CTkLabel(
            row,
            text=status_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=col,
            padx=10,
        )
        status_lbl.pack(side="right", padx=(4, 12))

    def _install_missing(self):
        if self._is_installing:
            return

        def _worker():
            self._is_installing = True
            self.install_all_btn.configure(state="disabled")
            self.log("Starting automated installation of missing requirements...\n")

            # Check missing pip packages
            missing_pip = []
            for pkg in ["customtkinter", "pyperclip", "pygments"]:
                if not deps.check_pip_package(pkg)["valid"]:
                    missing_pip.append(pkg)

            if missing_pip:
                self.log(f"Installing Python packages: {', '.join(missing_pip)}...\n")
                deps.install_pip_packages(missing_pip, log_callback=self.log)

            # Check g++
            if not deps.check_gpp()["valid"]:
                self.log("Attempting to install g++ via winget...\n")
                deps.install_gpp_windows(log_callback=self.log)

            self.log("Installation process finished. Refreshing checks...\n")
            self._is_installing = False
            self.install_all_btn.configure(state="normal")
            self.after(500, self.run_checks)

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_setup(self):
        update_config_key("setup_completed", True)
        self.on_complete()
