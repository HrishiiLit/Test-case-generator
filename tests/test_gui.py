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


def test_windows_reserved_names_validation():
    """Verify that Windows reserved device names are in the exclusion list."""
    from gui.components.dialogs import WINDOWS_RESERVED_NAMES

    for reserved in ["CON", "PRN", "AUX", "NUL", "COM1", "LPT1"]:
        assert reserved in WINDOWS_RESERVED_NAMES


def test_code_fence_extraction():
    """Verify extraction of code enclosed in markdown code fences with preamble/postamble."""
    import re

    raw_ai_response = (
        "Here is the solution for your problem:\n\n"
        "```cpp\n"
        "#include <iostream>\n"
        "using namespace std;\n"
        "int main() { return 0; }\n"
        "```\n\n"
        "Let me know if you need optimizations!"
    )

    cleaned = raw_ai_response.strip()
    match = re.search(r"```(?:cpp|c\+\+|py|python)?\s*\n([\s\S]*?)\n```", cleaned, re.IGNORECASE)
    assert match is not None
    extracted = match.group(1).strip()
    assert "#include <iostream>" in extracted
    assert "Here is the solution" not in extracted
    assert "optimizations" not in extracted


def test_check_pip_package_spec():
    """Verify non-importing check_pip_package correctly detects present and missing modules."""
    res_present = deps.check_pip_package("pytest")
    assert res_present["found"] is True
    assert res_present["valid"] is True

    res_missing = deps.check_pip_package("totally_nonexistent_package_foo_bar_xyz")
    assert res_missing["found"] is False
    assert res_missing["valid"] is False
    assert res_missing["can_auto_install"] is True


def test_parse_testcase_count():
    """Validate testcase count parsing and bounds checks."""
    from gui.utils.prompt import DEFAULT_TESTCASE_COUNT, parse_testcase_count

    assert DEFAULT_TESTCASE_COUNT == 15
    assert config.DEFAULT_CONFIG["default_testcases"] == 15
    assert parse_testcase_count("15") == 15
    assert parse_testcase_count("  42  ") == 42

    for bad in ["", "   ", "abc", "0", "-5", "1001", "12.5"]:
        with pytest.raises(ValueError):
            parse_testcase_count(bad)


def test_build_prompt_with_testcase_count():
    """Verify PROMPT.md is updated consistently with the selected testcase count."""
    from gui.utils.prompt import build_prompt_with_testcase_count

    prompt_path = Path(__file__).resolve().parent.parent / "PROMPT.md"
    raw = prompt_path.read_text(encoding="utf-8")

    updated = build_prompt_with_testcase_count(raw, 25)
    assert 'spec = Problem(name="Problem Name", testcases=25)' in updated
    assert "10. **testcases count**: Set to 25 test cases total." in updated
    assert "**Target Testcases Count:**" in updated
    assert "exactly 25 test cases" in updated
    assert "Set to 10 test cases total." not in updated

    # Re-applying with a different count updates rather than duplicating the banner
    re_updated = build_prompt_with_testcase_count(updated, 15)
    assert 'spec = Problem(name="Problem Name", testcases=15)' in re_updated
    assert "10. **testcases count**: Set to 15 test cases total." in re_updated
    assert re_updated.count("**Target Testcases Count:**") == 1


def test_copy_prompt_dialog_import():
    """Ensure CopyPromptDialog imports cleanly alongside dialogs."""
    from gui.components.dialogs import CopyPromptDialog

    assert 15 in CopyPromptDialog.PRESETS


def test_build_prompt_tle_and_mle_targeting():
    """Verify TLE and MLE flags customize PROMPT.md cleanly and idempotently."""
    from gui.utils.prompt import (
        build_prompt_with_testcase_count,
        format_failure_mode_summary,
    )

    assert format_failure_mode_summary(False, False) == ""
    assert format_failure_mode_summary(True, False) == "TLE"
    assert format_failure_mode_summary(False, True) == "MLE"
    assert format_failure_mode_summary(True, True) == "TLE + MLE"

    prompt_path = Path(__file__).resolve().parent.parent / "PROMPT.md"
    raw = prompt_path.read_text(encoding="utf-8")

    # Standard (neither TLE nor MLE forced)
    std_prompt = build_prompt_with_testcase_count(raw, 15, target_tle=False, target_mle=False)
    assert "**Stress Target" not in std_prompt
    assert "### MLE Considerations (Enabled)" not in std_prompt
    assert "**Step 3: Skip TLE if not needed**" in std_prompt

    # TLE only
    tle_prompt = build_prompt_with_testcase_count(raw, 20, target_tle=True, target_mle=False)
    assert "**Stress Target (TLE):**" in tle_prompt
    assert "**Step 3: TLE Targeting ENABLED (Required)**" in tle_prompt
    assert "**Step 3: Skip TLE if not needed**" not in tle_prompt
    assert "**TLE Target:**" in tle_prompt
    assert "### MLE Considerations (Enabled)" not in tle_prompt

    # MLE only
    mle_prompt = build_prompt_with_testcase_count(raw, 15, target_tle=False, target_mle=True)
    assert "**Stress Target (MLE):**" in mle_prompt
    assert "### MLE Considerations (Enabled)" in mle_prompt
    assert "case_mle_stress" in mle_prompt
    assert "**MLE Target:**" in mle_prompt
    assert "**Step 3: Skip TLE if not needed**" in mle_prompt

    # Both TLE and MLE
    both_prompt = build_prompt_with_testcase_count(raw, 30, target_tle=True, target_mle=True)
    assert "**Stress Target (TLE + MLE):**" in both_prompt
    assert "**Step 3: TLE Targeting ENABLED (Required)**" in both_prompt
    assert both_prompt.count("### MLE Considerations (Enabled)") == 1
    assert both_prompt.count("**TLE Target:**") == 1
    assert both_prompt.count("**MLE Target:**") == 1

    # Re-applying MLE-off removes MLE section cleanly without duplication
    reapplied = build_prompt_with_testcase_count(both_prompt, 15, target_tle=True, target_mle=False)
    assert reapplied.count("**Target Testcases Count:**") == 1
    assert "**Stress Target (TLE):**" in reapplied
    assert "### MLE Considerations (Enabled)" not in reapplied
    assert "**MLE Target:**" not in reapplied


def test_problem_workspace_start_and_stop_run(monkeypatch):
    """Ensure ProblemWorkspace._start_run actually invokes runner.run and _stop_run recovers cleanly."""
    import customtkinter as ctk
    from gui.problem_workspace import ProblemWorkspace

    root = ctk.CTk()
    root.withdraw()
    try:
        ws = ProblemWorkspace(
            root,
            contest_name="Sample_contest",
            problem_name="Problem_1",
            on_back=lambda: None,
        )

        called = []

        def fake_run(**kwargs):
            called.append(kwargs)
            kwargs["done_callback"](True, 0)

        monkeypatch.setattr(ws.runner, "run", fake_run)
        ws._start_run(dry_run=True)
        root.update()

        assert len(called) == 1
        assert called[0]["contest_name"] == "Sample_contest"
        assert called[0]["problem_filter"] == "Problem_1"
        assert called[0]["dry_run"] is True
        assert ws.gen_btn.cget("state") == "normal"

        # Verify _stop_run recovers buttons cleanly even when runner is not running
        ws.gen_btn.configure(state="disabled")
        ws._stop_run()
        assert ws.gen_btn.cget("state") == "normal"
    finally:
        root.destroy()


def test_double_click_opens_contest_and_problem():
    """Verify double-clicking contest or problem card triggers navigation without firing on buttons."""
    import customtkinter as ctk
    from gui.contest_manager import ContestManager
    from gui.problem_manager import ProblemManager

    root = ctk.CTk()
    root.deiconify()
    try:
        opened_contests = []
        cm = ContestManager(
            root,
            on_open_contest=lambda c: opened_contests.append(c),
            on_goto_setup=lambda: None,
        )
        cm.pack()
        root.update()

        contest_cards = cm.list_frame.winfo_children()
        assert len(contest_cards) >= 1
        first_card = contest_cards[0]
        left_frame = first_card.winfo_children()[0]
        title_row = left_frame.winfo_children()[0]
        title_lbl = title_row.winfo_children()[0]

        for _ in range(2):
            title_lbl._label.event_generate("<Button-1>")
            title_lbl._label.event_generate("<ButtonRelease-1>")
        root.update()
        assert len(opened_contests) == 1

        opened_problems = []
        pm = ProblemManager(
            root,
            contest_name="Sample_contest",
            on_back=lambda: None,
            on_open_problem=lambda c, p: opened_problems.append((c, p)),
        )
        pm.pack()
        root.update()

        prob_cards = pm.list_frame.winfo_children()
        assert len(prob_cards) >= 1
        p_card = prob_cards[0]
        p_left = p_card.winfo_children()[0]
        p_title_row = p_left.winfo_children()[0]
        p_lbl = p_title_row.winfo_children()[0]

        for _ in range(2):
            p_lbl._label.event_generate("<Button-1>")
            p_lbl._label.event_generate("<ButtonRelease-1>")
        root.update()
        assert len(opened_problems) == 1
        assert opened_problems[0][0] == "Sample_contest"
    finally:
        root.destroy()
