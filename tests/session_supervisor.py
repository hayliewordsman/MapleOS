"""Test supervised startup without a real seat or a PAM conversation."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ATOMIC = ROOT / "image/atomic"


class Session(unittest.TestCase):
    def run_client(self, failures, *, connected=True):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            commands = {
                "swaymsg": """
                    if [ "$2" = exit ]; then echo logout >>events; exit 0; fi
                    test "$CONNECTED" = yes
                """,
                "python3": """
                    test "$1" = /usr/share/mapleos/session.py || exit 2
                    echo session >>events
                    test "$(wc -l <events)" -gt "$FAILURES"
                """,
                "sleep": "exit 0",
            }
            for name, script in commands.items():
                path = base / name
                path.write_text("#!/bin/sh\n" + script + "\n")
                path.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"],
                       FAILURES=str(failures), CONNECTED="yes" if connected else "no")
            subprocess.run(["sh", ATOMIC / "run-shell"], check=True, timeout=5,
                           cwd=base, env=env)
            return (base / "events").read_text().splitlines()

    def test_logout(self):
        self.assertEqual(self.run_client(0), ["session", "logout"])

    def test_single_fault(self):
        self.assertEqual(self.run_client(1), ["session", "session", "logout"])

    def test_repeated_fault(self):
        self.assertEqual(self.run_client(99), ["session"] * 3 + ["logout"])

    def test_compositor_exit(self):
        self.assertEqual(self.run_client(0, connected=False), ["logout"])

    def test_staged_entrypoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            staged = Path(tmp)
            subprocess.run(["sh", ATOMIC / "install.sh", staged], check=True)
            for command in ("start-session", "run-shell"):
                self.assertTrue(os.access(staged / command, os.X_OK))
                subprocess.run(["sh", "-n", staged / command], check=True)
            self.assertNotIn("SessionReview", (staged / "session.py").read_text())
            self.assertNotIn("[initial_session]", (ATOMIC / "greetd.toml").read_text())


if __name__ == "__main__":
    unittest.main()
