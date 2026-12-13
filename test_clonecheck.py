import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from clonecheck import scan


class Rules(unittest.TestCase):
    def test_safe(self):
        self.assertEqual(scan(["docs/README.md", "auxiliary", "com10", "src/readme.md"]), [])

    def test_directory_once(self):
        self.assertEqual(scan(["Src/a", "src/b", "src/c"]), [
            {"path": "src", "rule": "name collision", "other": "Src"}])

    def test_unicode(self):
        self.assertEqual(scan(["café", "cafe\u0301"])[0]["rule"], "name collision")

    def test_file_directory(self):
        self.assertEqual(scan(["Docs", "docs/a"])[0]["rule"], "file/directory conflict")

    def test_devices(self):
        self.assertEqual(len(scan(["AUX.txt", "Lpt²", "con .log", "dir/COM1.tar.gz"])), 4)

    def test_odd_names(self):
        self.assertEqual(len(scan(["a.", "b ", "c:d", "e\nf", "x\udcff"])), 5)


class Command(unittest.TestCase):
    def test_index_and_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sub = root / "sub"
            sub.mkdir()
            script = Path(__file__).with_name("clonecheck.py").resolve()

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root).strip().decode()

            def run(*args):
                return subprocess.run([sys.executable, str(script), "--json", *args],
                                      cwd=sub, text=True, capture_output=True)

            self.assertEqual(run().returncode, 2)
            git("init", "-q")
            (root / "ok").touch()
            git("add", "ok")
            tree = git("write-tree")
            (root / "aux.md").touch()
            self.assertEqual(run().returncode, 0)
            git("add", "aux.md")
            result = run()
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["findings"][0]["path"], "aux.md")
            self.assertEqual(run("--ref", tree).returncode, 0)
            self.assertEqual(run("--ref", "missing").returncode, 2)
