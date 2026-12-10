# Flash the SD card with Raspberry Pi Imager

> Step 1 of [commissioning](11-commissioning.md), shown screen by screen. No
> prior knowledge assumed. Every step has the same three parts — **You see**,
> **Enter**, **Click** — and one screenshot, so it can be followed one step per
> page.

Screenshots: Raspberry Pi Imager 2.0.12 on macOS in English, StitchLabOS
v0.1.0-beta.7. Other systems look the same apart from the window frame.

## What you need

- A computer with macOS, Windows or Linux, and an internet connection.
- A microSD card, 8 GB or larger. **Everything on it will be erased.**
- A card reader, if your computer has no card slot.
- [Raspberry Pi Imager](https://www.raspberrypi.com/software/) version 2.0 or
  newer, installed like any other program.
- About 20 minutes, most of it waiting.

## Two ways to do it

| | **A. Imager with the StitchLabOS link** (recommended) | **B. Download the image first** |
|---|---|---|
| How | Give Imager a link to the StitchLabOS list | Download one file from GitHub, then pick it in Imager |
| Name, Wi-Fi, password | You set them in Imager | Defaults; change them later |
| Needs | Pasting one link into Imager | A 1 GB download, no terminal |

Both give a working card. Path B skips the customisation screens; the image
then starts with its defaults (see [What the defaults are](#what-the-defaults-are)).

## The hostname — read this first

The **hostname** is the machine's name on the network. You use it twice:

- in the browser: `http://stitchlab-01.local` opens the machine's web interface;
- for SSH (remote login): `ssh pi@stitchlab-01.local`.

This guide uses **`stitchlab-01`** as the example. Give every machine its own
name — `stitchlab-01`, `stitchlab-02`, … — and write it on a label on the
machine. Two machines with the same name in one network get in each other's
way. Allowed: lowercase letters, digits and hyphens.

If you set no name, the machine names itself on its first start after its
board: `stitchlab-xxxx`, where `xxxx` are the last four characters of the
Pi's serial number (for example `stitchlab-3f2a`). Its own Wi-Fi network
(the *access point*, used when no known Wi-Fi is in range) is then called
`Stitchlab-xxxx`. A name set in Imager is kept as it is; the access point keeps
the board suffix either way.

## What the defaults are

These apply on path B, and on path A for anything you leave out. They are
public — change the password before the machine leaves the workshop.

| | |
|---|---|
| Name | `stitchlab-xxxx` (see above) |
| Own Wi-Fi network (access point) | `Stitchlab-xxxx`, password `praxistest`, machine address `192.168.50.5` |
| Login (SSH) | user `pi`, password `lab` |

---

## Path A — Imager with the StitchLabOS link

### A1. Give Imager the StitchLabOS link

Imager normally shows only Raspberry Pi's own systems. The link below tells it
to also offer StitchLabOS. It always points at the newest release.

```text
https://github.com/prntr/StitchlabOS/releases/latest/download/os_list.json
```

There are two ways to give Imager this link. The first works the same on
macOS, Windows and Linux and needs no terminal.

**Inside Imager (all systems)**

![App Options, Content Repository: Use custom URL with the StitchLabOS link](img/12-flash-sd-card/a01-app-options.png)

- **You see:** Imager's first screen, *Welcome*.
- **Enter:**
  1. Click **APP OPTIONS** (bottom left).
  2. Next to *Content Repository*, click **EDIT**.
  3. Click **Use custom URL**, click into the field below it and paste the
     link above (<kbd>Cmd</kbd>+<kbd>V</kbd> on a Mac, <kbd>Ctrl</kbd>+<kbd>V</kbd>
     elsewhere).
- **Click:** **APPLY & RESTART**. Imager restarts; its title bar now says
  *Using data from release-assets.githubusercontent.com*.

Imager forgets this setting when it is closed: repeat A1 each time you start it.

**From a terminal (macOS and Linux)**

Close Imager if it is open, then start it with the link:

- **macOS:** press <kbd>Cmd</kbd>+<kbd>Space</kbd>, type `Terminal`, press
  <kbd>Return</kbd>. Paste this whole line with <kbd>Cmd</kbd>+<kbd>V</kbd>
  and press <kbd>Return</kbd>:

  ```bash
  "/Applications/Raspberry Pi Imager.app/Contents/MacOS/rpi-imager" --repo https://github.com/prntr/StitchlabOS/releases/latest/download/os_list.json
  ```

  Leave the Terminal window open until you are finished; closing it closes
  Imager.

- **Linux:** open a terminal (<kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>T</kbd> on
  most desktops) and run:

  ```bash
  rpi-imager --repo https://github.com/prntr/StitchlabOS/releases/latest/download/os_list.json
  ```

  With the AppImage from raspberrypi.com, put its file name in place of
  `rpi-imager`, for example `./imager_2.0.12_amd64.AppImage --repo …`.

### A2. Language

![Imager's welcome screen with the language set to English (British)](img/12-flash-sd-card/a02-welcome.png)

- **You see:** *Welcome — Choose your language for Raspberry Pi Imager*.
- **Enter:** pick your language. This guide uses English.
- **Click:** **NEXT**.

### A3. Device

![Device step: Raspberry Pi 5 and Raspberry Pi 4, with Raspberry Pi 4 selected](img/12-flash-sd-card/a03-device.png)

- **You see:** *Select your Raspberry Pi device*, with **Raspberry Pi 5** and
  **Raspberry Pi 4**.
- **Enter:** click the board that sits in your machine. It is printed on the
  board itself.
- **Click:** **NEXT**.

If this list is empty and **NEXT** stays grey, see
[the device list is empty](#the-device-list-is-empty).

### A4. Operating system

![OS step with StitchLabOS selected](img/12-flash-sd-card/a04-os.png)

- **You see:** *Choose operating system*, with **StitchLabOS** at the top,
  its description and release date.
- **Enter:** click **StitchLabOS**. Not *Erase*, not *Use custom*.
- **Click:** **NEXT**.

### A5. Storage

![Storage step with the SD card selected](img/12-flash-sd-card/a05-storage.png)

- **You see:** *Select your storage device*, with the inserted card. Its name
  depends on your card reader (here *Generic MassStorageClass Media, 63.9 GB*).
- **Enter:** insert the microSD card now if you have not, then click it. Check
  the size: it must match your card. If you see more than one entry, take the
  one whose size matches; the wrong one gets erased.
- **Click:** **NEXT**.

Leave *Exclude system drives* ticked. It hides your computer's own disk.

### A6. Hostname

![Customisation: hostname set to stitchlab-01](img/12-flash-sd-card/a06-hostname.png)

- **You see:** *Customisation: Choose hostname*, with an empty field. The left
  side now lists the five customisation steps.
- **Enter:** the machine's name, here `stitchlab-01` (see
  [the hostname](#the-hostname--read-this-first)). Leave it empty and the
  machine calls itself `stitchlab-xxxx`.
- **Click:** **NEXT**.

**SKIP CUSTOMISATION** leaves the customisation steps out; the machine then
starts with its [defaults](#what-the-defaults-are).

### A7. Localisation

![Customisation: Vienna (Austria), Europe/Vienna, keyboard at](img/12-flash-sd-card/a07-localisation.png)

- **You see:** *Customisation: Localisation*, with three empty fields; **NEXT**
  is grey until the first one is set.
- **Enter:** click *Capital city* and type the first letters of the capital of
  your country, e.g. `Vienna`, then click **Vienna (Austria)**. *Time zone* and
  *Keyboard layout* fill themselves in. The capital city also sets the
  Wi-Fi country, which decides the radio channels the machine may use.
- **Click:** **NEXT**.

### A8. User

![Customisation: username pi, password lab entered twice](img/12-flash-sd-card/a08-user.png)

- **You see:** *Customisation: Choose username*, with three empty fields.
- **Enter:**
  - *Username:* **`pi`** — exactly this. Klipper and Moonraker, the machine's
    motion and web services, run as the user `pi`, with their files in
    `/home/pi`. Another name leaves them without their user.
  - *Password* and *Confirm password:* a password of your choice, twice. The
    screenshot shows `lab`, the image's public default. A password of your own
    is better; write it down.
- **Click:** **NEXT**. It stays grey until both password fields match.

### A9. Wi-Fi

![Customisation: secure network, SSID Werkstatt, password entered twice](img/12-flash-sd-card/a09-wifi.png)

- **You see:** *Customisation: Choose Wi-Fi*.
- **Enter:**
  - **SECURE NETWORK** (already selected) for a network with a password;
    **OPEN NETWORK** for one without.
  - *SSID:* the exact name of your Wi-Fi network, here `Werkstatt`. Upper and
    lower case matter.
  - *Password* and *Confirm password:* that network's password, twice.
  - *Hidden SSID:* tick only if the network does not show up in lists.
- **Click:** **NEXT**.

The machine joins this network only if it is **in range when the machine
starts**. If not, it opens its own network `Stitchlab-xxxx` instead (see
[First start](#first-start)). No Wi-Fi at hand? Leave all fields empty and
click **NEXT**: the machine then always starts its own network, and you can add
a Wi-Fi later in its web interface.

### A10. Remote access (SSH)

![Customisation: Enable SSH switched on, password authentication](img/12-flash-sd-card/a10-ssh.png)

- **You see:** *Customisation: SSH authentication*, with **Enable SSH**
  switched off.
- **Enter:** switch **Enable SSH** on. Keep *Use password authentication*.
  SSH is how you log in for step 3 of commissioning (flashing the controller
  board).
- **Click:** **NEXT**.

### A11. Check and write

![Write image: summary of device, OS, storage and customisations](img/12-flash-sd-card/a11-write-summary.png)

- **You see:** *Write image* with a summary: Raspberry Pi 4, StitchLabOS, your
  card, and five customisations.
- **Enter:** check the three lines under *Summary*. Wrong card? Click **BACK**.
- **Click:** **WRITE**.

### A12. Confirm erasing

![Dialog: You are about to ERASE all data on the card](img/12-flash-sd-card/a12-confirm-erase.png)

- **You see:** a red warning: *You are about to ERASE all data on: …*.
- **Enter:** nothing. Read the card's name once more.
- **Click:** **I UNDERSTAND, ERASE AND WRITE**. Your computer may ask for your
  login password; that is your computer's own password, so Imager may write to
  the card.

### A13. Writing and Done

- **You see:** a progress bar, first *Writing*, then *Verifying*. Imager
  downloads the image (about 1 GB) while it writes. This takes 5 to 20
  minutes. The last step, *Done*, says when the card can be removed.
- **Enter:** nothing. Do not pull the card out early.
- **Click:** nothing until *Done* appears; then take the card out.

Continue with [First start](#first-start).

---

## Path B — Download the image first

### B1. Open the release page

![GitHub release page of StitchLabOS v0.1.0-beta.7, marked Latest](img/12-flash-sd-card/b01-release-page.png)

- **You see:** in the browser, the page
  <https://github.com/prntr/StitchlabOS/releases/latest>: **StitchLabOS
  v0.1.0-beta.x** with a green **Latest** label.
- **Enter:** nothing. You need no GitHub account.
- **Click:** scroll down to **Assets**.

### B2. Download the image

![Assets list with StitchLabOS-v0.1.0-beta.7.img.xz highlighted, 914 MB](img/12-flash-sd-card/b02-assets-image.png)

- **You see:** the **Assets** list, about eleven files.
- **Enter:** nothing.
- **Click:** the file ending in **`.img.xz`** (here
  `StitchLabOS-v0.1.0-beta.7.img.xz`, about 900 MB; highlighted in the
  picture). Not the one ending in `.sha256`. The download lands in your
  *Downloads* folder. **Do not unpack it**: Imager reads the `.xz` file
  directly.

### B3. Device

- **You see / Enter / Click:** start Imager normally (no terminal needed), pick
  your language, then your board, as in [A2](#a2-language) and
  [A3](#a3-device).

### B4. Use custom

![OS step with Use custom at the bottom](img/12-flash-sd-card/b04-use-custom.png)

- **You see:** *Choose operating system*, a list of Raspberry Pi systems.
- **Enter:** scroll to the bottom of the list.
- **Click:** **Use custom**. A file window opens: go to *Downloads*, click
  the `.img.xz` file, click **Open**.

### B5. Image chosen

![OS step showing the chosen StitchLabOS image file](img/12-flash-sd-card/b05-custom-chosen.png)

- **You see:** **Use custom** selected, with *Local - 4.5 GB* below it: the
  size of the unpacked image. The file name appears on the next screens.
- **Enter:** nothing.
- **Click:** **NEXT**.

### B6. Storage and writing

![Write image summary on the download path, without customisations](img/12-flash-sd-card/b06-write-summary.png)

- **You see:** the storage step as in [A5](#a5-storage); after **NEXT**,
  Imager skips the customisation steps and shows *Write image*, without
  customisations.
- **Enter:** choose the card as in A5.
- **Click:** **WRITE**, then confirm as in [A12](#a12-confirm-erasing) and
  wait as in [A13](#a13-writing-and-done).

---

## The `os_list.json` link on GitHub

![Assets list with os_list.json highlighted](img/12-flash-sd-card/b03-assets-os-list.png)

The link used in A1 is the release's `os_list.json` asset. Right-click it →
*Copy link* gives the address of **that** release
(`…/releases/download/v0.1.0-beta.7/os_list.json`), useful to flash an older
release on purpose. The address in A1, with `latest`, always gives the newest.

---

## First start

1. Put the card into the Raspberry Pi (contacts facing the board) and switch
   the machine on.
2. Wait **two minutes**. The first start takes longer than later ones: the
   machine sets itself up.
3. Connect:
   - **Your Wi-Fi was set and in range:** stay in that network and open
     `http://stitchlab-01.local` (your name).
   - **Otherwise:** on your laptop or phone, join the Wi-Fi network
     `Stitchlab-xxxx`, password `praxistest`. Then open
     `http://stitchlab-01.local`, or `http://192.168.50.5`, which always works
     in this network.

**Success looks like this:** the StitchLAB web interface (Mainsail) opens.
It reports that no controller (*MCU*) is connected. That is expected at this
point; step 3 of [commissioning](11-commissioning.md#3-bring-up-the-skr-pico)
fixes it.

For SSH: `ssh pi@stitchlab-01.local`, with the password from A8 (`lab` on
path B).

## When something does not work

### The device list is empty

Imager 2.x builds its device list from the StitchLabOS list. Every release
since v0.1.0-beta.8 carries it. The lists of v0.1.0-beta.6 and of
v0.1.0-beta.7 as first published lack it, so the list stays empty and
**NEXT** grey. Use [path B](#path-b--download-the-image-first)
then; it gives the same card, only without the customisation screens.

### `stitchlab-01.local` does not open

- **Android phones** do not understand `.local` addresses. In the machine's
  own network use `http://192.168.50.5`; in your Wi-Fi, look up the
  machine's address in your router's device list and type that.
- **Windows** before Windows 10 needs Apple's *Bonjour* for `.local`; or use
  the address as above.
- Type `http://` in front: some browsers otherwise search for the name, and
  Edge and Chrome on Windows may switch to `https://`, which the machine does
  not serve.
- Check the name: it is the one from A6, or `stitchlab-xxxx` if you left A6
  empty.

### The machine did not join my Wi-Fi

It looks for your network only while starting. Was the network out of range,
or the password wrong, it opens `Stitchlab-xxxx` instead. Join that network,
open `http://192.168.50.5`, then *Settings* (gear icon at the top) →
*Wi-Fi* and add your network there. This works before the controller is set
up.

### The card does not appear in A5

Take it out and put it back in, wait five seconds. Check the card reader's
connection. A card that is locked (a small slider on SD adapters) cannot be
written.
