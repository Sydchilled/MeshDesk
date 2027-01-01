# MeshDesk

By SydSoft.

**Beta.** Hearing stations, sending and receiving, and the Settings tab work on real radios. Node tools and All settings are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0 (see LICENSE).

Desktop monitor and messenger for a Meshtastic radio (ThinkNode M2 and M6, Seeed SenseCAP Indicator) on USB. See MANUAL.md for how to use it.

## Install or update
1. **Close MeshDesk** if it is open.
2. In a **terminal on your Linux PC** (Ubuntu, Mint, Debian), paste:

        cd /tmp
        wget -O meshdesk_1.6.7_all.deb https://github.com/Sydchilled/MeshDesk/releases/download/v1.6.7/meshdesk_1.6.7_all.deb
        sudo apt install ./meshdesk_1.6.7_all.deb
        rm meshdesk_1.6.7_all.deb

3. Open MeshDesk from the applications menu and check the **Help** tab shows 1.6.7.

This works as a first install too. An update replaces the old version, and messages and settings
are kept. The first run needs internet. For a later version, change the number each time it
appears; the list is at https://github.com/Sydchilled/MeshDesk/releases.

**Used a source folder before?** The installed app removes that folder's old shortcuts when it
starts. If an old icon still opens an old version, type `meshdesk` in the terminal once. The
folder itself is left alone, so delete it yourself if you no longer want it. If an icon is pinned
to your dock or panel, unpin it and pin it again.

**To remove MeshDesk:** `sudo apt remove meshdesk`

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
