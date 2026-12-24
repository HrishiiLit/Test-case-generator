"""Defects 5 & 6: sample test cases are unvalidated and failures are opaque."""

import random
import tempfile
import unittest
from pathlib import Path

from framework import Problem, Integer, Array, random_case
from framework.validators import validate_testcase

import generate_tests


VALID_SPEC = '''\
from framework import *

spec = Problem(name="TwoSum", testcases=3)
N = Integer(name="N", min_value=1, max_value=10)
Target = Integer(name="Target", min_value=1, max_value=100)
A = Array(name="A", size=N, min_value=1, max_value=50)
spec.input(N, Target, A)
spec.add_testcases(random_case())
'''

HIGH_RANGE_SPEC = '''\
from framework import *

spec = Problem(name="HighRange", testcases=3)
N = Integer(name="N", min_value=100, max_value=500)
A = Array(name="A", size=N, min_value=1000, max_value=100000)
spec.input(N, A)
spec.add_testcases(random_case())
'''

INVALID_SAMPLE_SPEC = HIGH_RANGE_SPEC + '''\
def _bad_sample(rng):
    return {"N": 999, "A": [1]}

spec._sample_minimum = _bad_sample
'''

CRASHING_SOLUTION = '''\
#include <iostream>
int main() { return 1; }
'''


def build_problem(tmp, spec_text, with_solution=False, solution_text=CRASHING_SOLUTION, checker_text=None):
    prob = Path(tmp) / "P1"
    prob.mkdir()
    (prob / "spec.py").write_text(spec_text, encoding="utf-8")
    if with_solution:
        (prob / "solution.cpp").write_text(solution_text, encoding="utf-8")
    if checker_text is not None:
        (prob / "checker.py").write_text(checker_text, encoding="utf-8")
    return prob


class SampleGenerationTest(unittest.TestCase):
    def test_samples_are_valid_and_complete(self):
        """Sample cases must satisfy the spec's own constraints and count."""
        spec = Problem(name="HighRange", testcases=3)
        n = Integer(name="N", min_value=100, max_value=500)
        a = Array(name="A", size=n, min_value=1000, max_value=100000)
        spec.input(n, a)
        spec.add_testcases(random_case())

        samples = spec.generate_sample_testcases(random.Random(1), count=3)

        self.assertEqual(len(samples), 3, f"got {len(samples)} samples")
        for index, values in enumerate(samples, 1):
            errors = validate_testcase(spec, values)
            self.assertEqual(
                errors, [], f"sample {index} violates the spec: {errors}"
            )

    def test_invalid_sample_is_dropped_not_written(self):
        """An invalid sample shape is dropped and the problem still completes."""
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, INVALID_SAMPLE_SPEC)

            with self.assertLogs(level="WARNING") as captured:
                generate_tests.process_problem(
                    prob, seed=12345, timeout=5, no_solve=True, keep=False
                )

            joined = "\n".join(captured.output)
            self.assertIn("dropping this sample shape", joined)
            self.assertIn("N=999 > max 500", joined)

            tc_dir = prob / "testcases"
            written = sorted(p.name for p in tc_dir.glob("sample_input*.txt"))
            self.assertEqual(
                len(written), 3, "the dropped sample is replaced by a valid one"
            )
            self.assertNotIn(
                "999\n1\n",
                [p.read_text(encoding="utf-8") for p in tc_dir.glob("sample_input*.txt")],
                "the invalid N=999 case must never reach disk",
            )

    def test_failed_solution_reports_the_sample(self):
        """A crashing solution must fail naming the sample, not a size check."""
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, VALID_SPEC, with_solution=True)

            with self.assertRaises(RuntimeError) as ctx:
                generate_tests.process_problem(
                    prob, seed=12345, timeout=5, no_solve=False, keep=False
                )

            message = str(ctx.exception)
            self.assertIn("solution failed", message)
            self.assertIn("sample", message.lower())

    def test_no_empty_output_file_is_written(self):
        """Sample failures must not leave an empty file behind for a later check."""
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, VALID_SPEC, with_solution=True)

            with self.assertRaises(RuntimeError):
                generate_tests.process_problem(
                    prob, seed=12345, timeout=5, no_solve=False, keep=False
                )

            outputs = list((prob / "testcases").glob("*.txt"))
            empty = [f.name for f in outputs if f.stat().st_size == 0]
            self.assertEqual(empty, [], f"empty files written: {empty}")

    def test_literal_sample_mismatch_fails_fast(self):
        """A hallucinated literal sample output that disagrees with solution.cpp must fail."""
        echo_solution = '''\
#include <iostream>
using namespace std;
int main() {
    int a, b;
    cin >> a >> b;
    cout << (a + b) << "\\n";
    return 0;
}
'''
        bad_literal_spec = '''\
from framework import *
spec = Problem(name="Add", testcases=2)
A = Integer(name="A", min_value=1, max_value=10)
B = Integer(name="B", min_value=1, max_value=10)
spec.input(Line(A, B))
spec.add_testcases(random_case())
spec.add_sample("2 3", "999")
'''
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, bad_literal_spec, with_solution=True, solution_text=echo_solution)
            with self.assertRaises(RuntimeError) as ctx:
                generate_tests.process_problem(
                    prob, seed=12345, timeout=5, no_solve=False, keep=False
                )
            msg = str(ctx.exception)
            self.assertIn("mismatch", msg.lower())
            self.assertIn("999", msg)
            self.assertIn("5", msg)
            self.assertFalse((prob / "testcases" / "sample_output1.txt").exists())
            self.assertFalse((prob / "P1.zip").exists())

    def test_literal_sample_matching_passes(self):
        """Matching literal sample output (modulo trailing whitespace) succeeds."""
        echo_solution = '''\
#include <iostream>
using namespace std;
int main() {
    int a, b;
    cin >> a >> b;
    cout << (a + b) << "\\n";
    return 0;
}
'''
        good_literal_spec = '''\
from framework import *
spec = Problem(name="Add", testcases=2)
A = Integer(name="A", min_value=1, max_value=10)
B = Integer(name="B", min_value=1, max_value=10)
spec.input(Line(A, B))
spec.add_testcases(random_case())
spec.add_sample("2 3", "5  ")
'''
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, good_literal_spec, with_solution=True, solution_text=echo_solution)
            summary = generate_tests.process_problem(
                prob, seed=12345, timeout=5, no_solve=False, keep=False
            )
            self.assertEqual(summary["samples"], 3)
            self.assertEqual((prob / "testcases" / "sample_output1.txt").read_text().strip(), "5")
            self.assertTrue((prob / "P1.zip").exists())

    def test_literal_sample_custom_checker_accepts_alternate_valid_output(self):
        """When checker.py accepts solution.cpp output for a multi-answer problem, it passes."""
        sol_code = '''\
#include <iostream>
using namespace std;
int main() {
    int n;
    cin >> n;
    cout << "2 1\\n";
    return 0;
}
'''
        spec_code = '''\
from framework import *
spec = Problem(name="Perm", testcases=1)
N = Integer(name="N", min_value=2, max_value=5)
spec.input(N)
spec.add_testcases(minimum())
spec.add_sample("2", "1 2")
'''
        checker_code = '''\
def run_custom_checker(t_obj, r_obj):
    with open(t_obj.testcase_output_path) as f:
        tokens = sorted(f.read().split())
    r_obj.result = (tokens == ["1", "2"])
    r_obj.score = 1.0 if r_obj.result else 0.0
    r_obj.message = "OK" if r_obj.result else "Bad perm"
'''
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(
                tmp, spec_code, with_solution=True, solution_text=sol_code, checker_text=checker_code
            )
            summary = generate_tests.process_problem(
                prob, seed=12345, timeout=5, no_solve=False, keep=False
            )
            self.assertEqual(summary["samples"], 3)
            self.assertEqual((prob / "testcases" / "sample_output1.txt").read_text().strip(), "2 1")

    def test_literal_sample_custom_checker_rejection_fails(self):
        """When checker.py rejects solution.cpp output vs sample output, generation fails."""
        sol_code = '''\
#include <iostream>
using namespace std;
int main() {
    int n;
    cin >> n;
    cout << "9 9\\n";
    return 0;
}
'''
        spec_code = '''\
from framework import *
spec = Problem(name="Perm", testcases=1)
N = Integer(name="N", min_value=2, max_value=5)
spec.input(N)
spec.add_testcases(minimum())
spec.add_sample("2", "1 2")
'''
        checker_code = '''\
def run_custom_checker(t_obj, r_obj):
    r_obj.result = False
    r_obj.score = 0.0
    r_obj.message = "Invalid permutation"
'''
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(
                tmp, spec_code, with_solution=True, solution_text=sol_code, checker_text=checker_code
            )
            with self.assertRaises(RuntimeError) as ctx:
                generate_tests.process_problem(
                    prob, seed=12345, timeout=5, no_solve=False, keep=False
                )
            msg = str(ctx.exception)
            self.assertIn("Invalid permutation", msg)
            self.assertIn("mismatch", msg.lower())

    def test_input_only_literal_samples_auto_solved_by_solution(self):
        """Input-only spec.add_sample(sample_in) computes output via solution.cpp."""
        echo_solution = '''\
#include <iostream>
using namespace std;
int main() {
    int a, b;
    cin >> a >> b;
    cout << (a + b) << "\\n";
    return 0;
}
'''
        mixed_samples_spec = '''\
from framework import *
spec = Problem(name="Add", testcases=2)
A = Integer(name="A", min_value=1, max_value=10)
B = Integer(name="B", min_value=1, max_value=10)
spec.input(Line(A, B))
spec.add_testcases(random_case())
spec.add_sample("2 3", "5")
spec.add_sample("7 8")
spec.add_sample("1 9", output_text=None)
'''
        with tempfile.TemporaryDirectory() as tmp:
            prob = build_problem(tmp, mixed_samples_spec, with_solution=True, solution_text=echo_solution)
            summary = generate_tests.process_problem(
                prob, seed=12345, timeout=5, no_solve=False, keep=False
            )
            self.assertEqual(summary["samples"], 3)
            tc_dir = prob / "testcases"
            self.assertEqual((tc_dir / "sample_output1.txt").read_text().strip(), "5")
            self.assertEqual((tc_dir / "sample_output2.txt").read_text().strip(), "15")
            self.assertEqual((tc_dir / "sample_output3.txt").read_text().strip(), "10")
            self.assertTrue((prob / "P1.zip").exists())

    def test_add_sample_invalid_arguments_raise(self):
        """Invalid arguments to Problem.add_sample raise ValueError."""
        spec = Problem(name="InvalidSample", testcases=1)
        with self.assertRaises(ValueError):
            spec.add_sample(123)
        with self.assertRaises(ValueError):
            spec.add_sample(lambda rng: {}, "unexpected")


if __name__ == "__main__":
    unittest.main()
