# MeshDesk change log

## 1.6.8 (1 Jan 2027)
- Support for the Seeed SenseCAP Indicator (LoRa model). Sending and receiving confirmed on real
  radios; manual and README updated to say so.

## 1.6.7 (1 Jan 2027)
- Help: fault finding for port locks, the Indicator's two ports, programming mode, black screen
  after a firmware update, and radios that cannot see each other.

## 1.6.6 (1 Jan 2027)
- The port list can be used at any time. Picking a port switches to it.
- Lists every USB serial port and tries each in turn, instead of retrying the first for ever.
  Fixes the SenseCAP Indicator, where the wrong one of its two ports came first.
- Remembers the radio that last connected and goes back to it.
- The Connect button shows Stop while connecting.

## 1.6.5 (30 Dec 2026)
- Bluetooth name and address, node ID and Wi-Fi details shown on the Settings and Node tools tabs.

## 1.6.4 (30 Dec 2026)
- Manual rewritten: every tab, button and radio setting, what transmits, and limits.

## 1.6.3 (30 Dec 2026)
- The installed package now removes old MeshDesk shortcuts left by folder copies when it
  first runs, and points start-at-login at itself.
- Clearer install, update and remove steps.

## 1.6.2 (30 Dec 2026)
- Settings tab confirmed working on a real radio; beta note updated.
- Install and update steps added to the manual and README.

## 1.6.1 (30 Dec 2026)
- Radar: now sweeps clockwise (it ran backwards). North is up. Stations that share a
  position show at their true bearing and distance, with range rings in km.

## 1.6.0 (30 Dec 2026)
- Node tools tab for the ThinkNode M6 and other fixed nodes: base relay set-up,
  favourites and ignore, position, phone pairing code, remote management, battery
  history, sensor readings, backup and restore, restart and shut down.
- All settings tab: every radio and module setting.
- Settings tab offers Client base, Router late and Router roles.
- A .deb package in dist/.

## 1.5.1 (29 Dec 2026)
- Ready to share: GPL-3.0 licence, unofficial/trademark note, beta label.
- Removed the PC name from the manual and README.

## 1.5.0 (29 Dec 2026)
- Settings tab (replaces the Radio settings window): names, region, role, hop limit,
  Bluetooth, Wi-Fi, private channel with share code.
- Help tab: manual, version, install as an app, start at login. SydSoft branding.
- Tick boxes and alert filters are remembered.

## 1.4.0 (29 Dec 2026)
- Range test tab: logs and graphs signal from one station, optional ping, CSV export.
- "Read messages aloud" and "Morse" tick boxes.
- Traceroute map tab.
- Alerts tab: POTA spots to a chosen station, Met Office warnings on a private channel.

## 1.3.1 (29 Dec 2026)
- Added MANUAL.md.
- Home folder is now ~/Sync/meshtastic.

## 1.3.0 (29 Dec 2026)
- BBS tab: notices and mail by direct message (BBS, LIST, READ, POST, MAIL, INBOX).
- Off by default, with posting and airtime limits; you can add and delete posts.

## 1.2.0 (29 Dec 2026)
- Removed the SOS button and the SOS/MAYDAY/EMERGENCY alert banner (open to abuse).
- Tab renamed to "Status and net".

## 1.1.0 (29 Dec 2026)
- Emergency panel: one-click status messages and an SOS button (asks first).
- Red alert banner and beep for incoming SOS, MAYDAY or EMERGENCY.
- Net roll call with check-in list and CSV export.
- Optional PING signal-report reply (off by default).
- Radar screen of stations heard.

## 1.0.0 (29 Dec 2026)
- First version.
- Auto-detects the radio on USB and reconnects if it drops.
- Channel and direct messages with delivery status, saved history, desktop notifications.
- Node list with search and sorting; live packet monitor.
- Radio name and UK region (EU_868) settings.
- Export messages to CSV. Demo mode.
