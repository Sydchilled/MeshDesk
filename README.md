# MeshDesk

By SydSoft.

**Beta.** Hearing stations on a real ThinkNode M2 and the Settings tab works on a real radio. Sending, Node tools and All settings are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0 (see LICENSE).

Desktop monitor and messenger for a Meshtastic radio (ThinkNode M2 and M6) on USB. See MANUAL.md for how to use it.

## Install or update
Close MeshDesk, then in a **terminal on your Linux PC** (Ubuntu, Mint, Debian):

    cd /tmp
    wget https://github.com/Sydchilled/MeshDesk/releases/download/v1.6.2/meshdesk_1.6.2_all.deb
    sudo apt install ./meshdesk_1.6.2_all.deb

This works as a first install too. Messages and settings are kept when you update. For a later
version, change the number in all three places; the list is at
https://github.com/Sydchilled/MeshDesk/releases. The first run needs internet.

## Run from the source folder
**In a terminal on your Linux PC**, from the MeshDesk folder:

    bash run.sh

To add it to the applications menu, use **Help > Install as an app**.

- Try it with no radio: add `--demo` to the command.
- Pick a port by hand: add `--port /dev/ttyACM0`.
- "No permission for the port": run `sudo usermod -aG dialout $USER`, then log out and in.
- If the first run fails on venv: `sudo apt install python3-venv libxcb-cursor0`.
- Only one program can use the USB port, so close any web client first.
- Messages are stored in `~/.local/share/meshdesk/messages.db` (not synced).

It is a Python app, so the source files here are the app; there is no separate compiled file.
