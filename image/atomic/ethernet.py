"""One offline Ethernet link. NetworkManager owns DHCP, persistence and authorisation."""
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid


def command(*args, timeout=4):
    return subprocess.run(args, check=True, timeout=timeout, capture_output=True,
                          text=True, env=dict(os.environ, LC_ALL="C")).stdout.strip()


def offline_link():
    """Never offer to replace a working route or choose between multiple NICs."""
    try:
        links = command("nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device")
        candidates = []
        for line in links.splitlines():
            name, kind, state = line.split(":", 2)
            if kind != "ethernet" or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,14}", name):
                continue
            if state != "disconnected" and not state.startswith("connecting"):
                continue
            nic = Path("/sys/class/net", name)
            if (nic / "device").exists() and (nic / "carrier").read_text().strip() == "1":
                candidates.append(name)
        if len(candidates) != 1:
            return ""
        name = candidates[0]
        for family in ("-4", "-6"):
            if (command("ip", family, "route", "show", "default")
                    or command("ip", family, "addr", "show", "dev", name, "scope", "global")):
                return ""
        return name
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def address(value):
    ip = ipaddress.IPv4Address(value.strip())
    if ip.is_unspecified or ip.is_link_local or ip.is_loopback or ip.is_multicast or ip.is_reserved:
        raise ValueError
    return ip


def settings(host, mask, gateway, dns):
    try:
        ip = address(host)
        prefix = mask.strip().removeprefix("/")
        net = ipaddress.IPv4Network((ip, prefix), strict=False)
        if prefix not in (str(net.prefixlen), str(net.netmask)) or not 1 <= net.prefixlen <= 31:
            raise ValueError
        excluded = (net.network_address, net.broadcast_address) if net.prefixlen < 31 else ()
        if ip in excluded:
            raise ValueError
    except ValueError:
        raise ValueError("Check the IPv4 address and netmask or prefix length.") from None
    try:
        router = address(gateway)
        if router not in net or router == ip or router in excluded:
            raise ValueError
    except ValueError:
        raise ValueError("Enter a different gateway in the same subnet. Check your provider’s settings.") from None
    try:
        servers = [str(address(x)) for x in dns.split(",")]
        if len(servers) > 2:
            raise ValueError
    except ValueError:
        raise ValueError("Enter one or two IPv4 DNS servers separated by a comma.") from None
    return f"{ip}/{net.prefixlen}", str(router), ",".join(servers)


def connect(device, host, mask, gateway, dns):
    try:
        ip, router, servers = settings(host, mask, gateway, dns)
    except ValueError as error:
        return str(error)
    if not device or device != offline_link():
        return "The network changed. Check Connections again."
    # Use a fresh UUID and save only after the temporary profile passes both checks.
    uid = str(uuid.uuid4())
    created = saved = False
    problem = "Could not create a temporary connection. Check NetworkManager permissions."
    try:
        command("nmcli", "connection", "add", "save", "no", "type", "ethernet",
                "ifname", device, "con-name", "mapl Ethernet " + device, "connection.uuid", uid,
                "connection.autoconnect", "no", "ipv4.method", "manual", "ipv4.addresses", ip,
                "ipv4.gateway", router, "ipv4.dns", servers, "ipv4.may-fail", "no", timeout=60)
        created = True
        problem = "Could not activate Ethernet. Check your address, netmask and gateway."
        command("nmcli", "--wait", "30", "connection", "up", "uuid", uid, "ifname", device, timeout=45)
        if not command("ip", "-4", "route", "show", "default", "dev", device):
            return problem
        problem = "Could not resolve api.github.com. Check the gateway and DNS servers."
        if not command("getent", "ahostsv4", "api.github.com", timeout=15):
            return problem
        problem = "Could not save the connection. Check NetworkManager permissions."
        command("nmcli", "connection", "modify", "uuid", uid, "connection.autoconnect", "yes",
                "connection.autoconnect-priority", "10", timeout=60)
        saved = True
        return "Ethernet saved. GitHub’s address resolved successfully."
    except (OSError, subprocess.SubprocessError):
        return problem
    finally:
        if created and not saved:
            try:
                command("nmcli", "connection", "delete", "uuid", uid, timeout=20)
            except (OSError, subprocess.SubprocessError):
                # An unsaved connection with autoconnect disabled cannot survive a reboot.
                print("Could not remove the temporary profile. Check Ethernet before retrying.")


if __name__ == "__main__":
    values = json.loads(sys.stdin.read(1024))
    if not isinstance(values, list) or len(values) != 5 or not all(isinstance(v, str) for v in values):
        sys.exit(2)
    print(connect(*values))
