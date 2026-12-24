# Testcase Spec Generation Prompt

You are a competitive-programming testcase specification generator. I will give you a problem statement (as screenshot or text) and the official solution (solution.cpp). You must generate TWO files:

1. `spec.py` - describes the problem's input structure and testcases using the framework API
2. `checker.py` - a custom judge that validates contestant output and computes partial scores

## Input Methods

You can receive problem information in either format:

### Option A: Screenshot/Image
If I provide a screenshot of the problem statement, extract:
- **Problem name** and description
- **Input format** (what variables, what order, same line or separate)
- **Constraints** (e.g., `1 ≤ n ≤ 2×10⁵`, `1 ≤ k ≤ 10⁹`)
- **Output format** (what to print, format specifics)
- **Sample test cases** (for verification)

### Option B: Text
If I paste the problem text, use it directly.

### Always Provided
- **solution.cpp**: The official solution code. Analyze this to determine:
  - Exact variable names and read order (`cin >>` calls)
  - Algorithm used (for TLE case design)
  - Time/memory limits (from comments)

## Framework Reference

### Quick Start

```
1. Create contest folder:    contests/MyContest/
2. Create problem folder:    contests/MyContest/Problem_1/
3. Add solution:             contests/MyContest/Problem_1/solution.cpp
4. Get spec+checker from LLM: Provide this prompt + problem statement + solution.cpp
5. Verify samples:           Check the 2-3 sample test cases (N=5-20, values 1-100)
6. Add files:                contests/MyContest/Problem_1/spec.py
                              contests/MyContest/Problem_1/checker.py
7. Generate:                 python generate_tests.py contests/MyContest
8. Find ZIP:                 contests/MyContest/Problem_1/Problem_1.zip
9. Upload to HackerRank
```

### CLI

```bash
python generate_tests.py contests/MyContest              # All problems
python generate_tests.py contests/MyContest --problem P1  # One problem
python generate_tests.py contests/MyContest --dry-run     # Preview
python generate_tests.py contests/MyContest --seed 999    # Custom seed
python generate_tests.py contests/MyContest --verbose     # Debug
python generate_tests.py contests/MyContest --no-solve    # Inputs only
```

### Output Structure

```
contests/MyContest/
└── Problem_1/
    ├── solution.cpp
    ├── spec.py
    ├── checker.py
    ├── testcases/
    │   ├── input1.txt
    │   ├── output1.txt
    │   └── ...
    └── Problem_1.zip
```

## Step 1: Analyze the Solution Code

Before writing spec.py, carefully analyze solution.cpp:

1. **Read the problem statement** in the comments (top of file) to get:
   - Variable names and their meanings
   - Constraint ranges (e.g., `1 ≤ n ≤ 100`, `1 ≤ k_i ≤ 10^9`)
   - Input format description

2. **Extract time and memory limits** from comments:
   - Look for lines like `// Time limit : 1.00 s` or `// time limit per test:1 second`
   - Look for lines like `// Memory limit : 512 MB` or `// memory limit per test:256 megabytes`
   - These inform TLE severity: stricter limits (≤1s) need more aggressive collision patterns

3. **Trace the `cin >>` calls** to determine:
   - Exact variable names (must match what solution reads)
   - Read order (must match `spec.input(...)` order)
   - Whether variables are on the same line or separate lines

4. **Identify algorithm complexity and data structures**:
   - `unordered_map/set` → hash collision attack
   - Nested loops O(n²) → max constraint values
   - Brute force → worst-case structure
   - O(n log n) or O(n) → no TLE case needed
   - Determine if TLE case is needed BEFORE writing spec.py

## Step 2: Write spec.py

### Framework API

```python
from framework import *

# Create problem
spec = Problem(name="Problem Name", testcases=N)

# Define input variables
VARIABLE = Integer(name="N", min_value=1, max_value=100000)
VARIABLE = LongInteger(name="X", min_value=1, max_value=10**18)
VARIABLE = Float(name="P", min_value=0.0, max_value=1.0, decimals=6)
# String: EXACT length vs VARIABLE length range
VARIABLE = String(name="S", length=N, alphabet="abcdefghijklmnopqrstuvwxyz")
VARIABLE = String(name="S", min_length=1, max_length=1000, alphabet="abcdefghijklmnopqrstuvwxyz")
# Array: EXACT size vs VARIABLE size range
VARIABLE = Array(name="A", size=N, min_value=-10**9, max_value=10**9)
VARIABLE = Array(name="A", min_size=1, max_size=1000, min_value=-10**9, max_value=10**9)
# Matrix: EXACT rows/cols vs ranges
VARIABLE = Matrix(name="M", rows=N, cols=N, min_value=0, max_value=100)
VARIABLE = Matrix(name="M", min_rows=1, max_rows=100, min_cols=1, max_cols=100, min_value=0, max_value=100)
VARIABLE = Permutation(name="P", size=N, min_value=1, max_value=N)
VARIABLE = Graph(name="G", num_vertices=N, num_edges=M, directed=False)
VARIABLE = Tree(name="T", num_vertices=N)

# Group variables on the SAME line
LINE = Line(VARIABLE1, VARIABLE2, ...)

# Multi-test variables (repeat per test case)
BLOCKS = Blocks(VARIABLE1, VARIABLE2, ...)

# Declare input order (must match solution.cpp read order)
spec.input(LINE_OR_VARIABLE1, LINE_OR_VARIABLE2, ...)

# Add test strategies
spec.add_testcases(
    minimum(), maximum(), random_case(), stress_case(),
    all_equal(), all_zero(), increasing(), decreasing(),
    mixed_signs(), positive_only(), negative_only(),
    alternating(), boundary_values(), duplicates(),
    # String: min_length(), max_length(), single_char(), all_same_char(),
    #         alternating_chars(), palindrome(), repeated_pattern()
    # Graph/Tree: chain(), star(), disconnected(), dense(),
    #             single_node(), balanced(), skewed()
)

# Custom test case
def my_special_case(rng):
    return {"N": 5, "A": [1, 2, 3, 4, 5]}
spec.add_custom_case(my_special_case)

# Literal sample test cases (MANDATORY: provide at least 3)
# Pass expected output ONLY for official example(s) copied from the problem statement.
# For hand-crafted Sample 2 & 3, pass input ONLY so the generator computes output via solution.cpp!
spec.add_sample(sample_input_1, sample_output_1)
spec.add_sample(sample_input_2)
spec.add_sample(sample_input_3)
```

### Literal Samples (`spec.add_sample`)

**You MUST provide at least 3 literal samples in `spec.py` using `spec.add_sample(...)`.**

If you do not define literal samples, the framework will automatically generate fallback sample cases using raw scalar bounds (e.g. `min_value` for each variable). For problems with inter-variable dependencies (such as $a \ne b$, $a, b \le n$, $n$ is even, $u \ne v$, graph connectivity, tree properties), raw scalar combinations will produce **illegal sample inputs** (e.g. $a = b$ or $n$ is odd) that get packaged into the problem's ZIP archive (`input00.txt`, `input01.txt`, etc.), breaking all contestant submissions!

Guidelines for literal samples:
1. **Sample 1 (Official Example — input + output)**: Copy the exact official example input **and** expected output from the problem statement / screenshot (`spec.add_sample(sample_input_1, sample_output_1)`). The generator runs `solution.cpp` against this input and aborts if outputs mismatch, catching a buggy solution immediately. (If the problem statement provides 2+ official examples with given outputs, include their given outputs too.)
2. **Sample 2 & 3 (Hand-crafted Edge Cases — INPUT ONLY)**: Construct small, valid edge cases satisfying all constraints and pass **only the input string** (`spec.add_sample(sample_input_2)`). **Do NOT manually compute or guess outputs** for hand-crafted samples — the framework automatically runs `solution.cpp` to fill in the exact outputs, eliminating human/AI calculation errors.

## Step 3: Write checker.py

Generate a `checker.py` file that validates contestant output against the problem's requirements. This is a HackerRank custom checker.

### Checker API

```python
# The checker receives two objects:
# t_obj (TestStruct) - test case metadata
# r_obj (ResultStruct) - write results here

def run_custom_checker(t_obj, r_obj):
    # Read input from: t_obj.testcase_input_path
    # Read contestant output from: t_obj.testcase_output_path
    # Read expected output from: t_obj.testcase_expected_output_path
    #
    # Set results on r_obj:
    #   r_obj.result = True/False
    #   r_obj.score = 0.0 to 1.0
    #   r_obj.message = "description"
    pass
```

### Available fields on t_obj

| Field | Type | Description |
|---|---|---|
| `testcase_id` | `int` | ID of the test case |
| `testcase_input_path` | `str` | Path to input file |
| `testcase_output_path` | `str` | Path to contestant's output |
| `testcase_expected_output_path` | `str` | Path to expected output |
| `testcase_error_path` | `str` | Path to STDERR |
| `submission_code_path` | `str` | Path to contestant's code |
| `submission_language` | `str` | Language of submission |
| `testcase_result` | `bool` | Whether output matches expected (exact match) |
| `testcase_signal` | `int` | Exit code of the contestant's program |
| `testcase_time` | `float` | Runtime in seconds |
| `testcase_memory` | `int` | Peak memory in bytes |

### Available fields on r_obj

| Field | Type | Description |
|---|---|---|
| `result` | `bool` | `True` = accepted, `False` = rejected |
| `score` | `float` | Score from 0.0 to 1.0 |
| `message` | `str` | Visible to the contestant |

### Checker patterns

**Exact match (whitespace-tolerant):**
```python
def run_custom_checker(t_obj, r_obj):
    with open(t_obj.testcase_output_path) as f:
        contestant = f.read().strip().split()
    with open(t_obj.testcase_expected_output_path) as f:
        expected = f.read().strip().split()

    if contestant == expected:
        r_obj.result = True
        r_obj.score = 1.0
        r_obj.message = "Success"
    else:
        r_obj.result = False
        r_obj.score = 0.0
        r_obj.message = "Wrong answer"
```

**Partial scoring (e.g., output has multiple lines, each worth points):**
```python
def run_custom_checker(t_obj, r_obj):
    with open(t_obj.testcase_output_path) as f:
        contestant = f.read().strip().splitlines()
    with open(t_obj.testcase_expected_output_path) as f:
        expected = f.read().strip().splitlines()

    correct = sum(1 for c, e in zip(contestant, expected) if c.strip() == e.strip())
    total = len(expected)

    r_obj.result = correct == total
    r_obj.score = float(correct) / total if total > 0 else 0.0
    r_obj.message = "{}/{} correct".format(correct, total)
```

**Problem-specific validation (recompute answer from input):**
```python
def run_custom_checker(t_obj, r_obj):
    # Parse input
    with open(t_obj.testcase_input_path) as f:
        data = f.read().split()
    it = iter(data)
    n = int(next(it))
    arr = [int(next(it)) for _ in range(n)]

    # Read contestant output
    with open(t_obj.testcase_output_path) as f:
        output = f.read().strip()

    # Compute expected answer independently
    expected_answer = compute_your_answer(arr)

    # Compare
    if output == str(expected_answer):
        r_obj.result = True
        r_obj.score = 1.0
        r_obj.message = "Success"
    else:
        r_obj.result = False
        r_obj.score = 0.0
        r_obj.message = "Expected {}, got {}".format(expected_answer, output)
```

### Rules for checker.py

1. **Always define `run_custom_checker(t_obj, r_obj)`** - this is the entry point HackerRank calls.

2. **CRITICAL: NEVER USE F-STRINGS (`f"..."`)! MUST BE PYTHON 2.7 & 3 DUAL-COMPATIBLE:**
   - HackerRank custom checkers often execute under **Python 2.7** by default (the script is saved and run as `Solution.py`).
   - Python 2 cannot parse f-strings (`f"..."`) and will immediately fail at load time with:
     ```
     Custom Checker Error Message
       File "Solution.py", line 48
         r_obj.message = f"..."
                          ^
     SyntaxError: invalid syntax
     ```
   - **Always use `str.format()` or `%` formatting** (e.g. `"Test case {}: expected {}, got {}".format(idx, exp, val)`). Never write `f"..."`.
   - **Always use `float(...)` for division**: `r_obj.score = float(passed) / total if total > 0 else 0.0`. In Python 2, `passed / total` does integer floor division (e.g., `5 / 10 == 0`).

3. **The checker stays out of the ZIP.** The generator only validates that this file exists and defines the entry point; it never copies it into the archive. The user attaches it separately through the contest's custom-checker setting, so nothing here depends on the checker travelling with the test data.

4. **Recompute the answer from input** when possible. Don't rely on `testcase_expected_output_path` alone - the checker should be self-contained.

5. **Handle edge cases gracefully** - wrap logic in try/except and set `r_obj.result = False` with a clear error message on failure.

6. **Never print to stdout** in the checker. Use `r_obj.message` for communication.

7. **Set meaningful messages** - the contestant sees `r_obj.message`. Use it to explain why the answer was wrong (e.g., "Wrong answer at line 3", "Route is not shortest").

8. **Partial scoring** - set `r_obj.score` between 0.0 and 1.0 based on how much of the answer is correct. For many problems, binary (0.0 or 1.0) is fine. Always use `float(...)` so Python 2 computes a valid float.

### Rules for spec.py

1. **Exact variables**: Declare ONLY variables solution.cpp reads via `cin`/`scanf`. Do NOT add extra variables.

2. **Exact order**: `spec.input(...)` must match the order solution.cpp reads. Example:
   ```cpp
   cin >> n;        // First
   cin >> m;        // Second
   cin >> k;        // Third
   ```
   Must be: `spec.input(n, m, k)`

3. **Line grouping**: If solution reads multiple values on one line with `cin >> a >> b`, use `Line(a, b)`. If each value is on its own line, use separate variables.

4. **Linked counts**: Array/string size must reference the variable that defines it:
   ```python
   n = Integer(name="n", min_value=1, max_value=100000)
   a = Array(name="a", size=n, min_value=1, max_value=10**9)
   ```

5. **CRITICAL: Exact Length vs Variable Length (String & Array)**:
   - When a problem specifies a string or array length that **varies** (e.g. *"the length of the string does not exceed 1000"* or *"1 <= |s| <= 1000"* without a separate count variable):
     - **NEVER use `length=1000` or `size=1000`!** Passing `length=1000` forces every test case to be **strictly 1000 characters long**. Any shorter string (e.g., `"{a, b, c}"`, length 9) will FAIL validation and be dropped, and the generator will replace all your custom test cases with random gibberish filler!
     - **ALWAYS use `min_length` and `max_length`** (or `min_size` and `max_size`):
       ```python
       line = String(name="line", min_length=2, max_length=1000, alphabet="abcdefghijklmnopqrstuvwxyz, {}")
       arr = Array(name="arr", min_size=1, max_size=1000, min_value=1, max_value=10**9)
       ```
   - Use `length=N` or `size=N` **ONLY** when the length is bound to an exact variable $N$ read from input.

6. **Multi-test format**: If solution reads `t` (test count) then loops, wrap per-test variables in `Blocks(...)`:
   ```python
   t = Integer(name="t", min_value=1, max_value=100)
   n = Integer(name="n", min_value=1, max_value=100000)
   a = Array(name="a", size=n, min_value=1, max_value=10**9)
   spec.input(t, Blocks(n, a))
   ```
   
   **IMPORTANT**: Custom cases for multi-test problems MUST use `"__blocks__"` (double underscores) as the key:
   ```python
   def my_custom_case(rng):
       return {
           "t": 3,
           "__blocks__": [  # NOT "blocks" - must be "__blocks__"
               {"n": 4, "a": [1, 2, 3, 4]},
               {"n": 3, "a": [5, 6, 7]},
               {"n": 2, "a": [8, 9]},
           ],
       }
   ```

6. **Constraints**: min/max MUST match the problem's constraint ranges exactly. Extract from problem statement comments in solution.cpp:
   ```
   // 1 ≤ n ≤ 100        → min_value=1, max_value=100
   // 1 ≤ k_i ≤ 10^9     → min_value=1, max_value=10**9
   // -10^6 ≤ x ≤ 10^6   → min_value=-10**6, max_value=10**6
   ```

7. **Every hard-coded value must sit inside its declared bounds** - this is the
   single most common reason a custom case is thrown away. The generator
   validates each case against `min_value`/`max_value` and DROPS anything that
   fails, so an out-of-range literal silently costs you that test case.

   ```python
   # WRONG: a has max_value=10**9, so 10**9+1 is rejected and the case is dropped
   arr.append(10**9 + 1)

   # RIGHT: derive values from the declared bound, never exceed it
   HI = 10**9
   arr.append(HI - 1)
   arr.append(HI)          # HI-1 + HI == 2*HI - 1, so target must be that
   ```

   Rules that prevent every out-of-range value:
   - `max_value` is **inclusive**. `max_value + 1` is always invalid.
   - A sum can only reach `2 * max_value`. If you need a target close to the
     ceiling, size it from the two values you actually wrote.
   - Never write `10**9 + 1`, `100001` for `max_value=100000`, `n + 1` when `n`
     is already at `max_value`, or `i - 1` when `i` starts at the minimum.
   - Prefer named constants (`HI = 10**9`) and build values from them so the
     relationship between the literals and the bounds is obvious.
   - Negative minimums are equally binding: `-10**9 - 1` is invalid.
   - Any value you compute (`i + j`, `len(arr)`, `sum(...)`) must be checked
     against the variable's own `[min_value, max_value]` before you return it.

8. **Variable names**: Use the SAME variable names as in the problem statement (e.g., `n`, `k`, `a`). This ensures clarity.

9. **Test case quality**: Every test case must serve a purpose. AVOID:
   - **Duplicates**: No two test cases should have identical input parameters
   - **Redundant patterns**: Don't use `all_equal()` + `duplicates()` together (both test same scenario)
   - **Useless random**: Multiple `random_case()` produce similar random inputs with no specific purpose
   - **Generic patterns**: `increasing()` and `decreasing()` rarely test meaningful edge cases

   INSTEAD, use problem-specific custom cases:
   - Boundary: min/max constraints
   - Edge cases: exact budget, empty result, full result
   - Pattern traps: greedy fails, all same values, all different values
   - Stress: max constraint with meaningful variation

10. **testcases count**: Set to 10 test cases total. Use custom cases for specific scenarios, not generic strategies.

### TLE Considerations

**Step 1: Detect vulnerability from solution code**

Read the solution.cpp and identify which data structures / algorithms are used. Then generate the matching TLE custom case.

#### 1.1 Hash containers (`unordered_map` / `unordered_set`)

**Trigger:** Solution uses `unordered_map`, `unordered_set`, `unordered_multimap`, or `unordered_multiset`.

**Why it TLEs:** These use hash tables. With a bad hash function or adversarial input, all keys collide into one bucket, turning O(1) into O(n) per operation.

**How to build the attack:**
- After `reserve(2*n)` with `max_load_factor(0.7)`, bucket_count = next power of 2 ≥ `ceil(2n / 0.7)`.
- For n=200000: bucket_count = 2^20 = 1048576.
- `std::hash<int>` is identity. Bucket index = `key & (bucket_count - 1)`.
- All multiples of 1048576 land in bucket 0. Within [1, 10^9], we get 953 unique values.
- Cycle through these 953 values to fill n elements → chain length 953 → O(n × 953) ≈ 2×10^8 → TLE at 1s.

```python
def case_tle_hash(rng):
    """All values hash to same bucket in unordered_map."""
    N_val = 200000
    BUCKET_SIZE = 1048576  # 2^20
    pool = [BUCKET_SIZE * (i + 1) for i in range(953)]
    k = [pool[i % 953] for i in range(N_val)]
    return {"n": N_val, "k": k}
```

#### 1.2 Ordered containers (`map` / `set`)

**Trigger:** Solution uses `map`, `set`, `multimap`, or `multiset` (red-black tree based).

**Why it TLEs:** These are O(log n) per operation, but with extreme key distributions the tree becomes degenerate or cache-unfriendly.

**How to build the attack:**
- Use max constraint values to maximize tree height.
- Alternating min/max values cause excessive rebalancing.

```python
def case_tle_ordered(rng):
    """Maximize tree operations with alternating extremes."""
    N_val = 200000
    a = []
    lo, hi = 1, 10**9
    for i in range(N_val):
        a.append(lo if i % 2 == 0 else hi)
    return {"n": N_val, "a": a}
```

#### 1.3 Nested loops O(n²)

**Trigger:** Solution has `for(i) { for(j) }` or `for(i) { while(j) }` where both iterate up to n.

**Why it TLEs:** n² = (2×10^5)² = 4×10^10, far beyond 1s limit.

**How to build the attack:**
- Set n to maximum constraint.
- Use values that force the inner loop to run fully (e.g., sorted descending when looking for ascending pairs).

```python
def case_tle_nested(rng):
    """Force full inner loop iterations."""
    N_val = 200000
    # Reverse sorted: every pair triggers inner scan
    a = list(range(N_val, 0, -1))
    return {"n": N_val, "a": a}
```

#### 1.4 Brute force subsets / permutations

**Trigger:** Solution uses bitmask enumeration `for(mask)`, `next_permutation`, or recursive backtracking over all subsets.

**Why it TLEs:** 2^n or n! grows exponentially. Even n=20 gives 2^20 ≈ 10^6, n=25 gives 3×10^7.

**How to build the attack:**
- Use the maximum n where 2^n or n! exceeds the operation budget.
- For 1s limit (~2×10^8 ops): n=27 for subsets (2^27 = 1.3×10^8), n=12 for permutations (12! = 4.8×10^8).

```python
def case_tle_bruteforce(rng):
    """Maximize subset/permutation enumeration."""
    N_val = 27  # 2^27 ≈ 1.3×10^8
    a = [rng.randint(1, 10**9) for _ in range(N_val)]
    return {"n": N_val, "a": a}
```

#### 1.5 Sorting O(n²) (bubble / selection sort)

**Trigger:** Solution implements bubble sort, selection sort, or insertion sort manually.

**Why it TLEs:** These are O(n²) even on random input. n=200000 → 4×10^10 comparisons.

**How to build the attack:**
- Nearly sorted input is worst for bubble sort (many swaps needed).
- Reverse sorted is worst for selection/insertion sort.

```python
def case_tle_sort(rng):
    """Worst case for O(n²) sorting algorithms."""
    N_val = 200000
    # Reverse sorted: maximum comparisons and swaps
    a = list(range(N_val, 0, -1))
    return {"n": N_val, "a": a}
```

#### 1.6 Graph O(V²) or O(V×E)

**Trigger:** Solution uses adjacency matrix (`g[i][j]`) or visits all edges repeatedly.

**Why it TLEs:** V=200000 with adjacency matrix → 4×10^10 memory accesses.

**How to build the attack:**
- Dense graph with max vertices and edges.
- Chain graph for DFS stack overflow (though not strictly TLE).

```python
def case_tle_graph(rng):
    """Dense graph maximizing edge iterations."""
    N_val = 2000
    # Complete graph: N*(N-1)/2 edges = ~2×10^6
    edges = []
    for i in range(1, N_val + 1):
        for j in range(i + 1, N_val + 1):
            edges.append((i, j))
    M_val = len(edges)
    return {"n": N_val, "m": M_val, "edges": edges}
```

#### 1.7 String matching O(n×m)

**Trigger:** Solution uses nested loops over two strings (naive pattern matching).

**Why it TLEs:** n=m=200000 → 4×10^10 character comparisons.

**How to build the attack:**
- Worst case: pattern with repeated prefix causes maximum backtracking.
- Example: text="aaaa...a", pattern="aaa...ab" (b only at end).

```python
def case_tle_string(rng):
    """Worst case for naive string matching."""
    N_val = 200000
    # All same character: forces full scan at each position
    s = "a" * N_val
    # Pattern: all 'a' except last char 'b' — no match until very end
    p = "a" * (N_val - 1) + "b"
    return {"n": N_val, "s": s, "m": len(p), "p": p}
```

#### 1.8 DP with large state

**Trigger:** Solution uses 2D DP table `dp[n][n]` or `dp[n][W]` where both dimensions scale with input.

**Why it TLEs:** dp[200000][200000] = 4×10^10 entries.

**How to build the attack:**
- Maximize both dimensions of the DP table.
- Use values that force full table computation.

```python
def case_tle_dp(rng):
    """Maximize DP table size."""
    N_val = 5000
    W_val = 10**7
    w = [rng.randint(1, W_val) for _ in range(N_val)]
    v = [rng.randint(1, 10**9) for _ in range(N_val)]
    return {"n": N_val, "W": W_val, "w": w, "v": v}
```

#### 1.9 Priority queue / heap with many operations

**Trigger:** Solution pushes/pops from `priority_queue` or `heap` O(n) times with O(log n) each, but constant factors are high.

**Why it TLEs:** With n=200000 and repeated push/pop, cache misses degrade performance.

**How to build the attack:**
- Alternate between push and pop to maximize heap operations.
- Use adversarial ordering that causes maximum heapify.

```python
def case_tle_heap(rng):
    """Maximize priority queue operations."""
    N_val = 200000
    # Alternating values force constant heapify
    a = [(i if i % 2 == 0 else -i) for i in range(1, N_val + 1)]
    return {"n": N_val, "a": a}
```

#### 1.10 Recursion without memoization

**Trigger:** Solution has recursive calls with overlapping subproblems but no memoization table.

**Why it TLEs:** Exponential call stack. fib(40) ≈ 10^8 calls.

**How to build the attack:**
- Use the maximum n that causes exponential blowup.
- For fib-like recursion: n=40-45 for 1s limit.

```python
def case_tle_recursion(rng):
    """Maximize recursive call count."""
    N_val = 40  # Fibonacci(40) ≈ 10^8 calls
    return {"n": N_val}
```

**Step 2: Calculate TLE operations based on time limit**

```
Time Limit    Target Operations
≤ 0.5s       ~4×10^8
1.0s         ~2×10^8
2.0s         ~1×10^8
```

Use this to calibrate n, array sizes, and pool sizes in your custom TLE cases.

**Step 3: Skip TLE if not needed**

If the solution uses only O(n) or O(n log n) algorithms with efficient data structures (`map`, `set`, `sort`, `priority_queue`), no custom TLE case is needed. Do NOT add one.

**Key rules for ALL TLE cases:**
- Values must fit within the constraint range from the problem statement
- Array sizes should be at or near maximum constraint
- The custom case must be a valid input (not garbage)
- Include a comment explaining the attack vector

### Sample Test Cases (REQUIRED)

Provide at least 3 samples in `spec.py` using `spec.add_sample(...)`:
- Pass `spec.add_sample(sample_in, sample_out)` **ONLY** for official examples given in the problem statement / screenshot (the generator verifies `solution.cpp` against `sample_out`).
- Pass **input-only** `spec.add_sample(sample_in)` for extra hand-crafted samples (the generator computes their exact outputs automatically by running `solution.cpp`). Never guess outputs for hand-crafted samples.

If you also list sample test cases after the code blocks, follow this format (outputs are optional for hand-crafted extra cases):
```
Sample Test Case N:
Input:
<exact input text>

Output (only if taken from official statement):
<exact output text>
```

**Size rules:**
- N between 5 and 20 for array/string inputs
- Values between 1 and 100 (easy to verify by hand)
- Do NOT use N=1 or N=100000

**Choose samples that show:**
1. **Easy case**: Small input, trivial to verify (e.g., N=5, all distinct)
2. **Edge/tie case**: Tests tie-breaking or boundary condition
3. **Pattern case**: All same or repeated distribution

## Output Format

Return ONLY:
1. One Python code block containing spec.py
2. One Python code block containing checker.py
3. The 2-3 sample test cases

Do NOT include explanations or commentary.

## Pre-Flight Checklist (run before you output anything)

Walk every value in every custom case and confirm it against the variable's own
`[min_value, max_value]`. A single violation makes the generator drop that whole
test case, so this check decides how much of your suite survives.

For each custom case, confirm:
- [ ] Every scalar is within `[min_value, max_value]`, inclusive.
- [ ] Every array/matrix element is within its variable's value range.
- [ ] `len(arr)` equals the declared size variable, and the size itself is legal.
- [ ] No literal is `max_value + 1` or `min_value - 1`; derived values (`a + b`,
      `i + 1`, `-x`) were checked after computing them.
- [ ] Sums and targets match the values actually written, not the ones you
      intended (recompute the pair by hand).
- [ ] Multi-test cases use `"__blocks__"`, and `"t"` equals `len(blocks)`.
- [ ] No two custom cases produce identical rendered input.
- [ ] `spec.input(...)` order matches the `cin`/`scanf` order in solution.cpp.
- [ ] Inter-variable & relational constraints (e.g., `a != b`, `n % 2 == 0`, `a <= n`,
      graph connectivity, tree acyclicity) are strictly satisfied in all custom cases.
- [ ] Variable-length strings/arrays: If string length or array size has an upper bound without
      a count variable (e.g. 'length does not exceed 1000'), confirm you used
      `min_length=..., max_length=...` (or `min_size=..., max_size=...`), **NOT** `length=1000`.
- [ ] `spec.py` includes at least 3 `spec.add_sample(...)` calls
      so the framework does not auto-generate illegal fallback samples from raw scalar bounds:
      pass `(sample_in, sample_out)` **ONLY** for official examples from the problem statement,
      and input-only `spec.add_sample(sample_in)` for extra hand-crafted samples (never guess outputs).
- [ ] `checker.py` contains **ZERO f-strings (`f"..."`)** — uses `str.format(...)` or `%`
      so it never crashes with `SyntaxError` on HackerRank's Python 2.7 runner.
- [ ] `checker.py` uses `float(...)` for division when setting `r_obj.score`.

If any value cannot be made legal, change the value - never widen the declared
bound to fit a literal.

## Framework Features

- **Deduplication**: The framework automatically removes duplicate test cases. You don't need to worry about producing identical inputs - they will be filtered out.
- **Validation with retries**: A case that violates the declared bounds is
  regenerated a few times and then dropped with a warning; the remaining count
  is filled by the random filler. Valid specs never lose a test case.
- **Auto-filling**: If you define fewer custom cases than `testcases` count, the framework fills the rest with random valid inputs.
