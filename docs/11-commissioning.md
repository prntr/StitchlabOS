# Commissioning — from SD card to a stitching machine

> The path for a **new** machine: flash the card, bring the SKR Pico up, check
> the axes. To deploy a development build onto a machine that already runs, see
> [04-quickstart-pi.md](04-quickstart-pi.md).

You need a Raspberry Pi 4 or 5, a microSD card (8 GB or larger), a USB cable to
the SKR Pico for exactly one step, and the wired machine.

---

## 1. Flash the SD card

```bash
# Linux / Windows
rpi-imager --repo https://github.com/prntr/StitchlabOS/releases/latest/download/os_list.json

# macOS (rpi-imager is inside the app bundle, not on PATH)
"/Applications/Raspberry Pi Imager.app/Contents/MacOS/rpi-imager" \
  --repo https://github.com/prntr/StitchlabOS/releases/latest/download/os_list.json
```

StitchLabOS then appears under *Choose OS*. Imager's customisation dialog
(hostname, WiFi, SSH) is available on this path but **not needed** — the image
already ships SSH, a hostname and AP-mode WiFi setup.

Without `--repo` it also works: *Choose OS → Use custom*, then pick the
`.img.xz` from the [release page](https://github.com/prntr/StitchlabOS/releases/latest).
On that path Imager's customisation dialog stays greyed out, because Imager
cannot read an `init_format` for a hand-picked image.

Screen by screen, with screenshots of every Imager step and of the release
page: [12-flash-sd-card.md](12-flash-sd-card.md). It also explains the hostname
and what to do when `.local` names do not resolve. Since v0.1.0-beta.8 every
release's `os_list.json` carries the device block Imager 2.x needs. With
v0.1.0-beta.6 and v0.1.0-beta.7 as first published, Imager 2.x shows an empty
device list on the `--repo` path; use the `.img.xz` there.

## 2. First boot

Insert the card, power the Pi, wait about a minute.

On this first boot the machine names itself after its board: hostname
`stitchlab-xxxx` and access point `Stitchlab-xxxx`, where `xxxx` are the last
four hex digits of the Pi's serial number (`cat /proc/device-tree/serial-number`).
Reflashing the same Pi gives the same name; write it on a label. A name set in
Imager's customisation is kept, `stitchlab` included (up to beta6 that one was
renamed too); the access point still gets the board suffix then. Give each
machine its own name in Imager, or two machines in one network collide. To
number the machines of a workshop afterwards:
`sudo stitchlab-rename stitchlab-03`. It also updates `/etc/hosts` and Avahi, and
renames the access point to match (`Stitchlab-03`) unless its SSID was set by
hand. `hostnamectl` alone leaves `/etc/hosts` and Avahi on the old name, and `sudo`
then warns `unable to resolve host` (images up to `20261008-4f44192` lack the
helper: fix the `127.0.1.1` line of `/etc/hosts` and run
`sudo systemctl restart avahi-daemon`; up to `20261011-e803dbc` it leaves the
access point's SSID as it was).

- **AP mode**: WiFi `Stitchlab-xxxx`, password `praxistest`, then
  http://stitchlab-xxxx.local (or http://192.168.50.5)
- **SSH**: `ssh pi@stitchlab-xxxx.local`, password `lab`
- **On a LAN cable**: the machine is also reachable as `stitchlab-xxxx.local` from
  the LAN (images after `20261011-e803dbc`; older ones only by address).

**Wi-Fi set in Imager:** the machine joins that network on the first boot
(about a minute) and opens no access point. It waits up to 45 s for the network
before falling back to the access point `Stitchlab-xxxx`, for example when the
network is out of range; a known network that comes into range later is joined
within two minutes. Without Wi-Fi in Imager the access point comes up without
that wait. Up to beta7 the access point came up for about two minutes even
though the Wi-Fi was set correctly
([AP runbook, issue 6](runbooks/ap-troubleshooting.md#issue-6-access-point-for-two-minutes-although-wi-fi-was-set-in-imager)).

Mainsail loads but reports **no MCU**. That is correct at this point and not a
fault — step 3 fixes it.

**Joining a Wi-Fi network does not need the MCU.** *Settings* (gear icon in the
top bar) → *Wi-Fi* works while Mainsail reports no MCU: the Wi-Fi manager is a
Moonraker component and does not depend on Klipper. Step 3 needs no internet
either, so the order is free: join the workshop network first and do step 3 from
there, or do step 3 over the access point and join a network afterwards. After
joining, the access point goes away; connect the laptop to the same network and
open `http://stitchlab-xxxx.local` (Android does not resolve `.local` names; use
the address the router shows).

## 3. Bring up the SKR Pico

A factory-fresh SKR Pico holds no Klipper firmware. An RP2040 accepts its first
code only over USB in BOOTSEL mode; over the UART lines that Klipper later talks
on, a virgin board cannot be reached at all.

The image carries the firmware, so this needs neither a second computer nor
internet access:

```bash
ssh pi@stitchlab-xxxx.local
stitchlab-flash-pico
```

This works the same from macOS, Linux and Windows 10 or 11; on Windows, `ssh`
is built into PowerShell. If the name does not resolve, use the machine's
address instead: `ssh pi@192.168.50.5` in its access point, or the address the
router or phone hotspot shows.

The script walks through it:

1. It asks for the password of user `pi` (the same as for SSH): it needs `sudo`.
   A wrong password or an unanswered prompt ends the script with a message
   saying so; run it again.
2. It stops `klipper`, which otherwise holds `/dev/serial0`.
3. It asks you to put the Pico into flash mode. The SKR Pico V1.0 has no
   BOOTSEL button; instead:
   1. Switch on the machine's 24 V supply.
   2. Put a jumper on the Pico's **BOOT** pins.
   3. Connect the Pico to a USB port of the Pi with a data cable, plug fully in.
   4. Press **RESET** on the Pico, then press **Enter** in the script. If
      Katapult is already on this Pico (it was commissioned with this script
      before), type `u` instead: the script skips flash mode and goes on over
      the UART.
   5. **Remove the BOOT jumper** when the script asks, before it writes
      anything. The Pico checks the jumper at every reset; left on, it restarts
      into flash mode instead of the new firmware.
4. It writes `katapult.uf2` to the `RPI-RP2` drive that appears, together with
   an erased application sector. A Pico that ran other firmware before then
   behaves like a new one: Katapult finds no application and waits on the UART.
5. After the Pico reboots, it flashes `klipper.bin` over `/dev/serial0` (up to
   three attempts — the RP2040 occasionally misses the first serial resync).
6. It restarts `klipper` and checks `klippy.log` for the MCU.

Pull the USB cable afterwards. If the Pico restarts while Klipper is already
connected (pulling the cable can do that, so does RESET), Mainsail reports
`Lost communication with MCU 'mcu'` and Klipper shuts down. Nothing is broken:
**FIRMWARE RESTART** in Mainsail connects again.

**The USB cable is needed exactly once.** Once Katapult is on the board, every
further firmware update runs over the same UART lines:

```bash
stitchlab-flash-pico --uart
```

## 4. Check

```bash
ls /dev/serial0                    # must exist
systemctl status klipper moonraker nginx
tail -5 /home/pi/printer_data/logs/klippy.log
```

In Mainsail: the `pico` temperature is shown, and the axes move after homing.

---

## When something sticks

### No `RPI-RP2` drive appears

After Enter, the script looks for a drive with that label for 15 seconds.
If none appears, it shows this checklist and asks whether to look again, to go
on over the UART (auto mode only, for a Pico that already has Katapult), or to
quit. It never goes on by itself. Run without a terminal, it waits 300 seconds
and then stops.

- The BOOT jumper must be on **when RESET is pressed**; fitting it afterwards
  does nothing until the next reset.
- The Pico needs power: the machine's 24 V supply on. Without it, only the
  board's USB-power jumper powers it from USB (remove that jumper afterwards).
- Some USB-C cables carry power only. Use a data cable, and push the plug in
  fully — a half-seated plug shows no USB device at all.
- Check whether the Pi sees the device at all: `lsusb | grep 2e8a`
  (`2e8a:0003` is the RP2040 in BOOTSEL mode).

### `/dev/serial0` is missing

The UART is off by default on Raspberry Pi OS. The image sets what is needed at
build time; if it is missing:

```bash
grep 'enable_uart\|disable-bt' /boot/firmware/config.txt
grep 'serial0' /boot/firmware/cmdline.txt   # must return nothing
```

See [08-image-building.md](08-image-building.md).

### The MCU does not answer

```bash
tail -30 /home/pi/printer_data/logs/klippy.log
```

| Message | Cause |
|---|---|
| `Unable to open port /dev/serial0` | UART not enabled, or `console=serial0` still in `cmdline.txt` |
| `Unable to connect` | No firmware on the Pico, or TX and RX are swapped |
| `Serial connection closed` on every cold boot | Plymouth writes to the UART — `plymouth.ignore-serial-consoles` missing from `cmdline.txt` |
| `MCU protocol error` / version warning | Host Klipper was updated, firmware was not. Run `stitchlab-flash-pico --uart` |
| `Lost communication with MCU 'mcu'` right after commissioning | The Pico restarted after Klipper connected (USB cable pulled, RESET). **FIRMWARE RESTART** in Mainsail |

Check the wiring — TX and RX cross over:

```text
Pi GPIO14 (TXD) ──► Pico GPIO1 (UART0 RX)
Pi GPIO15 (RXD) ──► Pico GPIO0 (UART0 TX)
GND ─────────────── GND
```

### A stepper driver reports a short (`ShortToGND` / `ShortToSupply`)

`TMC 'stepper_x' reports error: DRV_STATUS: … s2gb=1(ShortToGND_B!)
s2vsb=1(ShortToSupply_B!)` stops Klipper as soon as that motor is enabled,
usually at the start of `G28`. The driver sees a fault on one motor coil: a
motor cable with a different pin order, a plug not fully seated, a broken coil,
or a driver damaged by plugging a motor in under power.

1. **Switch the 24 V supply off** before touching any motor cable.
2. Compare the plug with that of an axis that works: same colour order?
3. Measure the motor at its plug: two pin pairs with a few ohms each
   (about 1–5 Ω), no connection between the pairs.
4. Plug the motor and cable of a working axis into the faulty port, switch on,
   then in the Mainsail console, without any motion:

   ```text
   FIRMWARE_RESTART
   SET_STEPPER_ENABLE STEPPER=stepper_x ENABLE=1
   DUMP_TMC STEPPER=stepper_x
   ```

   The fault gone: cable or motor. The fault still on that port: the driver.

Run `G28` again only once the enable test passes.

### Katapult is broken

If `--uart` no longer works but the board is still reachable over BOOTSEL:

```bash
stitchlab-flash-pico --bootsel     # rewrite Katapult and clear the application
stitchlab-flash-pico --uart        # then flash Klipper again
```

If Katapult itself is the problem, the bootloader-free build helps. Afterwards
**every** further update needs BOOTSEL again until Katapult is written back:

```bash
stitchlab-flash-pico --standalone
```

### Klipper version does not match the firmware

Host and firmware come from the same CI run. After an update through Moonraker's
`update_manager` the host runs ahead of the firmware — one
`stitchlab-flash-pico --uart` and they match again. This is the usual Klipper
workflow, not a StitchLAB quirk.
