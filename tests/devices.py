"""Exercise device controls without touching the test host's hardware."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import devices

responses = {
    ("nmcli", "radio", "wifi"): "enabled",
    ("nmcli", "-t", "-f", "TYPE,STATE", "device"): "wifi:disconnected\nethernet:connected",
    ("bluetoothctl", "show"): "Controller\n Powered: no",
    ("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"): "Volume: 0.43 [MUTED]",
    ("brightnessctl", "-c", "backlight", "get"): "170",
    ("brightnessctl", "-c", "backlight", "max"): "200",
}

with TemporaryDirectory() as root, patch.object(devices, "run") as run, patch.object(devices, "Path") as path:
    path.return_value = Path(root)
    run.return_value = None
    assert devices.snapshot() == {}
    battery = Path(root) / "BAT0"
    battery.mkdir()
    (battery / "type").write_text("Battery\n")
    (battery / "capacity").write_text("67\n")
    run.side_effect = lambda *args: responses.get(args)
    assert devices.snapshot() == dict(wifi=True, network="ethernet", bluetooth=False,
                                      volume=43, muted=True, brightness=85, battery=67)
    (battery / "scope").write_text("Device")
    assert "battery" not in devices.snapshot()
    (battery / "scope").write_text("System")
    (battery / "present").write_text("0")
    assert "battery" not in devices.snapshot()
    (battery / "present").write_text("1")
    (battery / "capacity").write_text("0")
    assert devices.snapshot()["battery"] == 0
    (battery / "capacity").write_text("101")
    assert "battery" not in devices.snapshot()
    devices.apply("brightness", -1)
    run.assert_called_with("brightnessctl", "-c", "backlight", "set", "5%")
    devices.apply("volume", 132)
    run.assert_called_with("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "100%")
    devices.apply("wifi", 0)
    run.assert_called_with("nmcli", "radio", "wifi", "off")
    run.reset_mock()
    assert devices.apply("wifi; unexpected", 1) is None
    run.assert_not_called()
print("PASS device status, absent services, bounded controls and unknown actions")

with patch.object(devices.shutil, "which", side_effect=lambda name: name == "wine64"), \
        patch.object(devices.platform, "freedesktop_os_release", return_value={"PRETTY_NAME": "Fedora Linux 44"}), \
        patch.object(devices.shutil, "disk_usage") as usage, patch.object(devices, "run") as run:
    usage.return_value.free, usage.return_value.total = 30, 100
    status = devices.system_info()
    system = status["system"]
    assert status["baseOS"] == "Fedora Linux 44" and system["account"]
    assert system["wine"] and not system["waydroid"]
    assert (system["free"], system["total"]) == (30, 100)
    usage.side_effect = OSError
    assert "free" not in devices.system_info()["system"]
    run.assert_not_called()
print("PASS local account, OS, launcher detection and missing storage")

with TemporaryDirectory() as root:
    compatible = Path(root) / "compatible"
    assert not devices.compute_board(compatible)
    compatible.write_bytes(b"xunlong,orangepi-5-plus\0rockchip,rk3588\0")
    assert not devices.compute_board(compatible)
    compatible.write_bytes(b"xunlong,orangepi-5-max\0rockchip,rk3588\0")
    assert devices.compute_board(compatible)
print("PASS Orange Pi 5 Max device tree and fallback")

import json
deployment = {"image":{"version":"beta", "imageDigest":"sha256:"+"b"*64}}
assert devices.deployments(json.dumps({"status":{"booted":deployment,"rollback":deployment,"staged":None}})) == {
    "booted":"beta · bbbbbbbbbbbb", "rollback":"beta · bbbbbbbbbbbb"}
for data in (None, "{}", "bad", '{"status":{"booted":{"image":{"imageDigest":"unsigned"}}}}'):
    assert devices.deployments(data) == {}
print("PASS deployment labels and missing bootc data")
