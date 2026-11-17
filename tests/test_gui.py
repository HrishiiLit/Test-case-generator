"""Automated unit and integration tests for the GUI modules."""
import os
import sys
from pathlib import Path
import pytest

from gui.utils import deps
from gui.utils import config
from gui.utils.runner import CommandRunner, strip_ansi
from gui.components.file_card import FileCard


def test_dependency_checks():
    """Verify that dependency check functions return expected keys and types."""
    results = deps.run_all_checks()
    assert "all_valid" in results
    assert "items" in results
    assert len(results["items"]) >= 5

    py_item = deps.check_python_version()
    assert py_item["valid"] is True
    assert py_item["name"] == "Python"


def test_config_load_and_save(tmp_path):
    """Test loading and saving GUI configuration."""
    cfg = config.load_config()
    assert isinstance(cfg, dict)
    assert "appearance_mode" in cfg
    assert "default_seed" in cfg

    # Save and reload test
    test_seed = 998877
    cfg["default_seed"] = test_seed
    config.save_config(cfg)
    reloaded = config.load_config()
    assert reloaded["default_seed"] == test_seed

    # Reset back to default
    cfg["default_seed"] = 12345
    config.save_config(cfg)


def test_strip_ansi():
    """Verify terminal ANSI escape code removal."""
    raw = "\x1b[32mSuccess\x1b[0m and \x1b[31mError\x1b[0m"
    clean = strip_ansi(raw)
    assert clean == "Success and Error"


def test_prompt_md_exists():
    """Ensure PROMPT.md exists in root and is readable for the clipboard copy button."""
    prompt_path = Path(__file__).resolve().parent.parent / "PROMPT.md"
    assert prompt_path.exists()
    content = prompt_path.read_text(encoding="utf-8")
    assert len(content) > 100
    assert "spec.py" in content


def test_command_runner_dry_run():
    """Test CommandRunner executes generate_tests.py dry-run properly."""
    runner = CommandRunner()
    lines = []
    done_flags = []

    def on_line(l):
        lines.append(l)

    def on_done(success, code):
        done_flags.append((success, code))

    runner.run(
        contest_name="Sample_contest",
        problem_filter="Problem_1",
        dry_run=True,
        line_callback=on_line,
        done_callback=on_done,
    )

    # Wait for thread to finish
    if runner._thread:
        runner._thread.join(timeout=15)

    assert len(done_flags) == 1
    success, code = done_flags[0]
    assert success is True
    assert code == 0
    full_output = "".join(lines)
    assert "Problem_1" in full_output
