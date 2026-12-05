"""Helpers for customizing PROMPT.md with user-selected testcase count and TLE/MLE targets."""
import re

DEFAULT_TESTCASE_COUNT = 15
MIN_TESTCASE_COUNT = 1
MAX_TESTCASE_COUNT = 1000

_TLE_STEP3_ORIGINAL = (
    r"\*\*Step 3: Skip TLE if not needed\*\*\s*\n\s*\n"
    r"If the solution uses only O\(n\) or O\(n log n\) algorithms with efficient "
    r"data structures \(`map`, `set`, `sort`, `priority_queue`\), no custom TLE case "
    r"is needed\. Do NOT add one\."
)

_TLE_STEP3_FORCED_BLOCK = (
    "**Step 3: TLE Targeting ENABLED (Required)**\n\n"
    "The user has marked this problem to **trigger TLE on naive/suboptimal solutions**. "
    "Even if the official `solution.cpp` runs in O(n) or O(n log n), you **MUST** include "
    "at least 1–2 dedicated `case_tle_*` custom cases pushing inputs to maximum constraints "
    "(max `n`, max `m`, max `t` blocks, `unordered_map` hash collisions, O(n²) worst-case "
    "orderings, dense graphs, or deep/exponential search inputs as applicable) while ensuring "
    "the official `solution.cpp` still passes comfortably within the time limit."
)

_MLE_SECTION = """### MLE Considerations (Enabled)

The user has marked this problem to **trigger MLE (Memory Limit Exceeded)** on memory-heavy or naive solutions. Include at least 1–2 dedicated `case_mle_*` custom cases tailored to the problem's constraints while ensuring the official `solution.cpp` stays safely within the memory limit:

1. **Large 2D DP / Adjacency Matrix (`O(N²)` memory):**
   - Maximize dimensions (`n`, `m`, `W`) up to their upper bounds so solutions allocating `dp[n][n]` or `adj[n][n]` exceed the memory limit (e.g., 256–512 MB).
2. **Hash Maps / Frequency Arrays / Tries (`O(N)` high-constant memory):**
   - Maximize **distinct** keys/strings/substrings so `unordered_map`, `set`, `gp_hash_table`, trie nodes, or uncompressed coordinate tables allocate maximum heap memory (plus hash collisions if applicable).
3. **Deep Recursion Stack Overflow:**
   - For trees/graphs, construct a **maximum-depth path/skewed chain** (`n = max_n`) to exhaust call-stack or memoization memory in naive recursive DFS/BFS.
4. **Max Input Size & Multi-Test Saturation:**
   - For variable-length strings/arrays or `Blocks(...)` problems, saturate `t` and element sizes near their maximum legal limits (respecting any sum-of-N constraint stated in the problem).

```python
def case_mle_stress(rng):
    \"\"\"Maximize distinct values and size to stress heap/DP/recursion memory.\"\"\"
    N_val = MAX_N  # Use problem's exact declared maximum N
    a = list(range(1, N_val + 1))  # All distinct elements at maximum size
    return {"n": N_val, "a": a}
```
"""

_CHECKLIST_TLE_LINE = (
    "- [ ] **TLE Target:** `spec.py` includes dedicated `case_tle_*` custom case(s) "
    "to catch suboptimal time complexity while remaining valid for `solution.cpp`."
)
_CHECKLIST_MLE_LINE = (
    "- [ ] **MLE Target:** `spec.py` includes dedicated `case_mle_*` custom case(s) "
    "to stress heap/DP/stack memory within valid bounds."
)


def parse_testcase_count(raw_value: str) -> int:
    """Validate and parse a testcase count string within allowed bounds."""
    stripped = raw_value.strip()
    if not stripped:
        raise ValueError("Please enter the number of testcases.")
    try:
        count = int(stripped)
    except ValueError as exc:
        raise ValueError("Testcase count must be a whole number.") from exc
    if count < MIN_TESTCASE_COUNT or count > MAX_TESTCASE_COUNT:
        raise ValueError(
            f"Testcase count must be between {MIN_TESTCASE_COUNT} and {MAX_TESTCASE_COUNT}."
        )
    return count


def format_failure_mode_summary(target_tle: bool = False, target_mle: bool = False) -> str:
    """Return a concise human-readable label for selected TLE/MLE targets."""
    modes = []
    if target_tle:
        modes.append("TLE")
    if target_mle:
        modes.append("MLE")
    return " + ".join(modes)


def _build_top_banner(testcase_count: int, target_tle: bool, target_mle: bool) -> str:
    """Build the top directive blockquote summarizing testcase count and TLE/MLE targets."""
    lines = [
        f"> **Target Testcases Count:** Configure `spec.py` to generate "
        f"**exactly {testcase_count} test cases** (`testcases={testcase_count}`)."
    ]
    if target_tle and target_mle:
        lines.append(
            "> **Stress Target (TLE + MLE):** This problem is expected to trigger **both TLE and MLE** "
            "on naive/suboptimal solutions. You **MUST** include dedicated `case_tle_*` and `case_mle_*` "
            "custom cases pushing time and memory bottlenecks near maximum constraints while keeping `solution.cpp` AC."
        )
    elif target_tle:
        lines.append(
            "> **Stress Target (TLE):** This problem is expected to trigger **TLE (Time Limit Exceeded)** "
            "on naive/suboptimal solutions. You **MUST** include dedicated `case_tle_*` custom cases "
            "(max constraints, worst-case orderings, hash collisions, or dense graphs) while keeping `solution.cpp` AC."
        )
    elif target_mle:
        lines.append(
            "> **Stress Target (MLE):** This problem is expected to trigger **MLE (Memory Limit Exceeded)** "
            "on memory-heavy/naive solutions. You **MUST** include dedicated `case_mle_*` custom cases "
            "(max distinct elements, large 2D state / matrix limits, deep recursion chains) while keeping `solution.cpp` AC."
        )
    return "\n".join(lines)


def build_prompt_with_testcase_count(
    prompt_text: str,
    testcase_count: int,
    target_tle: bool = False,
    target_mle: bool = False,
) -> str:
    """Return PROMPT.md text updated with testcase count and optional TLE/MLE targeting."""
    if not isinstance(testcase_count, int) or isinstance(testcase_count, bool):
        raise ValueError("testcase_count must be an integer.")
    if testcase_count < MIN_TESTCASE_COUNT or testcase_count > MAX_TESTCASE_COUNT:
        raise ValueError(
            f"testcase_count must be between {MIN_TESTCASE_COUNT} and {MAX_TESTCASE_COUNT}."
        )

    updated = prompt_text

    # 1. Update the Framework API example (`spec = Problem(name="Problem Name", testcases=...)`)
    updated = re.sub(
        r'(spec\s*=\s*Problem\s*\(\s*name\s*=\s*"Problem Name"\s*,\s*testcases\s*=\s*)(?:N|\d+)(\s*\))',
        rf"\g<1>{testcase_count}\g<2>",
        updated,
        count=1,
    )

    # 2. Update Rule 10 (`10. **testcases count**: Set to <N> test cases total.`)
    updated = re.sub(
        r"(10\.\s*\*\*testcases count\*\*:\s*Set to\s+)\d+(\s+test cases total\.)",
        rf"\g<1>{testcase_count}\g<2>",
        updated,
        count=1,
    )

    # 3. Insert or replace top directive banner (count + TLE/MLE target)
    banner = _build_top_banner(testcase_count, target_tle, target_mle)
    existing_banner_re = re.compile(
        r"^>\s*\*\*Target Testcases Count:\*\*.*(?:\n>\s*\*\*Stress Target.*)?",
        re.MULTILINE,
    )
    if existing_banner_re.search(updated):
        updated = existing_banner_re.sub(banner, updated, count=1)
    elif updated.startswith("# "):
        first_newline = updated.find("\n")
        if first_newline != -1:
            body = updated[first_newline + 1 :].lstrip("\n")
            updated = f"{updated[: first_newline + 1]}\n{banner}\n\n{body}"
        else:
            updated = f"{updated}\n\n{banner}"
    else:
        updated = f"{banner}\n\n{updated}"

    # 4. Update Step 3 under TLE Considerations when TLE targeting is toggled
    if target_tle:
        if re.search(_TLE_STEP3_ORIGINAL, updated):
            updated = re.sub(_TLE_STEP3_ORIGINAL, _TLE_STEP3_FORCED_BLOCK, updated, count=1)
        elif "**Step 3: TLE Targeting ENABLED (Required)**" not in updated:
            key_rules_marker = "**Key rules for ALL TLE cases:**"
            if key_rules_marker in updated:
                updated = updated.replace(
                    key_rules_marker,
                    f"{_TLE_STEP3_FORCED_BLOCK}\n\n{key_rules_marker}",
                    1,
                )

    # 5. Inject or remove dedicated MLE Considerations section
    mle_section_re = re.compile(
        r"### MLE Considerations \(Enabled\)\n[\s\S]*?(?=\n### Sample Test Cases \(REQUIRED\)|\Z)"
    )
    updated = mle_section_re.sub("", updated)
    if target_mle:
        sample_marker = "### Sample Test Cases (REQUIRED)"
        if sample_marker in updated:
            updated = updated.replace(sample_marker, f"{_MLE_SECTION}\n{sample_marker}", 1)
        else:
            updated = f"{updated.rstrip()}\n\n{_MLE_SECTION}"

    # 6. Keep Pre-Flight Checklist synced cleanly
    updated = updated.replace(f"\n{_CHECKLIST_TLE_LINE}", "").replace(f"\n{_CHECKLIST_MLE_LINE}", "")
    extra_checks = []
    if target_tle:
        extra_checks.append(_CHECKLIST_TLE_LINE)
    if target_mle:
        extra_checks.append(_CHECKLIST_MLE_LINE)
    if extra_checks:
        checklist_anchor = "- [ ] `checker.py` uses `float(...)` for division when setting `r_obj.score`."
        addition = "\n" + "\n".join(extra_checks)
        if checklist_anchor in updated:
            updated = updated.replace(checklist_anchor, f"{checklist_anchor}{addition}", 1)
        else:
            updated = f"{updated.rstrip()}{addition}\n"

    return updated
