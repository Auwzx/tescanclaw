"""Offline tests for installer path selection and preservation of existing settings."""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tescanclaw as tc


class SetupTest(unittest.TestCase):
    def setUp(self):
        tc.RUN.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=tc.RUN, prefix="新 用户 ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.config = self.home / "config.toml"
        self.target = self.home / "skills" / "tescanclaw"

    def install(self, replace=False):
        with contextlib.redirect_stdout(io.StringIO()):
            tc.install_codex(self.home, self.target, replace)

    def test_clean(self):
        self.install()
        self.assertEqual(tc.skill_files(self.target), tc.skill_files(tc.SKILL))
        self.assertEqual(self.config.read_bytes(), tc.SERVER.read_bytes())

    def test_existing_config_preserved_and_repeat_is_noop(self):
        old = b'# keep me\r\n[mcp_servers.other]\r\ncommand = "tool"\r\n'
        self.config.write_bytes(old)
        self.install()
        result = self.config.read_bytes()
        self.assertTrue(result.startswith(old))
        self.assertEqual(tomllib.loads(result.decode())["mcp_servers"]["klayoutclaw"]["url"],
                         "http://127.0.0.1:8765/mcp")
        self.install()
        self.assertEqual(result, self.config.read_bytes())
        self.assertEqual([p.read_bytes() for p in self.home.glob("*.bak")], [old])

    def test_conflict_and_malformed_toml_never_rewritten(self):
        for data in [b"[invalid", b'[mcp_servers.klayoutclaw]\ncommand="other"',
                     tc.SERVER.read_bytes() + b"\nenabled=false"]:
            self.config.write_bytes(data)
            with self.assertRaises(ValueError):
                self.install()
            self.assertEqual(data, self.config.read_bytes())
            self.assertFalse(self.target.exists())

    def test_existing_skill_requires_opt_in_and_backup(self):
        self.target.mkdir(parents=True)
        (self.target / "SKILL.md").write_bytes(b"custom")
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(self.config.exists())
        self.install(replace=True)
        self.assertEqual(tc.skill_files(self.target), tc.skill_files(tc.SKILL))
        self.assertEqual([p.read_bytes() for p in self.home.glob("tescanclaw-backups/*/SKILL.md")],
                         [b"custom"])

    def test_isolation(self):
        with patch.dict(os.environ, KLAYOUT_MCP_BIND="0.0.0.0", KLAYOUT_HOME="existing",
                        PYTHONPATH="external", KLAYOUT_PATH="external"):
            env = tc.environment()
            self.assertEqual(env["KLAYOUT_MCP_BIND"], "127.0.0.1")
            self.assertEqual(Path(env["KLAYOUT_HOME"]), tc.PROFILE)
            self.assertNotIn("PYTHONPATH", env)
            self.assertNotIn("KLAYOUT_PATH", env)
            self.assertEqual(os.environ["KLAYOUT_HOME"], "existing")


if __name__ == "__main__":
    unittest.main()
