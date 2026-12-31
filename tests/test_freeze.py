import contextlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.freeze import build_environment


class CacheTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd()))
        self.enterContext(contextlib.chdir(folder))
        self.enterContext(patch.dict(os.environ, {}, clear=True))

    def test_default(self):
        env = build_environment()
        self.assertEqual(Path(env["PYINSTALLER_CONFIG_DIR"]), Path.cwd()/".build-cache/pyinstaller")
        for key in ("TEMP", "TMP", "TMPDIR", "PYINSTALLER_CONFIG_DIR"):
            self.assertTrue(Path(env[key]).is_dir())
            self.assertTrue(Path(env[key]).is_relative_to(Path.cwd()))

    def test_override(self):
        for value in ("local", str(Path.cwd()/"custom")):
            os.environ["PYINSTALLER_CONFIG_DIR"] = value
            self.assertEqual(Path(build_environment()["PYINSTALLER_CONFIG_DIR"]), Path.cwd()/value)

    def test_escape(self):
        for value in ("../other", str(Path.cwd().parent)):
            os.environ["PYINSTALLER_CONFIG_DIR"] = value
            with self.assertRaises(SystemExit):
                build_environment()

    @unittest.skipIf(os.name == "nt", "symlink creation may require privileges")
    def test_link(self):
        Path(".build-cache").symlink_to(Path.cwd().parent)
        with self.assertRaises(SystemExit):
            build_environment()
