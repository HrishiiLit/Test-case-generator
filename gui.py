#!/usr/bin/env python3
"""Entry point for the Testcase Generator GUI application."""
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main():
    try:
        from gui.app import TestcaseGeneratorApp
    except ImportError as e:
        print(f"Error loading GUI modules: {e}")
        print("Attempting to run dependency check...")
        try:
            from gui.utils import deps
            missing = []
            for pkg in ["customtkinter", "pyperclip"]:
                if not deps.check_pip_package(pkg)["valid"]:
                    missing.append(pkg)
            if missing:
                print(f"Installing missing packages: {missing}...")
                deps.install_pip_packages(missing)
                from gui.app import TestcaseGeneratorApp
            else:
                raise
        except Exception as install_err:
            print(f"Could not automatically install dependencies: {install_err}")
            sys.exit(1)

    try:
        app = TestcaseGeneratorApp()
        app.mainloop()
    except KeyboardInterrupt:
        # Exit cleanly on Ctrl+C from terminal
        pass


if __name__ == "__main__":
    main()
