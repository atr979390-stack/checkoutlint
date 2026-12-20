"""Integration checks for the distribution and automation interfaces."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from checkoutlint import scan, VERSION


class Integration(unittest.TestCase):
    def run_cli(self, *args, data=b""):
        return subprocess.run([sys.executable, "checkoutlint.py", *args],
                              input=data, capture_output=True)

    def test_version(self):
        self.assertIn(f'version = "{VERSION}"', Path("pyproject.toml").read_text())
        self.assertEqual(self.run_cli("--version").stdout.decode().strip(), VERSION)

    def test_workflow_escape(self):
        result = self.run_cli("--stdin0", "--github", data=b"bad%0A\n::warning::x?\0")
        self.assertEqual(result.returncode, 1)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn(b"%250A", lines[0])
        self.assertTrue(lines[0].startswith(b"::error "))

    def test_annotation_limit(self):
        data = b"\0".join(f"a?{i}".encode() for i in range(14))
        result = self.run_cli("--stdin0", "--github", data=data)
        self.assertEqual(result.stdout.count(b"::error "), 10)
        self.assertIn(b"14 findings", result.stdout)

    def test_baseline_errors(self):
        self.assertEqual(self.run_cli("--base=--help").returncode, 2)

    def test_demo_contract(self):
        result = self.run_cli("--demo", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(json.loads(result.stdout)["findings"]), 6)

    def test_shared_directory(self):
        items = ["aux/X", "aux/x", "aux/sub/Y", "aux/sub/y"]
        self.assertEqual(scan(items), scan(reversed(items)))
        self.assertEqual([i.rule for i in scan(items)],
                         ["device-name", "name-collision", "name-collision"])

    def test_incompatible_formats(self):
        self.assertEqual(self.run_cli("--github", "--json").returncode, 2)
