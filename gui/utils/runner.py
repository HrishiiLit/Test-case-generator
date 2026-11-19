"""Subprocess execution wrapper for generate_tests.py."""
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Callable, Optional

ANSI_ESCAPE_PATTERN = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def strip_ansi(text: str) -> str:
    """Remove terminal ANSI color escape sequences."""
    return ANSI_ESCAPE_PATTERN.sub("", text)


class CommandRunner:
    """Runs generation CLI commands in a background thread with real-time callbacks."""

    def __init__(self):
        self._current_process: Optional[subprocess.Popen] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False

    @property
    def is_running(self) -> bool:
        return self._is_running

    def cancel(self):
        """Terminate the active running process and any child processes."""
        if self._current_process and self._is_running:
            try:
                pid = self._current_process.pid
                if sys.platform == "win32":
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(pid)],
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                else:
                    self._current_process.kill()
            except Exception:
                try:
                    self._current_process.kill()
                except Exception:
                    pass

    def run(
        self,
        contest_name: str,
        problem_filter: Optional[str] = None,
        seed: int = 12345,
        timeout: int = 30,
        dry_run: bool = False,
        no_solve: bool = False,
        report: bool = False,
        keep: bool = False,
        use_docker: bool = False,
        line_callback: Optional[Callable[[str], None]] = None,
        done_callback: Optional[Callable[[bool, int], None]] = None,
    ):
        """Start generation in a background thread."""
        if self._is_running:
            if line_callback:
                line_callback("Another command is already running.\n")
            return

        def _worker():
            self._is_running = True
            project_root = Path(__file__).resolve().parent.parent.parent

            # Build command
            if use_docker:
                # docker run --rm -v "${PWD}:/app" testcase-generator contests/...
                contest_arg = f"contests/{contest_name}"
                cmd = [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{project_root}:/app",
                    "testcase-generator",
                    contest_arg,
                ]
            else:
                # python generate_tests.py contests/...
                contest_path = str(Path("contests") / contest_name)
                cmd = [sys.executable, "generate_tests.py", contest_path]

            if problem_filter:
                cmd.extend(["--problem", problem_filter])
            if seed != 12345:
                cmd.extend(["--seed", str(seed)])
            if timeout != 30:
                cmd.extend(["--timeout", str(timeout)])
            if dry_run:
                cmd.append("--dry-run")
            if no_solve:
                cmd.append("--no-solve")
            if report:
                cmd.append("--report")
            if keep:
                cmd.append("--keep")

            if line_callback:
                line_callback(f"Command: {' '.join(cmd)}\n")
                line_callback("-" * 65 + "\n")

            returncode = 0
            try:
                # In Windows, ensure utf-8 encoding and prevent popping up console windows
                creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                self._current_process = subprocess.Popen(
                    cmd,
                    cwd=str(project_root),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    creationflags=creationflags,
                )

                if self._current_process.stdout:
                    for line in self._current_process.stdout:
                        clean_line = strip_ansi(line)
                        if line_callback:
                            line_callback(clean_line)

                self._current_process.wait()
                returncode = self._current_process.returncode
            except Exception as e:
                returncode = 1
                if line_callback:
                    line_callback(f"\nExecution error: {e}\n")
            finally:
                self._is_running = False
                self._current_process = None
                if line_callback:
                    status_text = "COMPLETED SUCCESSFULLY" if returncode == 0 else f"FAILED (Exit Code {returncode})"
                    line_callback(f"\n[{status_text}]\n")
                if done_callback:
                    done_callback(returncode == 0, returncode)

        self._thread = threading.Thread(target=_worker, daemon=True)
        self._thread.start()
