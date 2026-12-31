import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run(*args):
    done = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    return done.returncode, done.stdout


class Checks(unittest.TestCase):
    def test_selftests(self):
        for name in ("check_trailing_zeros.py", "check_dup_consts.py"):
            self.assertEqual(run(name, "--selftest")[0], 0, name)

    def test_example_sheet(self):
        code, out = run("check_trailing_zeros.py", "examples/sheet.tex")
        self.assertEqual(code, 1)
        self.assertIn("trailing zeros: 2", out)

    def test_seeds(self):
        code, out = run("check_seeds.py", "--seeds", *map(str, range(1, 13)), "--", sys.executable, "examples/generator.py", "--seed", "{seed}")
        self.assertEqual(code, 1)
        self.assertIn("not a whole number", out)
        self.assertIn(": ok", out)


if __name__ == "__main__":
    unittest.main()
