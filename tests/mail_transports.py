"""All transports are replaced before exercising request logic."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import communications as mail


def modem_fixture():
    # No connection to the system bus. All methods, including Send, terminate here.
    api = "org.freedesktop.ModemManager1"
    objects = {
        "/modem": {
            api + ".Modem.Messaging": {"Messages": ["/incoming"]},
            api + ".Modem": {"DeviceIdentifier": "unit1", "Sim": "/sim"},
        }
    }
    calls = []
    sim = {"SimIdentifier": "fixture"}

    def call(name, path, interface, method, *args):
        assert name == api
        calls.append((path, method))
        response = {
            "GetManagedObjects": (objects,),
            "GetAll": (
                sim
                if path == "/sim"
                else {"State": 3, "Text": "Test", "Number": "+15550100", "Timestamp": "today"},
            ),
            "Create": ("/outgoing",),
            "Send": (),
        }
        result = MagicMock()
        result.unpack.return_value = response[method]
        return result

    fake = MagicMock()
    fake.Gio.bus_get_sync.return_value.call_sync.side_effect = call
    with patch.dict(sys.modules, {"gi": MagicMock(), "gi.repository": fake}):
        (event,) = mail.sms()
        assert event["recipient"] == "+15550100" and event["body"] == "Test"
        mail.sms(event, "OK")
        assert calls[-2:] == [("/modem", "Create"), ("/outgoing", "Send")]
        sim["SimIdentifier"] = "changed"
        try:
            mail.sms(event, "No")
        except ValueError:
            pass
        else:
            raise AssertionError("A changed SIM must block sending")
        assert calls.count(("/outgoing", "Send")) == 1
    print("PASS mock ModemManager incoming text, reply route and SIM change protection")


modem_fixture()
