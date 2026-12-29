# MeshDesk manual (version 1.5.1, 29 Dec 2026)

By SydSoft.

**Beta.** Hearing stations on a real ThinkNode M2; sending and the Settings tab are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0.

Desktop app for the ThinkNode M2 running Meshtastic, on Linux.

## Start it
Plug the M2 into the PC with a data USB cable. In a **terminal on your Linux PC**, from the MeshDesk folder:

    bash run.sh

The first run installs what it needs. Then open **Help** and press **Install as an app**
to add it to the applications menu. Add `--demo` to the command to try it without transmitting.

## First time (Settings tab)
1. Set the region to **EU_868** if it is not already.
2. Give the node a long name and a short name (4 characters), then save.
3. For the phone, leave Bluetooth on.

The radio restarts after most changes and MeshDesk reconnects by itself.

## Private channel
On **Settings**, type a name and press **Create private channel**. Press **Show share code**
and have friends scan it with the Meshtastic phone app. Scanning may replace their other
channels unless their app offers to add it. The code is the key, so keep it private.

## The tabs
| Tab | What it does |
|---|---|
| Messages | Channel and direct messages. 200 bytes each. Status shows in brackets. |
| Nodes | Stations heard. Search, sort, double-click to message one. |
| Monitor | Every packet as it arrives. |
| Radar | Stations by hops and signal. Not a map. Grey means quiet for an hour. |
| Status and net | One-click status messages, PING signal reports, net roll call and export. |
| BBS | Bulletin board and mail. Off until you tick the box. |
| Range test | Logs and graphs how well one station is heard. |
| Traceroute | Draws the nodes between you and a station. |
| Alerts | POTA spots and weather warnings. Needs internet. |
| Settings | Radio set-up and private channel. |
| Help | This manual, version, install. |

**Morse** (top of the window) sounds new messages in Morse at 18 wpm.

**Read messages aloud** (top of the window) speaks each new message.

## Range test
1. Power up a second node and take it out, or give it to a friend.
2. Choose it under **Station** and press **Start test**.
3. Set **Ping every** to 60 seconds or more, and it answers by itself. Off means
   you only log what it sends.
4. Type where it is in the box as it moves. Green dots were heard direct; grey
   ones came through a relay, so their signal is from the relay.

**Export messages** (top right) saves your history as a CSV file.

## Alerts
- **Spots:** tick the box and pick who to send to. "Parks start" GB- means UK parks.
  Clear a box to allow everything. At most one message every 2 minutes, 10 an hour.
  SOTA is not included yet.
- **Weather:** London and South East. Warnings are only sent on a private channel
  (not the primary one), so create one on the Settings tab first.

## BBS commands
Other stations send these to your node as a direct message:

| Command | Does |
|---|---|
| BBS | Help |
| LIST | Latest five notices |
| READ 3 | Read number 3 |
| POST your notice | Add a notice |
| MAIL HILL your message | Mail the station with short name HILL |
| INBOX | List their mail |

The BBS only answers while MeshDesk is running. Mail is not private from you.
Limits: 5 posts an hour and 12 replies in 5 minutes per station.

## Phone
Install the Meshtastic app and pair by Bluetooth with the PIN on the M2 screen.
Use the phone or MeshDesk, one at a time.

## 3D printed case
https://www.printables.com/model/1614254-case-for-elecrow-thinknode-m2

## If something goes wrong
- **No radio found:** try another cable; some only charge.
- **No permission:** `sudo usermod -aG dialout $USER`, then log out and in.
- **Install fails:** `sudo apt install python3-venv libxcb-cursor0`
- **Will not connect:** close any web client or other program using the port.

## Rebuild or move
Keep this folder. Every source file is in it; run `run.sh` on any Linux PC.
Messages and BBS posts are not in this folder. They are in
`~/.local/share/meshdesk/messages.db`, so back that up too if you want them.

## Files
| File | Purpose |
|---|---|
| meshdesk.py | Main window and radio link |
| prep.py | Status and net tab |
| bbs.py | BBS |
| radar.py | Radar |
| rangetest.py | Range test |
| trace.py | Traceroute map |
| alerts.py | Spots and weather |
| morse.py | Morse sound |
| settings.py | Settings tab |
| helptab.py | Help tab and install |
| demo.py | Pretend radio |
| run.sh, requirements.txt | Installer and starter |
| README.md, MANUAL.md, CHANGELOG.md | Documents |

Updates get a new version number and an entry in CHANGELOG.md.
