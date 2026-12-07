# AP Mode Troubleshooting

> Troubleshooting guide for Mainsail access when Pi is in Access Point (AP) mode via AccessPopup.

## Quick Reference

| Item | Value |
|------|-------|
| AP Profile | `AccessPopup` |
| AP IP | `192.168.50.5` |
| AP SSID | `Stitchlab` |
| AP Password | `praxistest` |
| Mainsail Port | `80` |
| Moonraker Port | `7125` |

## Known Issues

### Issue 1: Mainsail Shows "Remote Mode" Message

**Symptom:** Browser shows "Hello and welcome to the remote mode of Mainsail!" when accessing via IP.

**Root Cause:** `config.json` has `instancesDB: "browser"` instead of `"moonraker"`.

When `instancesDB` is `"browser"`:
- Mainsail shows the "Add Printer" dialog (remote mode)
- User must manually add printers
- This is intentional for multi-printer setups

When `instancesDB` is `"moonraker"` (stock default):
- Mainsail auto-connects to Moonraker at the same host
- No remote mode dialog
- Single printer, local access

**Files to Check:**
- `/home/pi/mainsail/config.json` - Check `instancesDB` value

**Fix:**
```bash
cat > /home/pi/mainsail/config.json << 'EOF'
{
    "defaultLocale": "en",
    "defaultMode": "dark",
    "defaultTheme": "mainsail",
    "hostname": null,
    "port": 7125,
    "path": null,
    "instancesDB": "moonraker",
    "instances": []
}
EOF
```

**Source:** `TheSelectPrinterDialog.vue:226` - Remote mode UI only shows when `instancesDB === 'browser'`

**Browser Cache Issue:** Mainsail uses a service worker that aggressively caches. After config changes:
1. Open DevTools (F12) → Application → Service Workers → Unregister all
2. Application → Storage → Clear site data
3. Close tab completely, reopen in incognito window

---

### Issue 1b: CORS Error When Accessing via IP

**Symptom:** Browser console shows CORS errors when accessing `http://192.168.50.5`.

**Root Cause:** Moonraker's `cors_domains` doesn't include IP address patterns.

**Required CORS for IP Access:**
```ini
# In moonraker.conf [authorization] section
cors_domains:
    http://*
    https://*
    *://*.local
    *://*.lan
```

**Verification:**
```bash
grep -A10 "cors_domains" /home/pi/printer_data/config/moonraker.conf
sudo systemctl restart moonraker
```

---

### Issue 2: `stitchlab.local` Doesn't Resolve in AP Mode

**Symptom:** `ping stitchlab.local` returns old/wrong IP or fails.

**Root Cause:** In AP mode the Pi may end up with multiple network interfaces/addresses over time (WiFi client, AP, ethernet, etc.). mDNS can advertise more than one address for `stitchlab.local`, and some clients will cache or pick an address that is **not reachable** from the AP subnet.

**Important:** `.local` is handled via mDNS (multicast) on most operating systems. That means a dnsmasq “static DNS” entry generally will **not** override `.local` on many clients.

**Common gotcha:** If the Pi is also connected to a “normal” network (WiFi client / Ethernet, e.g. `192.168.0.x`), many clients will resolve `stitchlab.local` to that address. That’s not reachable from the AP subnet (`192.168.50.0/24`) unless the client is also on the `192.168.0.x` network.

#### macOS: Can Join AP, But Cannot Open Mainsail (Safari/Firefox)

This is almost always one of:
- macOS resolves `stitchlab.local` to the *old* (WiFi/Ethernet) IP (mDNS cache / multiple A records)
- a VPN route hijacks `192.168.50.0/24`
- a proxy setting forces HTTP traffic through a non-reachable proxy

Start with the “truth test” (bypasses DNS):
```bash
curl -I http://192.168.50.5/
```
Tip: type the full `http://192.168.50.5/` URL in the browser to avoid “HTTPS-first” auto-upgrades.

If `http://192.168.50.5` works but `http://stitchlab.local` doesn’t:
```bash
# Show what macOS currently resolves
dns-sd -G v4 stitchlab.local

# Flush caches
sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder
```

If you have AP-mode DNS configured, prefer the non-mDNS name:
```bash
# Uses normal DNS (via the AP’s dnsmasq), not mDNS
dscacheutil -q host -a name stitchlab.lan
```

If `dns-sd` shows an `IF` of `-1` and a very low TTL, you are likely seeing a cached entry (not a fresh answer from the AP).
In that case, verify mDNS is actually working on the AP:
```bash
# Should list services/devices seen via mDNS on the current network
dns-sd -B _workstation._tcp local.

# Check that you don't have a hard override
sudo grep -n 'stitchlab' /etc/hosts || true
```

If `/etc/hosts` contains a stale line like `192.168.0.131 stitchlab.local`, it will override mDNS and break AP-mode access via `.local`.
Fix (macOS):
```bash
sudo cp /etc/hosts /etc/hosts.bak
sudo sed -i '' '/\\sstitchlab\\.local\\b/d' /etc/hosts
sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder

# Verify system resolution (this uses the system resolver, unlike dns-sd)
dscacheutil -q host -a name stitchlab.local
```

If mDNS browsing shows nothing on the AP, look for macOS firewall / VPN & Filters / network security tools blocking UDP 5353 multicast.
You can also sanity-check which interface you’re actually using:
```bash
route -n get 192.168.50.5
route -n get 192.168.0.131
```

If `http://192.168.50.5` does *not* work, check routing and proxy first:
```bash
# Ensure traffic goes via Wi-Fi (en0), not a VPN (utun*)
route -n get 192.168.50.5

# Check system proxy settings used by Safari (and often Firefox)
scutil --proxy
```

If there’s a VPN route conflict (route shows `utun*`), disconnect VPN (or change the AP subnet in the `AccessPopup` profile to a range your VPN doesn’t claim).

**Client-Side DNS Cache:**
```bash
# macOS - flush DNS
sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder

# Check what IP is resolving
dns-sd -G v4 stitchlab.local
```

**Pi-Side Avahi Config:**

Images from `feat/cross-platform-stability` after `e803dbc` announce on `wlan0` and
`eth0` with the reflector off (`stitchlab-configure-avahi`), so a machine on a LAN
cable is reachable as `<name>.local` from the LAN too. If clients of the machine's
own access point resolve the name to its LAN address, restrict Avahi to the AP
interface as below; older images already run on `wlan0` only. Leave the reflector
off: it is what relays the LAN address into the AP network.

```bash
# Find which interface has the AP IP (usually `wlan0`, sometimes `uap0`)
ip -4 -o addr show | grep '192.168.50.5'

# Restrict Avahi to the AP interface so it advertises only the AP-reachable IP
# (replace wlan0 with the interface you found above)
sudo sed -i 's/^allow-interfaces=.*/allow-interfaces=wlan0/' /etc/avahi/avahi-daemon.conf || true
grep -q '^allow-interfaces=' /etc/avahi/avahi-daemon.conf || sudo sed -i '/^use-ipv6=yes/a allow-interfaces=wlan0' /etc/avahi/avahi-daemon.conf

# Alternative (often enough): just stop advertising on ethernet
# (use this if your "wrong" IP is on `eth0`, e.g. 192.168.0.x)
# sudo sed -i 's/^deny-interfaces=.*/deny-interfaces=eth0/' /etc/avahi/avahi-daemon.conf || true
# grep -q '^deny-interfaces=' /etc/avahi/avahi-daemon.conf || sudo sed -i '/^use-ipv6=yes/a deny-interfaces=eth0' /etc/avahi/avahi-daemon.conf

# Do not enable the reflector: it relays the LAN address into the AP network.
grep "enable-reflector" /etc/avahi/avahi-daemon.conf   # expected: enable-reflector=no
sudo systemctl restart avahi-daemon
```

**Alternative - Static DNS via dnsmasq (use a non-`.local` name like `stitchlab.lan`):**
```bash
# Create dnsmasq override for AP
sudo mkdir -p /etc/NetworkManager/dnsmasq-shared.d
cat | sudo tee /etc/NetworkManager/dnsmasq-shared.d/local-dns.conf << 'EOF'
address=/stitchlab.lan/192.168.50.5
address=/stitchlab/192.168.50.5
# Included for clients that do not treat `.local` as mDNS.
address=/stitchlab.local/192.168.50.5
EOF
sudo systemctl restart NetworkManager
```

**Then access Mainsail in AP mode via:**
- `http://192.168.50.5/` (always works)
- `http://stitchlab.lan/` (stable DNS in AP mode)

---

### Issue 3: Mainsail HTML Loads But Shows "Cannot Connect to Moonraker"

**Symptom:** Page loads but displays connection error with wrong IP (e.g., `192.168.0.131:7125`).

**Root Cause:** `config.json` has hardcoded hostname instead of `null`.

**Check:**
```bash
cat /home/pi/mainsail/config.json
```

**Expected Config (Stock):**
```json
{
    "defaultLocale": "en",
    "defaultMode": "dark",
    "defaultTheme": "mainsail",
    "hostname": null,
    "port": 7125,
    "path": null,
    "instancesDB": "moonraker",
    "instances": []
}
```

**Fix:**
```bash
cat > /home/pi/mainsail/config.json << 'EOF'
{
    "defaultLocale": "en",
    "defaultMode": "dark",
    "defaultTheme": "mainsail",
    "hostname": null,
    "port": 7125,
    "path": null,
    "instancesDB": "moonraker",
    "instances": []
}
EOF
```

**Key Points:**
- `hostname: null` → Uses `window.location.hostname` (browser's current host)
- `instancesDB: "moonraker"` → Auto-connects to local Moonraker (RECOMMENDED)
- `instancesDB: "browser"` → Shows remote mode dialog, requires manual printer add

---

### Issue 4: Services Running But Not Accessible

**Symptom:** `curl` works on Pi but browser can't connect.

**Diagnostic Commands (on Pi):**
```bash
# Check services
sudo systemctl status nginx moonraker klipper

# Check nginx listening
ss -tlnp | grep :80

# Check moonraker listening
ss -tlnp | grep :7125

# Test locally
curl -I http://localhost
curl http://localhost:7125/server/info

# Get current IP
hostname -I
```

**Check AP Configuration:**
```bash
nmcli connection show AccessPopup | grep -E 'ipv4\.(addresses|method)'
# Expected: ipv4.method: shared, ipv4.addresses: 192.168.50.5/24
```

---

### Issue 5: Frontend WebSocket Reconnects in AP Mode

> **Status:** Fixed in Beta2 via a three-layer change (frontend + Moonraker + kernel). Originally observed 2025-12-04 as a ~30 s reconnect loop.
> **Applies to:** Pi acting as AP (AccessPopup active); clients connected directly to `Stitchlab` SSID.

**Symptom (pre-fix):** Mainsail UI drops every 20–90 s. Moonraker log shows a repeating `Websocket Opened` → `Websocket closed while writing` → `Close Reason: "ping timed out", Pong Time Elapsed: 25.00` cycle.

**Root cause — three contributing layers:**

1. **brcmfmac AP-mode power save** parks the Pi's radio for short windows, delaying Moonraker's WebSocket PING frames to associated clients.
2. **Moonraker ping config was too aggressive** for a lossy Wi-Fi link (10 s ping interval, ~25 s effective timeout — one missed PING closes the socket).
3. **Frontend had no client-side keepalive** and gave up after 5 reconnect attempts with a fixed 1 s backoff — any burst of Wi-Fi jitter would leave the UI permanently "Connecting…".

Each layer alone wasn't the problem; the combination was. Evidence: same AP config on other systems with standard upstream Mainsail is stable, and disabling power save only eliminated *some* of the reconnects — the residual ones were Moonraker killing otherwise-healthy sockets on a single missed PING.

**Fix (baked into Beta2 image):**

| Layer | Change | Location |
|-------|--------|----------|
| Kernel Wi-Fi | `iw dev wlan0 set power_save off` after `klipper.service` is up — keeps radio awake for Moonraker PINGs but preserves the boot-time power protection that stops radio-wake spikes from corrupting SKR Pico UART init | [`wlan0-powersave-off.service`](../../stitchlabos/image/src/modules/stitchlabos/filesystem/etc/systemd/system/wlan0-powersave-off.service) |
| Moonraker | `websocket_ping_interval=30, websocket_ping_timeout=25` (was 10/~25) — tolerates a full ping cycle of jitter | `[stitchlab_ws_tuning]` in `moonraker.conf` — component [`stitchlab_ws_tuning.py`](../../stitchlabos/image/src/modules/stitchlabos/filesystem/usr/local/lib/stitchlabos/moonraker/stitchlab_ws_tuning.py) sets both values in Tornado's settings at startup, without editing Moonraker's files |
| Frontend | `server.info` keepalive every 10 s, heartbeat armed on `onopen`, exponential backoff reconnect (1 → 30 s, no ceiling), fix latent `removeWaitById` index-0 bug | [`webSocketClient.ts`](https://github.com/prntr/mainsail/blob/0655e0fb0142e0c5dbbc4a87a14c3bd37d8993b5/src/plugins/webSocketClient.ts) |

**Residual behavior (accepted):**
Chromium-based browsers aggressively throttle `setInterval` in *backgrounded* tabs (≥1 min after ~5 min hidden), which pauses the 10 s keepalive. This can cause an occasional clean reconnect when the user refocuses a long-backgrounded Mainsail tab. Safari does not throttle as aggressively. Reconnects are fast (<1 s) and transparent; not considered a bug. Full fix scoped for a future RC in [proposals/websocket-worker-isolation.md](../proposals/websocket-worker-isolation.md) (move WebSocket into a Dedicated Web Worker — unaffected by main-thread throttling, supported by all target browsers).

**Verification:**
```bash
# On the Pi:
sudo iw dev wlan0 get power_save                   # expected: "Power save: off"
grep stitchlab_ws_tuning /home/pi/printer_data/logs/moonraker.log  # expected: ping interval 30 s, timeout 25 s
systemctl is-enabled wlan0-powersave-off.service   # expected: enabled

# Watch a fresh connection — no "ping timed out" closes while the browser tab is in the foreground:
tail -f /home/pi/printer_data/logs/moonraker.log | grep -iE 'websocket|ping'
```

**If the loop comes back:**
- A Moonraker update can rename the internals `stitchlab_ws_tuning` reaches into. It then logs `application layout changed` and Moonraker keeps its defaults; adapt the component, or move the values into native Moonraker config if that version exposes them.
- Verify `wlan0-powersave-off.service` is active with `systemctl status wlan0-powersave-off` — if it failed, check that `klipper.service` is starting (the unit is ordered `After=klipper.service`).

---

### Issue 6: Access Point for Two Minutes Although Wi-Fi Was Set in Imager

> **Status:** Fixed after beta7 (`stitchlab-accesspopup`); not yet verified on hardware. Measured on beta7, 2026-12-07, Pi 4, Imager 2.0.12.
> **Applies to:** a card with Wi-Fi set in Raspberry Pi Imager (cloud-init → netplan → NetworkManager profile `netplan-wlan0-<ssid>`).

**Symptom:** on the first boot the access point `Stitchlab-xxxx` appears, and only about two minutes later the machine joins the Wi-Fi from Imager. It looks as if the Wi-Fi setup failed.

**Root cause:** `AccessPopup.timer` fires 30 s after boot, here 0.1 s after NetworkManager started (31.2 s). No connection was active yet, and upstream AccessPopup treats "nothing active" as "no known network": it does not scan, it activates the AP. NetworkManager began auto-activating the Wi-Fi profile at 39.0 s and was pushed off (`deactivating (reason 'new-activation')`). The next timer run (~158 s) scanned, found the SSID and switched.

**Fix:** `AccessPopup.service` runs [`stitchlab-accesspopup`](../../stitchlabos/image/src/modules/accesspopup/filesystem/usr/local/sbin/stitchlab-accesspopup), which runs before the unchanged upstream script. On the first run of a boot, if a Wi-Fi client profile with autoconnect exists, it waits until `wlan0` is connected, at most 45 s, then hands over. Without such a profile it hands over at once, so a card flashed without customisation still opens its AP promptly. Later timer runs and `accesspopup -a` pass straight through.

**Check on the Pi:**
```bash
journalctl -b -u AccessPopup.service | grep stitchlab-accesspopup
# expected with Imager Wi-Fi: "Wi-Fi client profile(s): netplan-wlan0-…" then "wlan0 connected after ~N s"
# expected without:           "no Wi-Fi client profile; no grace period"
journalctl -b -u NetworkManager | grep -E "new-activation|Activation: successful"
# expected: no "new-activation" on wlan0 during boot
```

If the Wi-Fi network is out of range, the AP comes up after the 45 s grace period; that is intended.

---

## Configuration Files

| File | Location | Purpose |
|------|----------|---------|
| `moonraker.conf` | `/home/pi/printer_data/config/moonraker.conf` | CORS, trusted clients |
| `config.json` | `/home/pi/mainsail/config.json` | Frontend Moonraker connection |
| `avahi-daemon.conf` | `/etc/avahi/avahi-daemon.conf` | mDNS/hostname resolution |
| `AccessPopup` | NetworkManager connection profile | AP settings (SSID, IP, password) |

---

## Diagnostic Checklist

### From Pi (via SSH)

```bash
# 1. Services running?
systemctl status nginx moonraker klipper | grep Active

# 2. Ports listening?
ss -tlnp | grep -E ':(80|7125)'

# 3. AP active?
nmcli connection show --active | grep AccessPopup

# 4. Current IP?
hostname -I

# 5. Config correct?
cat /home/pi/mainsail/config.json | grep hostname
grep -A5 "cors_domains" /home/pi/printer_data/config/moonraker.conf

# 6. Local connectivity?
curl -I http://localhost
curl -I http://$(hostname -I | awk '{print $1}')
```

### From Client Device (connected to AP)

```bash
# 1. Got IP from AP?
# Should be 192.168.50.x
ipconfig getifaddr en0  # macOS
ip addr show wlan0      # Linux

# 2. Can reach Pi?
ping 192.168.50.5

# 3. Can reach nginx?
curl -I http://192.168.50.5

# 4. Can reach moonraker?
curl http://192.168.50.5:7125/server/info

# 5. DNS resolution?
dns-sd -G v4 stitchlab.local  # macOS
```

---

## Stock vs Custom Configuration

| Setting | Stock Mainsail | StitchLab (Recommended) |
|---------|---------------|-------------------------|
| `config.json hostname` | `null` | `null` |
| `config.json instancesDB` | `moonraker` | `moonraker` |
| `cors_domains` | `*://*.local`, `*://*.lan` | Add `http://*` for IP access |
| `trusted_clients` | Private ranges | Same |

**Important:** Use `instancesDB: "moonraker"` for single-printer setups. Using `"browser"` triggers remote mode dialog.

---

## Related Documentation

- [Mainsail Remote Mode](https://docs.mainsail.xyz/remotemode)
- [Moonraker Authorization](https://moonraker.readthedocs.io/en/latest/configuration/#authorization)
- [AccessPopup - RaspberryConnect](https://www.raspberryconnect.com/projects/65-raspberrypi-hotspot-accesspoints/203-automated-switching-accesspoint-wifi-network)
- [05-configuration.md](../05-configuration.md) - Ports and endpoints
- [06-troubleshooting.md](../06-troubleshooting.md) - General troubleshooting

---

## Resolution Summary

**Root Cause Found:** The "remote mode" message appears because `instancesDB` was set to `"browser"` instead of `"moonraker"`.

**Source Code Reference:** [TheSelectPrinterDialog.vue:226](https://github.com/prntr/mainsail/blob/0655e0fb0142e0c5dbbc4a87a14c3bd37d8993b5/src/components/TheSelectPrinterDialog.vue#L226)
```vue
<template v-if="instancesDB === 'browser'">
    <!-- Remote mode dialog shown here -->
</template>
```

**The Fix:**
1. Set `instancesDB: "moonraker"` in `/home/pi/mainsail/config.json`
2. Set `hostname: null` to use dynamic host detection
3. Add `http://*` to `cors_domains` in moonraker.conf for IP access
4. Clear browser cache/service worker after changes
