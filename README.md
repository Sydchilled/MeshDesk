# MeshDesk

By SydSoft.

**Beta.** Hearing stations on a real ThinkNode M2; sending and the Settings tab are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0 (see LICENSE).

Desktop monitor and messenger for a Meshtastic radio (ThinkNode M2 and M6) on USB. See MANUAL.md for how to use it.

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
