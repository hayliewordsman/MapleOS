"""No real accounts or services. Check privileged arguments and refusal paths."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import remote_admin as admin
import software

ACCOUNT = SimpleNamespace(pw_uid=42017, pw_gid=42018, pw_name="tester", pw_dir="/home/tester")
DEFAULT = ["1280x720", 100, 2048, False]


class Policy(unittest.TestCase):
    @patch("software.subprocess.run")
    def test_host_power(self, run):
        with patch.dict("os.environ", MAPL_REMOTE_SESSION="0"):
            for action, method in (("restart", "Reboot"), ("poweroff", "PowerOff")):
                software.work(action, "")
                cmd = run.call_args.args[0]
                self.assertEqual(cmd[-4:], ["org.freedesktop.login1.Manager", method, "b", "true"])
            run.reset_mock()
            with self.assertRaises(ValueError):
                software.work("poweroff", "force")
        with patch.dict("os.environ", MAPL_REMOTE_SESSION="1"):
            for action in ("restart", "poweroff"):
                with self.assertRaises(PermissionError):
                    software.work(action, "")
        run.assert_not_called()

    def test_bounds(self):
        args = admin.launch_args(ACCOUNT, *DEFAULT)
        self.assertIn("--property=MemoryMax=2048M", args)
        self.assertIn("--property=CPUQuota=100%", args)
        self.assertIn("--property=RuntimeDirectoryMode=0700", args)
        self.assertIn("--property=NoNewPrivileges=yes", args)
        self.assertIn("--uid=42017", args)
        self.assertEqual(args[-1], "viewer")
        for index, value in enumerate(["--size", True, 0, 1]):
            invalid = list(DEFAULT)
            invalid[index] = value
            with self.assertRaises(ValueError):
                admin.launch_args(ACCOUNT, *invalid)

    @patch.object(admin, "command")
    @patch.object(admin, "units")
    @patch.object(admin, "local_users", return_value={"tester": ACCOUNT})
    @patch.object(admin, "administrator", return_value=False)
    def test_lifecycle(self, wheel, accounts, units, command):
        units.return_value = {1234, 4321, 1001}
        with self.assertRaisesRegex(ValueError, "Three desktops"):
            admin.change("start", "tester", DEFAULT)
        units.return_value = set()
        wheel.return_value = True
        with self.assertRaisesRegex(ValueError, "standard account"):
            admin.change("start", "tester", DEFAULT)
        wheel.return_value = False
        for operation, name in (("start", "root"), ("create", "-o"), ("stop", "tester"), ("reboot", "tester")):
            with self.assertRaises(ValueError):
                admin.change(operation, name, [])
        command.assert_not_called()
        units.return_value = {42017}
        admin.change("stop", "tester", [])
        command.assert_called_once_with(admin.CONTROL, "stop", "mapl-remote-42017.service")

    @patch.object(admin.os.path, "lexists", return_value=False)
    @patch.object(admin.pwd, "getpwnam", side_effect=KeyError)
    @patch.object(admin, "command")
    def test_password_pipe(self, command, lookup, exists):
        for secret in ("short", "invalid:password", "two lines\nnext"):
            with self.assertRaises(ValueError):
                admin.change("create", "tester", [secret])
        command.assert_not_called()
        value = "mock test credential"
        admin.change("create", "tester", [value])
        for call in command.call_args_list:
            self.assertNotIn(value, repr(call.args))
        self.assertEqual(command.call_args.kwargs["data"], "tester:" + value + "\n")


if __name__ == "__main__":
    unittest.main()
