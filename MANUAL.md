# MeshDesk manual (version 1.6.3, 30 Dec 2026)

By SydSoft.

**Beta.** Hearing stations on a real ThinkNode M2 and the Settings tab works on a real radio. Sending, Node tools and All settings are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0.

Desktop app for Meshtastic radios (ThinkNode M2 and M6), on Linux.

## Start it
On Mint or Ubuntu you can install the package in `dist/` instead: double-click
`meshdesk_1.6.3_all.deb`, then start MeshDesk from the applications menu.
Or run it from the folder:

Plug the M2 into the PC with a data USB cable. In a **terminal on your Linux PC**, from the MeshDesk folder:

    bash run.sh

The first run installs what it needs. Then open **Help** and press **Install as an app**
to add it to the applications menu. Add `--demo` to the command to try it without transmitting.

## Install or update
1. **Close MeshDesk** if it is open.
2. In a **terminal on your Linux PC** (Ubuntu, Mint, Debian), paste:

        cd /tmp
        wget -O meshdesk_1.6.3_all.deb https://github.com/Sydchilled/MeshDesk/releases/download/v1.6.3/meshdesk_1.6.3_all.deb
        sudo apt install ./meshdesk_1.6.3_all.deb
        rm meshdesk_1.6.3_all.deb

3. Open MeshDesk from the applications menu and check the **Help** tab shows 1.6.3.

This works as a first install too. An update replaces the old version, and messages and settings
are kept. The first run needs internet. For a later version, change the number each time it
appears; the list is at https://github.com/Sydchilled/MeshDesk/releases.

**Used a source folder before?** The installed app removes that folder's old shortcuts when it
starts. If an old icon still opens an old version, type `meshdesk` in the terminal once. The
folder itself is left alone, so delete it yourself if you no longer want it. If an icon is pinned
to your dock or panel, unpin it and pin it again.

**To remove MeshDesk:** `sudo apt remove meshdesk`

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
| Radar | North up, sweeps clockwise. True bearing and km when positions are known. |
| Status and net | One-click status messages, PING signal reports, net roll call and export. |
| BBS | Bulletin board and mail. Off until you tick the box. |
| Range test | Logs and graphs how well one station is heard. |
| Traceroute | Draws the nodes between you and a station. |
| Alerts | POTA spots and weather warnings. Needs internet. |
| Settings | Radio set-up and private channel. |
| Node tools | Relay set-up, favourites, position, phone code, remote management, battery history, backup. |
| All settings | Every setting on the radio. |
| Help | This manual, version, install. |

**Morse** (top of the window) sounds new messages in Morse at 18 wpm.

**Read messages aloud** (top of the window) speaks each new message.

## ThinkNode M6 (solar relay)
Fit the LoRa antenna before powering it. It has Bluetooth but no Wi-Fi, so leave
Wi-Fi off. Plug it into the PC by USB-C, pick its port and press **Connect**.

1. **Settings:** region EU_868, then names.
2. **Node tools:** press **Set up as my base relay** (CLIENT_BASE).
3. **Favourites:** add your M2. It must have been heard once first.
4. **Phone code:** change it from 123456.
5. **Position:** choose how exact it is, or do not share it. A fixed position suits
   a node that never moves.
6. **Remote management** (optional): allow your M2 to manage the M6 over the air,
   using the Meshtastic phone app joined to the M2. The M2's key must have been heard.
7. **Backup:** save the settings to a file once it works.

Battery history is recorded only while MeshDesk is running and hears the reports.
The default pairing code on a new M6 is 123456.

## All settings
Pick a section, change what you need, press **Save this section to the radio**.
Lists and keys show as not editable. Some options do nothing on some hardware.

## Radar
It shows true bearings only when your own radio has a position (GPS fix, or a fixed
position set under **Node tools**) and the other station shares one. Stations may share
a rough position on purpose, so treat close ones as approximate. Without your position
the angle means nothing and distance shows hops and signal. Blips are the last reported
positions, not live echoes.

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
Install the Meshtastic app and pair by Bluetooth. The M2 shows the PIN on its screen;
the M6 has no screen and starts at 123456.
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
| nodetools.py | Node tools tab |
| allsettings.py | All settings tab |
| build-deb.sh, dist/ | Makes and holds the .deb package |
| helptab.py | Help tab and install |
| demo.py | Pretend radio |
| run.sh, requirements.txt | Installer and starter |
| README.md, MANUAL.md, CHANGELOG.md | Documents |

Updates get a new version number and an entry in CHANGELOG.md.
