"""Exercise the offline-link policy without touching the host's network."""
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import ethernet

host = "192.0.2.34"
gateway = "192.0.0.1"
servers = "1.1.1.1, 1.0.0.1"
inputs = [host, "255.255.248.0", gateway, servers]
for mask in ("255.255.248.0", "21", "/21"):
    assert ethernet.settings(host, mask, gateway, servers) == (host + "/21", gateway, "1.1.1.1,1.0.0.1")
for field, invalid in [(0,"192.0.7.255"), (0,"0.0.0.0"), (1,"255.255.0.255"),
                       (1,"/0"), (1,"0.0.7.255"), (2,"192.0.8.1"), (2,host),
                       (3,""), (3,"127.0.0.53"), (3,"1.1.1.1;echo test")]:
    values = inputs.copy()
    values[field] = invalid
    with patch.object(ethernet,"command") as run:
        assert ethernet.connect("ens18", *values).startswith(("Enter", "Check"))
        run.assert_not_called()
print("PASS netmask conversion, validation and rejected gateway or DNS")

links = "waydroid0:bridge:connected (externally)\nveth12:ethernet:unmanaged\nens18:ethernet:disconnected"
with patch.object(ethernet, "command") as run, patch.object(ethernet, "Path") as path:
    files = path.return_value.__truediv__.return_value
    files.exists.return_value = True
    files.read_text.return_value = "1\n"
    for state in ("disconnected", "connecting (getting IP configuration)"):
        run.side_effect = [links.replace("disconnected",state), "", "", "", ""]
        assert ethernet.offline_link() == "ens18"
    for responses in ([links, "default via gateway"], [links, "", "", "default via router"],
                      [links, "", "inet 192.0.2.34"], [links + "\nens19:ethernet:disconnected"],
                      ["ens18:ethernet:connected"], [OSError()]):
        run.side_effect = responses
        assert not ethernet.offline_link()
    files.read_text.return_value = "0"
    run.side_effect = [links]
    assert not ethernet.offline_link()
print("PASS ignores connected, ambiguous and unplugged networks")

with patch.object(ethernet,"offline_link", return_value="ens18"), patch.object(ethernet,"command") as run:
    assert "changed" in ethernet.connect("ens19", *inputs)
    run.assert_not_called()
    run.side_effect = ["created", "active", "default via router", "resolved", "saved"]
    assert "saved" in ethernet.connect("ens18", *inputs)
    add, up, route, dns, save = [call.args for call in run.call_args_list]
    uid = add[add.index("connection.uuid")+1]
    assert add[3:5] == ("save", "no") and host + "/21" in add
    assert up[3:7] == ("connection", "up", "uuid", uid)
    assert route[-1] == "ens18" and dns == ("getent", "ahostsv4", "api.github.com")
    assert save[2:7] == ("modify", "uuid", uid, "connection.autoconnect", "yes")
    for replies in (["created",OSError()], ["created","active",""],
                    ["created","active","default",subprocess.TimeoutExpired("getent", 15)],
                    ["created","active","default","resolved",OSError()]):
        run.reset_mock()
        run.side_effect = replies + ["deleted"]
        assert "Ethernet saved" not in ethernet.connect("ens18",*inputs)
        new = run.call_args_list[0].args
        assert run.call_args.args == ("nmcli","connection","delete","uuid",new[new.index("connection.uuid")+1])
print("PASS temporary profile, DNS before persistence and per-UUID cleanup")

if shutil.which("nmcli"):
    # Parse the exact options with libnm without contacting any live service.
    result = subprocess.check_output(["nmcli", "--offline", *add[1:]], text=True)
    assert "autoconnect=false" in result and "address1=" + host + "/21" in result
    assert "dns=1.1.1.1;1.0.0.1;" in result and "gateway=" + gateway in result
    print("PASS NetworkManager parsed the temporary profile offline")
