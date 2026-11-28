"""Runs the site gate (check.py) under unittest/pytest."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SiteGate(unittest.TestCase):
    def test_check_passes(self):
        proc = subprocess.run([sys.executable, "check.py"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
