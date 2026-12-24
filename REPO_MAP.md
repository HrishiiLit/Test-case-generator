# Repository Map (`testcase-generator`)

## 1. Overview
Folder-driven competitive-programming testcase generator producing HackerRank-ready ZIP archives (`input/inputNN.txt`, `output/outputNN.txt`) from per-problem `solution.cpp`, `spec.py` (Python DSL), and optional `checker.py`. Core CLI & framework (`generate_tests.py`, `framework/`) use Python 3.10+ stdlib and C++17 `g++` (or `Dockerfile` with `python:3.12-slim` + `g++`); optional desktop GUI (`gui.py`, `run_gui.bat`, `gui/`) uses CustomTkinter, `pyperclip`, and `pygments` (no database or web server).

## 2. Module Mind Map
```mermaid
mindmap
  root((testcase-generator))
    Entry Points
      ["generate_tests.py (CLI & pipeline)"]
      ["gui.py (GUI launcher + pip bootstrap)"]
      ["run_gui.bat (Windows batch launcher)"]
      ["Dockerfile (CLI container image)"]
    framework
      ["__init__.py (DSL public exports)"]
      ["problem.py (Problem, dedup, samples, redundancy)"]
      ["generators.py (Scalar, Array, String, Matrix, Line, Blocks)"]
      ["graphs.py (Graph, Tree)"]
      ["strategies.py (28 built-in strategies + applicability)"]
      ["validators.py (validate_testcase)"]
      ["runner.py (compile_cpp, run_cpp, normalize_output)"]
      ["zipper.py (create_problem_zip, verify_zip)"]
      ["checker.py (load_checker, ensure_checker)"]
    gui
      ["app.py (TestcaseGeneratorApp, SettingsModal)"]
      ["theme.py (PALETTE, fonts, bind_double_click)"]
      Screens
        ["setup_wizard.py (SetupWizard)"]
        ["contest_manager.py (ContestManager)"]
        ["problem_manager.py (ProblemManager)"]
        ["problem_workspace.py (ProblemWorkspace)"]
      components
        ["file_card.py (FileCard + fence strip)"]
        ["dialogs.py (InputDialog, ConfirmDialog, CopyPromptDialog)"]
        ["code_viewer.py (CodeViewerDialog)"]
        ["log_panel.py (LogPanel)"]
        ["toast.py (ToastNotification)"]
      utils
        ["prompt.py (build_prompt_with_testcase_count)"]
        ["runner.py (CommandRunner + Windows taskkill)"]
        ["deps.py (check/install Python, g++, pip, Docker)"]
        ["config.py (load_config, save_config)"]
    Prompts & Docs
      ["PROMPT.md (LLM spec+checker instructions)"]
      ["FRAMEWORK_PROMPT.md (Quick CLI reference)"]
      ["README.md"]
      ["docs/index.html (Static landing page)"]
    Tests & Data
      ["tests/ (9 test_* modules, unittest + pytest)"]
      ["contests/Sample_contest/ (Only git-tracked contest)"]
```

## 3. Request & Data Flows
- **Testcase Generation (CLI):** `generate_tests.main` → `discover_problems` → `load_spec` (`spec.py`) → `compile_cpp` (`solution.cpp`) & `load_checker` → `generate_in_memory` (`Problem.generate_sample_testcases` + `Problem.generate_testcases`) → `validate_case` → `write_testcase` (runs `solution.exe`; verifies literal `add_sample` outputs against `solution.cpp` / `checker.py`) → `create_problem_zip` & `verify_zip` → `Problem_N.zip`.
- **Dry-Run & Applicability Report:** `generate_tests.main(--dry-run)` → `dry_run` → `discover_problems(require_solution=False)` → `load_spec` → `spec.strategy_applicability` → (optional `--report`) `generate_in_memory` → `build_report_rows` / `format_report` → stdout summary (writes nothing).
- **GUI Execution & Cancellation:** `gui.main` → `TestcaseGeneratorApp` (gates on `setup_completed` + `deps.run_all_checks`) → `ContestManager` / `ProblemManager` / `ProblemWorkspace` (cards open via `Open` button or `bind_double_click`) → `CommandRunner.run` (daemon thread spawning `sys.executable generate_tests.py` or `docker run`) → streamed stdout via `strip_ansi` → `LogPanel.append_line` (`after(0, ...)`) | `Stop` → `CommandRunner.cancel` (`taskkill /F /T /PID` on Windows).
- **AI Prompt Copy & Paste Loop:** `ProblemWorkspace._copy_prompt_md` → `CopyPromptDialog` (count default `15`, optional `TLE`/`MLE` flags) → `build_prompt_with_testcase_count` (rewrites `PROMPT.md` in-memory) → `pyperclip.copy` → user pastes LLM reply into `FileCard._paste_from_clipboard` (regex strips ```` ``` ```` fences) → writes `solution.cpp` / `spec.py` / `checker.py`.

## 4. Key Contracts & Symbols
| Symbol | File | Inputs / Outputs | Side Effects |
|---|---|---|---|
| `Problem` | [framework/problem.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/problem.py) | `(name, testcases)` → `generate_testcases(rng)` / `generate_sample_testcases(rng, count=3)` | Checks `allow_redundant`; raises on zero-case or kept redundancy collision |
| `Problem.add_sample` | [framework/problem.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/problem.py) | `(callable)` \| `(input_str)` \| `(input_str, output_str)` → `self` | Stores literal samples in `_literal_samples` for precedence over fallback |
| `validate_testcase` | [framework/validators.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/validators.py) | `(spec, values)` → `list[str]` error messages | None (checks bounds, sizes, `Graph`/`Tree`, `Blocks` count) |
| `compile_cpp` / `run_cpp` | [framework/runner.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/runner.py) | `(solution_path)` → `exe_path`; `(exe_path, input_path, timeout)` → `stdout` | Invokes `g++ -std=c++17 -O2`; creates/deletes `solution(.exe)` |
| `create_problem_zip` / `verify_zip` | [framework/zipper.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/zipper.py) | `(tc_dir, output_path)` → ZIP (`inputNN.txt`, `outputNN.txt`) | Samples numbered `00..` before testcases; excludes `checker.py` |
| `load_checker` | [framework/checker.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/checker.py) | `(problem_dir)` → `Path \| None` | Imports `checker.py`; raises if `run_custom_checker` missing |
| `write_testcase` / `process_problem` | [generate_tests.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/generate_tests.py) | `(prob_dir, seed, timeout, no_solve, keep, report)` → `summary` dict | Writes `testcases/`, `report.txt`, `<id>.zip`; fails on sample output mismatch |
| `build_prompt_with_testcase_count` | [gui/utils/prompt.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/utils/prompt.py) | `(prompt_text, count, target_tle, target_mle)` → `str` | Pure transform; injects banner, updates Rule 10 & Step 3, optionally injects MLE section |
| `CommandRunner.run` / `.cancel` | [gui/utils/runner.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/utils/runner.py) | `(contest_name, problem_filter, ...)` → threaded callbacks | Spawns `generate_tests.py` or Docker; `taskkill /F /T /PID` on Windows |
| `bind_double_click` | [gui/theme.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/theme.py) | `(widget, callback)` → `None` | Recursively binds `<Double-Button-1>` + `cursor="hand2"`, skipping `CTkButton` |

## 5. Cross-Cutting Concerns
- **Config:** Stored locally in `.gui_config.json` (gitignored) via `gui/utils/config.py` (`appearance_mode`, `default_seed=12345`, `default_timeout=30`, `default_testcases=15`, `use_docker=False`, `setup_completed`). No env vars or `.env` required; `LOCALAPPDATA` probed for `winget.exe` fallback in `gui/utils/deps.py`.
- **Dependencies & Runtime:** CLI core is stdlib-only + `g++`. GUI requires `customtkinter`, `pyperclip` (optional `pygments` checked by `SetupWizard`). On Windows, `py` launcher is preferred over MSYS2 `python`.
- **Error Handling & Threading:** Worker threads (`CommandRunner`, `SetupWizard._install_missing`) marshal all Tk/CTk mutations onto the main loop via `widget.after(0, ...)` and guard with `winfo_exists()`. Validation errors drop invalid generated draws with retries (`MAX_RETRIES = 10`) rather than aborting, except `spec.allow_redundant=False` shape collisions and literal sample mismatches (`generate_tests.py`), which fail fast.
- **Logging:** CLI attaches `ConsoleFormatter` (`  note    `) on root logger to stderr; `Printer` writes structured progress/tables. GUI captures combined `stdout`/`stderr` into read-only `LogPanel` with ANSI stripping (`strip_ansi`).
- **Git & Packaging Rules:** `.gitignore` ignores all `contests/*` except `contests/Sample_contest/**`, plus `**/testcases/`, `**/*.zip`, and compiled `solution(.exe)`. `checker.py` is never packed into ZIPs and must remain Python 2.7 compatible (no f-strings, `float(...)` division) per `PROMPT.md`.

## 6. Task-to-File Routing Table
| Agent Task | Files to Read First | Verification Command / Tests |
|---|---|---|
| Add data type or input block | [framework/generators.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/generators.py), [framework/validators.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/validators.py), [framework/__init__.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/__init__.py) | `py -m pytest tests/test_multitest_blocks.py tests/test_graph_strategies.py -v` |
| Add/fix built-in test strategy | [framework/strategies.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/strategies.py), [framework/problem.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/problem.py) | `py -m pytest tests/test_strategy_applicability.py tests/test_generation_count.py tests/test_redundancy.py -v` |
| Change sample/ZIP pipeline or CLI flags | [generate_tests.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/generate_tests.py), [framework/zipper.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/zipper.py), [framework/runner.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/runner.py) | `py -m pytest tests/test_samples.py tests/test_report.py tests/test_error_reporting.py -v` |
| Modify GUI theme, screens, or cards | [gui/theme.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/theme.py), [gui/app.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/app.py), [gui/problem_workspace.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/problem_workspace.py), [gui/contest_manager.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/contest_manager.py), [gui/problem_manager.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/problem_manager.py) | `py -m pytest tests/test_gui.py -v` |
| Modify AI prompt or copy dialog | [PROMPT.md](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/PROMPT.md), [gui/utils/prompt.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/utils/prompt.py), [gui/components/dialogs.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/components/dialogs.py) | `py -m pytest tests/test_gui.py -k "prompt or copy_prompt" -v` |
| Run full test suite | [tests/](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/tests) | `py -m pytest tests/ -v` (`68 passed` observed) |

## 7. Staleness Guard & Gotchas
- **Generated On:** `2026-12-24` | **Base HEAD:** `7f1472be0230eb74f42dc912deb604eb8655ee59` *(Note: working tree at generation also held uncommitted updates in [generate_tests.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/generate_tests.py), [framework/problem.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/framework/problem.py), [PROMPT.md](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/PROMPT.md), and [tests/test_samples.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/tests/test_samples.py))*.
- **Update triggers:** New files/directories under `framework/`, `gui/`, or `tests/`; changes to CLI flags in `generate_tests.py`; changes to `Problem` / `add_sample` / `PROMPT.md` headings or markers.
- **Gotchas & Coupling Risks:**
  - `gui/utils/prompt.py` relies on exact regex anchors in `PROMPT.md` (`spec = Problem(name="Problem Name", testcases=...)`, `10. **testcases count**: Set to <N> test cases total.`, `**Step 3: Skip TLE if not needed**`, `### Sample Test Cases (REQUIRED)`, and the final checklist line); editing those headings in `PROMPT.md` without updating `gui/utils/prompt.py` silently breaks prompt customization.
  - Special dict keys `"__blocks__"`, `"__literal_input__"`, `"__literal_output__"`, and `STRATEGY_KEY` (`"__strategy__"`) are internal contracts across `Problem`, `validators.py`, and `generate_tests.py`.
  - CustomTkinter card labels catch `<Double-Button-1>` before parent frames; always attach new clickable cards through `bind_double_click` in [gui/theme.py](file:///c:/Users/hrish/Downloads/Files/TestCases/testcase-generator/gui/theme.py).
  - Contest/problem folder names cannot contain spaces or Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`) when created via `InputDialog`.
