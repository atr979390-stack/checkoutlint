import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from checkoutlint import scan, git_paths

SCRIPT = Path(__file__).resolve().parents[1] / "checkoutlint.py"


def cli(*args, data=b""):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=data, capture_output=True)


class Rules(unittest.TestCase):
    def test_devices(self):
        for name in ["lpt1", "Com9.doc", "NUL .txt", "aux", "prn", "COM\u00b2"]:
            self.assertEqual(scan([name])[0].rule, "device-name")

    def test_safe(self):
        self.assertFalse(scan([".github/config", "auxiliary", "COM10.txt", "a", "a"]))

    def test_directories(self):
        self.assertEqual(scan(["App/x", "app/y", "app/z"]), [("name-collision", "app", "App")])

    def test_tree(self):
        self.assertEqual(scan(["app", "APP/x"])[0].rule, "file-directory")

    def test_normalization(self):
        self.assertEqual(scan(["\u00e9", "e\u0301"])[0].rule, "name-collision")

    def test_budget(self):
        self.assertFalse(scan(["\U0001f600"], 2))
        self.assertEqual(scan(["\U0001f600"], 1)[0].rule, "path-budget")

    def test_bytes(self):
        self.assertEqual(scan(["\u00e9"*128])[0].rule, "component-bytes")

    def test_invalid(self):
        for path in ["x?", "x:y", "a\\b", "a\nb"]:
            self.assertEqual(scan([path])[0].rule, "invalid-character")
        self.assertEqual(scan(["dir./x"])[0].rule, "trailing-dot-space")
        self.assertEqual(scan(["../x"])[0].rule, "invalid-path")

    def test_input(self):
        result = cli("--stdin0", "--json", data=b"\xff\0foo\nbar\0")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["paths"], 2)
        self.assertEqual(report["findings"][1]["rule"], "non-utf8")

    def test_empty(self):
        self.assertEqual(cli("--stdin0").returncode, 0)

    def test_missing_repo(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cli("--repo", str(Path(d)/"missing")).returncode, 2)

    def test_index_and_base(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*args):
                return subprocess.check_output(["git", "-C", d, *args]).decode().strip()
            git("init", "-q")
            (Path(d)/"sub").mkdir()
            (Path(d)/"longname").touch()
            git("add", "longname")
            tree = git("write-tree")
            self.assertEqual(git_paths(str(Path(d)/"sub")), ["longname"])
            args = ["--repo", d, "--base", tree, "--max-path", "3", "--json"]
            self.assertEqual(cli(*args).returncode, 0)
            (Path(d)/"second").touch()
            git("add", "second")
            self.assertEqual(json.loads(cli(*args).stdout)["findings"][0]["path"], "second")
            self.assertEqual(cli(*args, "--ref", tree).returncode, 0)
