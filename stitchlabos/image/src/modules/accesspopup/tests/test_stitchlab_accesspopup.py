"""Tests for stitchlab-accesspopup's first-boot grace period (no Pi, no NetworkManager).

A fake nmcli on PATH answers from files in a state directory; a fake sleep
counts polls; a fake accesspopup records that it was handed over to.
"""

import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "filesystem/usr/local/sbin/stitchlab-accesspopup"

FAKE_NMCLI = r"""#!/bin/bash
# Answers only the calls stitchlab-accesspopup makes.
S="$FAKE_STATE"
case "$*" in
  "-t -f UUID,TYPE,AUTOCONNECT connection show")
    cat "$S/connections" ;;
  "-g 802-11-wireless.mode connection show uuid "*)
    cat "$S/mode-${*: -1}" 2>/dev/null ;;
  "-g connection.id connection show uuid "*)
    cat "$S/id-${*: -1}" ;;
  "-g GENERAL.STATE device show wlan0")
    # One line per call; the last line repeats.
    n=$(cat "$S/polls" 2>/dev/null || echo 0)
    echo $((n + 1)) > "$S/polls"
    total=$(wc -l < "$S/device-states")
    line=$(( n + 1 > total ? total : n + 1 ))
    sed -n "${line}p" "$S/device-states" ;;
  *) echo "fake nmcli: unexpected call: $*" >&2; exit 2 ;;
esac
"""

FAKE_SLEEP = """#!/bin/bash
echo "$1" >> "$FAKE_STATE/sleeps"
"""

FAKE_ACCESSPOPUP = """#!/bin/bash
echo "accesspopup $*" >> "$FAKE_STATE/handover"
"""

# What NetworkManager lists on a card whose Wi-Fi was set in Imager:
# cloud-init writes netplan, netplan writes the NM profile.
IMAGER_WIFI = [("1111", "802-11-wireless", "yes", "", "netplan-wlan0-Werkstatt")]
AP_ONLY = [("f0e1", "802-11-wireless", "no", "ap", "AccessPopup")]
ETHERNET = [("2222", "802-3-ethernet", "yes", "", "Wired connection 1")]


def setup(tmp_path, connections, device_states=("100 (connected)",)):
    state = tmp_path / "state"
    bin_dir = tmp_path / "bin"
    state.mkdir()
    bin_dir.mkdir()
    for name, body in [("nmcli", FAKE_NMCLI), ("sleep", FAKE_SLEEP),
                       ("accesspopup", FAKE_ACCESSPOPUP)]:
        (bin_dir / name).write_text(body)
        (bin_dir / name).chmod(0o755)
    (state / "connections").write_text(
        "".join(f"{uuid}:{kind}:{auto}\n" for uuid, kind, auto, _, _ in connections))
    for uuid, _, _, mode, name in connections:
        (state / f"id-{uuid}").write_text(name + "\n")
        if mode:
            (state / f"mode-{uuid}").write_text(mode + "\n")
    (state / "device-states").write_text("".join(s + "\n" for s in device_states))
    return state, bin_dir


def run(tmp_path, state, bin_dir, *args, grace=45):
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "FAKE_STATE": str(state),
        "STITCHLAB_ACCESSPOPUP": str(bin_dir / "accesspopup"),
        "STITCHLAB_RUN_DIR": str(tmp_path / "run"),
        "STITCHLAB_WIFI_GRACE": str(grace),
    }
    result = subprocess.run(["bash", str(SCRIPT), *args], env=env,
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    return result.stdout


def read(state, name):
    path = state / name
    return path.read_text().splitlines() if path.exists() else []


def test_no_wifi_profile_hands_over_at_once(tmp_path):
    # A card flashed without customisation: the commissioning AP must not wait.
    state, bin_dir = setup(tmp_path, AP_ONLY + ETHERNET, ["30 (disconnected)"])
    out = run(tmp_path, state, bin_dir)
    assert read(state, "handover") == ["accesspopup "]
    assert read(state, "sleeps") == []
    assert read(state, "polls") == []
    assert "no Wi-Fi client profile" in out


def test_imager_wifi_waits_until_networkmanager_connects(tmp_path):
    # The beta7 boot: device not ready, then NM activates the Imager profile.
    states = ["20 (unavailable)", "30 (disconnected)", "50 (connecting (configuring))",
              "70 (connecting (getting IP configuration))", "100 (connected)"]
    state, bin_dir = setup(tmp_path, IMAGER_WIFI + AP_ONLY, states)
    out = run(tmp_path, state, bin_dir)
    assert read(state, "polls") == ["5"]
    assert len(read(state, "sleeps")) == 4
    assert read(state, "handover") == ["accesspopup "]
    assert "netplan-wlan0-Werkstatt" in out
    assert "wlan0 connected" in out


def test_already_connected_does_not_sleep(tmp_path):
    state, bin_dir = setup(tmp_path, IMAGER_WIFI, ["100 (connected)"])
    run(tmp_path, state, bin_dir)
    assert read(state, "sleeps") == []
    assert read(state, "handover") == ["accesspopup "]


def test_network_out_of_range_falls_back_after_the_grace_period(tmp_path):
    # Imager Wi-Fi set, but the machine stands in a workshop without it.
    state, bin_dir = setup(tmp_path, IMAGER_WIFI, ["30 (disconnected)"])
    out = run(tmp_path, state, bin_dir, grace=45)
    sleeps = read(state, "sleeps")
    assert sum(int(s) for s in sleeps) == 45
    assert read(state, "handover") == ["accesspopup "]
    assert "not connected after 45 s" in out


def test_profile_without_autoconnect_is_not_waited_for(tmp_path):
    connections = [("3333", "802-11-wireless", "no", "", "Old network")] + AP_ONLY
    state, bin_dir = setup(tmp_path, connections, ["30 (disconnected)"])
    run(tmp_path, state, bin_dir)
    assert read(state, "sleeps") == []


def test_other_access_point_profiles_are_not_waited_for(tmp_path):
    connections = [("4444", "802-11-wireless", "yes", "ap", "Hotspot")]
    state, bin_dir = setup(tmp_path, connections, ["30 (disconnected)"])
    run(tmp_path, state, bin_dir)
    assert read(state, "sleeps") == []


def test_grace_runs_once_per_boot(tmp_path):
    # Timer runs every two minutes; only the first one of a boot may wait.
    state, bin_dir = setup(tmp_path, IMAGER_WIFI, ["30 (disconnected)"])
    run(tmp_path, state, bin_dir, grace=6)
    first = len(read(state, "sleeps"))
    run(tmp_path, state, bin_dir, grace=6)
    assert len(read(state, "sleeps")) == first
    assert read(state, "handover") == ["accesspopup ", "accesspopup "]


def test_forced_ap_skips_the_grace_period(tmp_path):
    # `accesspopup -a` forces the AP; the option reaches it and nothing waits.
    state, bin_dir = setup(tmp_path, IMAGER_WIFI, ["30 (disconnected)"])
    run(tmp_path, state, bin_dir, "-a")
    assert read(state, "sleeps") == []
    assert read(state, "handover") == ["accesspopup -a"]
