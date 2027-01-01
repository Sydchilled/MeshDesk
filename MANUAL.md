# MeshDesk manual (version 1.6.7, 1 Jan 2027)

By SydSoft.

**Beta.** Hearing stations on a real ThinkNode M2 and the Settings tab works on a real radio. Sending, Node tools and All settings are not yet confirmed.

Unofficial project, not affiliated with or endorsed by Meshtastic. Meshtastic is a registered trademark of Meshtastic LLC.

Licence: GPL-3.0.

**Contents:** 1 What it is · 2 Install and update · 3 First-time set-up · 4 Top bar · 5 Messages ·
6 Nodes · 7 Monitor · 8 Radar · 9 Status and net · 10 BBS · 11 Range test · 12 Traceroute ·
13 Alerts · 14 Settings · 15 Node tools · 16 All settings · 17 Help · 18 What transmits ·
19 Privacy and safety · 20 M6, phone and case · 21 Troubleshooting · 22 Files and source

## 1. What MeshDesk is, and is not
A desktop program for Linux that controls a Meshtastic radio plugged in by USB.

- It works only over USB. It does not connect by Bluetooth or Wi-Fi.
- Everything it does automatically (PING reply, BBS, alerts, range test pings, battery history)
  happens **only while MeshDesk is open and connected**. Closing the window quits it.
- It does not update radio firmware, show a street map, delete channels or delete messages.
- Only one program can use the USB port at a time.

## 2. Install, update, start and remove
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
folder itself is left alone. If an icon is pinned to your dock or panel, unpin it and pin it again.

**To remove MeshDesk:** `sudo apt remove meshdesk`

**Run from the source folder instead:** in a terminal in that folder, `bash run.sh`.

| Option (add after the command) | What it does |
|---|---|
| --demo | A pretend radio. Nothing is transmitted or changed, and it keeps separate history. |
| --port /dev/ttyACM0 | Use this port instead of looking for one. |

## 3. First-time set-up
1. Fit the antenna before powering any LoRa radio.
2. Plug the radio into the PC with a **data** USB cable and start MeshDesk.
3. On **Settings**, set the region to **EU_868** (UK). Until a region is set the radio will not
   transmit.
4. Give the radio a long name and a short name (up to 4 characters) and save.
5. Optional: create a private channel and share it with friends.
6. Optional: on **Node tools**, set what position you share and change the phone pairing code.

The radio restarts after many changes. MeshDesk reconnects by itself.

## 4. The top bar and connecting
MeshDesk looks for a radio every few seconds and connects to it without being asked.
It goes back to the radio that last connected. Otherwise it tries each port once, then waits for you.
Opening a port can disturb other equipment, such as a transceiver's control cable, so pick the
port yourself or unplug the cable if that matters.

| Control | What it does | Good to know |
|---|---|---|
| Port list | USB serial ports, likeliest first. | Pick one at any time to switch to it. |
| Connect / Stop / Disconnect | Opens, gives up on, or closes the link. | After Stop or Disconnect it stays off until you press Connect or pick a port. |
| Status text | Your node name and region when connected. | |
| Read messages aloud | Speaks each incoming text (first 250 characters). | Includes busy channels. Greyed out without `speech-dispatcher`. |
| Morse | Plays incoming text in Morse, 18 words a minute. | First 80 characters; letters, numbers and `. , ? / =`. A message arriving while one is playing is not sounded. |
| Export messages | Saves the whole message history as a CSV file. | Contains private messages too. |

A desktop notification appears for a new message you are not looking at, if your desktop
supports tray notifications.

## 5. Messages
The list on the left holds your channels (marked #) and direct conversations. Pick one, type,
press Enter or **Send**. "(2 new)" shows unread messages.

- The limit is **200 bytes** (one radio packet). The counter turns red over it. Emoji use
  several bytes each.
- A **channel** message goes to everyone who has that channel. A **direct** message is addressed
  to one station.
- Nothing is sent if the region is unset.
- History is kept on this PC only. Messages sent while MeshDesk was closed may be missed.

The word in brackets after your message:

| Status | Meaning |
|---|---|
| sending | Waiting for the radio network to answer. |
| delivered | The station you addressed confirmed it. |
| heard by mesh | At least one radio heard or relayed it. It does **not** prove anyone read it. |
| failed | Not delivered; a reason may follow. |
| no reply | Still waiting when MeshDesk was last closed. |

## 6. Nodes
Every station your radio knows about: name, short name, ID, when last heard, signal (SNR, higher
is better), hops (0 is direct), and battery (USB means powered). Click a heading to sort, type in
the box to search, double-click a station to message it. The list includes stations the radio
remembers from earlier, so check **Last heard**.

## 7. Monitor
A live line for every packet your radio passes to MeshDesk: time, from, to, type, signal and
detail. Packets it cannot decrypt show as Encrypted. It keeps the latest 1000 lines and is not
saved when you close. It only watches; it sends nothing.

## 8. Radar
A north-up picture that sweeps clockwise, one turn every 6 seconds. It sends nothing.

- **With your position and theirs:** true bearing and distance, with range rings in km. The scale
  grows to fit the furthest station. Stations with no position are listed at the bottom.
- **Without your position:** distance from the centre shows hops and signal only, and the angle
  means nothing.
- Grey means quiet for over an hour.

Blips are the **last reported** positions, not live echoes. People may share a rough position on
purpose. To give your own radio a position, use a GPS fix or **Node tools > Position**.

## 9. Status and net
**Send on** picks the channel. The location box is optional text added in brackets to statuses.

**Quick status buttons** (I'm OK; Need help, not urgent; Power is out here; Heading home; At the
meeting point; Radio check please) **send immediately on one click**, with no confirmation.
This is not an emergency service: nobody is guaranteed to hear.

**Answer a direct message saying PING with a signal report** (off by default)
- When on: a direct message that is just `ping` gets back PONG with the signal strength your
  radio heard and the number of hops.
- It will not answer PING sent on a channel, or the same station more than once in 30 seconds.

**Net roll call**
- **Start net** sends one check-in request on the chosen channel and starts a list.
- While open, anyone who sends a message on that channel, or directly to you, is listed once
  with their latest message.
- **Close net** stops listing. It sends nothing.
- **Export roll call** saves the list. The list is cleared when you start another net, and is lost
  if you close MeshDesk without exporting.

## 10. BBS
A small bulletin board and mailbox that other stations use by sending your node **direct**
messages.

**BBS on** (off by default)
- When on: your radio answers the commands below by itself.
- When off: nothing is answered. You can still add and delete notices.
- It ignores channel messages and ordinary chat.

| They send | They get |
|---|---|
| BBS | Help |
| LIST | The latest five public notices, shortened |
| READ 3 | Notice or mail number 3. Mail can only be read by the station it is addressed to. |
| POST your notice | Adds a public notice |
| MAIL HILL your message | Stores mail for the station with short name HILL |
| INBOX | Their latest mail |

Mail is **stored, not sent**: the other station has to ask with INBOX. It fails if the short name
is unknown or used by two stations.

Limits: 5 posts an hour and 12 replies in 5 minutes per station; 500 entries kept, oldest removed
first.

**Add notice** puts your own notice on the board without transmitting. **Delete selected** removes
entries. **You can read all posts and mail**, and the help reply tells users so.

## 11. Range test
Logs how well one station is heard while it, or you, move about.

1. Choose the **Station**.
2. **Ping every:** `off` sends nothing and only records. A number (60 seconds or more) sends that
   station a short test message at that interval, so it has something to answer.
3. Press **Start test**. Type where the other station is in the box as it moves.

Only packets from the chosen station are recorded. Green dots were heard direct (or the hop count
was not given); grey dots came through a relay, so their signal is the relay's, not the distance.
**Export** saves a CSV. Starting again clears the table. Disconnecting stops the test.

## 12. Traceroute
Pick a station and press **Trace route** to see which radios carry your message there and back,
with the signal on each step. It transmits once, can take about 30 seconds, and the button is
locked for 30 seconds. No answer can mean the station is off, out of range or too many hops away.
The way back is shown only if the radio reports it completely.

## 13. Alerts
Both kinds need internet on this PC. Both are off until ticked.

### Spot alerts (Parks on the Air)
When **Watch POTA spots** is on, MeshDesk checks every 2 minutes.

| Setting | Meaning |
|---|---|
| Send to | A station to send spots to. "nobody" only lists them on screen. |
| Parks start | Beginning of the park reference, e.g. GB-. Several can be separated by spaces. Empty means all. |
| Bands | e.g. `40m 20m`. Empty means all. |
| Modes | e.g. `SSB CW FT8`. Empty means all. |

- The first check after ticking only fills the list; nothing is transmitted.
- It sends at most one spot every 2 minutes and 10 an hour. If several new spots appear together,
  **only the first is sent**; the rest are just listed.
- The same station, park and band is not treated as new again for an hour.
- SOTA is not included.

### Weather warnings
When **Watch weather warnings** is on, it reads the Met Office warnings feed for **London and
South East England** every 15 minutes.

- **Send on private channel:** "do not send" (the default) only shows them. The primary channel is
  not offered, so warnings cannot go to everyone in range.
- It looks at the first three warnings in the feed. Each new or revised one is sent once.
- Do not rely on it for safety: it needs the PC, internet and MeshDesk all running.

MeshDesk remembers your ticks and filters. **If you left something automatic on, it starts again
the next time you open MeshDesk:** Read aloud, Morse, PING reply, BBS, spots and weather.

## 14. Settings
The everyday radio settings. Buttons save to the radio itself, so they stay without the PC.
**Reload from radio** shows what the radio holds now.

### Your node
| Setting | What and why |
|---|---|
| Long name | How others see you. |
| Short name | Up to 4 characters, shown on small screens and used for BBS mail. |

### Radio
| Setting | What and why |
|---|---|
| Set region to EU_868 | The legal band and limits for the UK. Without a region, no transmitting. |
| Role | How your radio treats other people's messages; see below. |
| Hop limit | How many times your messages may be relayed. 3 suits most places; more adds congestion, not necessarily range. |

| Role | Use it when | What it does |
|---|---|---|
| Client | Normal radio | Sends, receives and relays when needed. |
| Client mute | A second radio near another of yours, or indoors | Sends and receives but never relays. |
| Client base | Your well-placed home node | Gives priority to relaying traffic to and from your favourites; otherwise like Client. |
| Router late | Filling a known dead spot | Always relays, after the others have had their turn. |
| Router | Exceptional high sites only | Relays with priority. Badly placed, it harms the whole mesh. |

If the radio has another role, the box is blank and saving leaves it alone.

### Phone and Wi-Fi
| Setting | What and why |
|---|---|
| Bluetooth on | Needed for the phone app. Turning it off stops the phone connecting. |
| Wi-Fi on | Only on radios with Wi-Fi (not the M6). **Switches Bluetooth off.** MeshDesk still uses USB. |
| Wi-Fi name and password | Your network. Leave the password empty to keep the one stored. |

**Names and addresses** are listed in this box (and under **Node tools > This radio**): node ID,
Bluetooth name and address, and on Wi-Fi radios the Wi-Fi address and the name your router shows.
Text can be selected and copied. They are worked out from what the radio reports, following the
firmware's naming rule, so older or newer firmware may differ. Press **Reload from radio** after
changing the short name. The IP address is not shown: look in your router's list.

### Private channel
- **Create private channel** adds a channel (name up to 11 characters) with a new random key.
  Only radios given that key can read it. A radio holds 8 channels. MeshDesk cannot delete one:
  use the phone app.
- **Show share code** gives a QR code and link for the Meshtastic phone app. They contain **all
  your channels and keys** and radio settings, so only show friends. Scanning may replace their
  channels unless their app offers to add.

The primary channel is normally public: assume anyone can read it.

## 15. Node tools
Jobs for fixed and solar nodes, though they work on any radio. Changes are saved to the radio.

### This radio
Model, firmware, battery, voltage, how busy the channel is, your share of airtime, and the
Bluetooth and Wi-Fi names and addresses.
**Refresh** reads them again.

### Set up as my base relay
Sets role CLIENT_BASE and rebroadcast mode ALL. It does **not** add favourites; do that next,
or it behaves like an ordinary Client.

### Favourites and ignored radios
| Button | Effect |
|---|---|
| Add favourite | Marks a radio as important. A Client base favours its traffic, and it is kept in the node list. |
| Remove favourite | Removes the mark. |
| Ignore | The radio drops what that station sends. |
| Stop ignoring | Undoes it. |

The other radio must have been heard once before it can be picked.

### Position
- **Shared on main channel:** do not share, within about 12 km, 3 km, 700 m, or exact. Press
  **Save sharing**. Exact asks first. This affects the main channel only.
- **Fix this position:** for a node that never moves. Enter latitude and longitude as decimals
  (height optional). The radio then reports this instead of GPS. What others see still follows
  the sharing choice.
- **Remove fixed position:** go back to GPS, if the radio has it.

### Phone pairing code
**Set code** takes six digits, not starting with 0 and not 123456, and switches Bluetooth to a
fixed code. Change the default, especially on a radio with no screen, or a stranger nearby could
pair.

### Manage this radio from another one
- **Allow this radio to manage** stores that radio's public key. Its owner can then change **every
  setting** on this one over the air, using the Meshtastic phone app joined to that radio. MeshDesk
  itself only manages the radio on USB. Only choose a radio you own. Up to three.
- **Remove all remote managers** withdraws all of them.

### Battery history
A graph of battery reports heard from any radio, recorded **only while MeshDesk is running**, so
gaps may just mean it was not listening. Useful to see whether a solar node recharges.

### Sensors heard
The latest temperature, humidity and similar readings received, until you close MeshDesk.

### Backup and restart
| Button | What it does | Watch out |
|---|---|---|
| Back up settings to a file | Saves radio and module settings. | No channels, security keys or passwords. |
| Restore settings from a file | Writes back only what differs. | Only use a file you made. |
| Restart radio | Reboots it. | |
| Shut radio down | Powers it off. | Someone must press its button to start it: not for a node on a mast. |
| Clear the radio's list of heard nodes | Empties the node list. | Removes favourites too, and keys needed for direct messages until heard again. |

## 16. All settings
Every setting section the radio holds, for advanced use. **Back up first.** Pick a section,
change only what you understand, then **Save this section to the radio**. MeshDesk lists what you
changed and asks before writing.

- Lists, sub-groups and keys show as "not editable here". Private and public keys are hidden.
- Passwords show empty; leave them empty to keep them.
- A setting may exist but do nothing on your hardware or firmware.
- 0 usually means "use the firmware's default".
- "GPIO" and "pin" settings are for home-built hardware. Leave them on ready-made radios.
- Settings ending "secs" are in seconds.

Changing section without saving discards your edits.

### Radio: device
| Setting | What it does |
|---|---|
| role | As on Settings, plus specialist roles. Client hidden: transmits only as needed. Tracker: favours sending position. Sensor: favours sending readings. TAK and TAK tracker: for ATAK team software. Lost and found: regularly announces its position to help you recover it. Repeater and Router client are retired. |
| serial enabled | Old setting, now under security. |
| button gpio, buzzer gpio | Pins for a button or buzzer. |
| rebroadcast mode | What it relays. ALL: normal. LOCAL_ONLY: only your own channels. KNOWN_ONLY: also only stations it knows. NONE: relays nothing (certain roles only). CORE_PORTNUMS_ONLY: only ordinary traffic. ALL_SKIP_DECODING was for the retired repeater role. |
| node info broadcast secs | How often it announces its name. Minimum 1 hour, default 3. |
| double tap as button press | Tapping twice acts as the button, on radios with a motion sensor. |
| is managed | Old setting, now under security. |
| disable triple click | Stops the triple button press shortcut (GPS on or off). |
| tzdef | Time zone rule for the radio's screen. |
| led heartbeat disabled | Stops the blinking light. |
| buzzer mode | All sounds, none, alerts only, system sounds only, or direct messages only. |

### Radio: position
| Setting | What it does |
|---|---|
| position broadcast secs | Longest gap between position reports. |
| position broadcast smart enabled | Sends sooner when you move, less when still. |
| fixed position | Report a stored position instead of GPS. Use the Node tools buttons. |
| gps enabled | Old setting; use gps mode. |
| gps mode | GPS on, off, or not fitted. Off saves power. |
| gps update interval | How often to take a GPS fix. Longer saves power. |
| gps attempt time | Old setting. |
| position flags | A number choosing extra details sent (height, speed, heading and so on). More detail uses more airtime. |
| broadcast smart minimum distance | Metres moved before a smart update. |
| broadcast smart minimum interval secs | Shortest gap between smart updates. |
| rx gpio, tx gpio, gps en gpio | GPS pins. |

### Radio: power
Mainly for battery nodes. **Power saving can stop the radio answering over USB or Bluetooth.**

| Setting | What it does |
|---|---|
| is power saving | Sleeps as much as possible. Do not use if you want the phone app or this app. |
| on battery shutdown after secs | Power off this long after external power is removed. 0 disables. |
| adc multiplier override | Corrects a wrong battery voltage reading (between 2 and 6). |
| wait bluetooth secs | How long Bluetooth stays on before sleeping. |
| sds secs | Length of very deep sleep. |
| ls secs | Length of light sleep. |
| min wake secs | How long it stays awake after hearing something. |
| device battery ina address | Address of an add-on battery monitor chip. |
| powermon enables | Developer logging of power use. |

### Radio: network
For radios with Wi-Fi or Ethernet.

| Setting | What it does |
|---|---|
| wifi enabled | Joins Wi-Fi. Switches Bluetooth off. |
| wifi ssid, wifi psk | Network name and password. |
| ntp server | Where it gets the time. |
| eth enabled | Wired network. |
| address mode | Automatic (DHCP) or fixed address. |
| ipv4 config | Fixed address details (not editable here). |
| rsyslog server | Sends its logs to this server. |
| enabled protocols | 1 sends mesh packets over your local network (UDP). 0 off. |
| ipv6 enabled | Newer address type. |

### Radio: display
Affects only radios with a screen.

| Setting | What it does |
|---|---|
| screen on secs | How long the screen stays lit. |
| gps format | How co-ordinates are written. |
| auto screen carousel secs | Changes screen pages by itself. |
| compass north top | Keeps north at the top of the compass. |
| flip screen | Turns the picture upside down for some cases. |
| units | Metric or imperial. |
| oled | Screen chip type; leave on automatic. |
| displaymode | Screen colour and layout style. |
| heading bold | Bold first line. |
| wake on tap or motion | Lights the screen when moved. |
| compass orientation | Corrects how the compass is mounted. |
| use 12h clock | 12 or 24 hour clock. |
| use long node name | Shows long names on screen. |
| enable message bubbles | Chat bubble style for messages. |

### Radio: lora
The radio link itself. **Both ends must match**, or they cannot hear each other.

| Setting | What it does |
|---|---|
| use preset | Use a ready-made speed/range mix. Leave on. |
| modem preset | LongFast is the usual default. Change only if your group does. |
| bandwidth, spread factor, coding rate | Manual link values, used when the preset is off (coding rate can apply either way). |
| frequency offset | Fine tuning for test equipment. Leave 0. |
| region | EU_868 in the UK. |
| hop limit | Up to 7; normal 3. |
| tx enabled | Off stops all transmitting, for example while changing antennas. |
| tx power | 0 uses the legal default. Leave it. |
| channel num | Frequency slot; 0 picks automatically. |
| override duty cycle | Ignores legal airtime limits. **Do not use.** |
| sx126x rx boosted gain | More sensitive reception on some chips, slightly more power. |
| override frequency | Forces a frequency. Licensed use only; 0 is off. |
| pa fan disabled | Turns off an amplifier fan where fitted. |
| ignore incoming | Stations to ignore, for testing (not editable here). |
| ignore mqtt | Ignore traffic that came via the internet. |
| config ok to mqtt | Allows others to pass your messages to internet servers. |
| fem lna mode | Receive amplifier control, on boards that have one. |
| serial hal only | Developer use. |

### Radio: bluetooth
| Setting | What it does |
|---|---|
| enabled | Bluetooth on or off. |
| mode | RANDOM_PIN shows a new code on screen; FIXED_PIN uses the one below; NO_PIN lets anyone pair (not advised). |
| fixed pin | The fixed code. |

### Radio: security
**Wrong values can lock you out.**

| Setting | What it does |
|---|---|
| public key, private key | The radio's identity for private messages (hidden). |
| admin key | Radios allowed to manage this one (use Node tools). |
| is managed | Stops local changes; only a remote admin can configure. Do not turn on without a working admin key. |
| serial enabled | Allows USB control. **Turning it off stops MeshDesk.** |
| debug log api enabled | Sends debug logs to apps. |
| admin channel enabled | Old, insecure remote control method. Leave off. |

### Module: mqtt
Links your radio to the internet. It needs Wi-Fi/Ethernet or a phone as go-between, and each
channel must also be set to send or receive. **Messages may leave your local area and be public.**

| Setting | What it does |
|---|---|
| enabled | Turns MQTT on. |
| address, username, password | The server and sign-in; empty uses the default. |
| encryption enabled | Keep messages encrypted on the server. |
| json enabled | No longer used by newer firmware. |
| tls enabled | Secure connection to the server. |
| root | Topic name on the server. |
| proxy to client enabled | Use the phone's internet. |
| map reporting enabled | Publishes unencrypted details about your node to a public map. |
| map report settings | How often and how precise (not editable here). |

### Module: serial
Sends data through pins to other devices. It is not the USB link.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| echo | Sends back what it receives. |
| rxd, txd | Data pins. |
| baud | Speed. |
| timeout | Wait before treating input as complete. |
| mode | Plain text, protocol, NMEA position output and similar. |
| override console serial port | Uses the main port instead; this can interfere with USB control. |

### Module: external notification
Flashes a light or sounds a buzzer on messages.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| output, output vibra, output buzzer | Pins for light, vibration motor and buzzer. |
| output ms | How long each pulse lasts. |
| active | Whether the pin switches on high or low. |
| alert message, alert message vibra, alert message buzzer | Alert on a new message, on each output. |
| alert bell, alert bell vibra, alert bell buzzer | Alert when a message carries the bell character. |
| use pwm | Play tones on the buzzer. |
| nag timeout | Keep alerting for this many seconds. 0 once only. |
| use i2s as buzzer | Use the speaker on radios that have one. |

### Module: store forward
A node that keeps messages and resends them on request. Needs suitable hardware with extra memory.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| is server | This radio stores for others. |
| records | How many messages to keep. |
| history return max, history return window | Most messages, and how far back, sent per request. |
| heartbeat | Announces that the server is there. |

### Module: range test
The radio's own range test, separate from the Range test tab. Newer firmware removes it.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| sender | Seconds between test transmissions; 0 sends none. |
| save | Saves results on the radio (ESP32 only). |
| clear on reboot | Deletes them at restart. |

### Module: telemetry
Reports about the radio and its sensors. Each report uses airtime, so long intervals are kinder.

| Setting | What it does |
|---|---|
| device telemetry enabled | Sends battery and airtime figures to the mesh. |
| device update interval | How often. |
| environment measurement enabled, environment update interval | Reads and sends temperature and similar, if a sensor is fitted. |
| environment screen enabled, environment display fahrenheit | Show readings on screen; in Fahrenheit. |
| air quality enabled, air quality interval, air quality screen enabled | The same for air quality sensors. |
| power measurement enabled, power update interval, power screen enabled | The same for power monitor sensors. |
| health measurement enabled, health update interval, health screen enabled | The same for health sensors. |

### Module: canned message
Fixed messages sent using buttons or a knob on the radio.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| rotary1 enabled, updown1 enabled | Use a rotary knob, or up/down/select buttons. |
| inputbroker pin a, inputbroker pin b, inputbroker pin press | Their pins. |
| inputbroker event cw, inputbroker event ccw, inputbroker event press | What turning or pressing does. |
| allow input source | Which input is accepted. |
| send bell | Adds the bell character, to alert the receiver. |

### Module: audio
Voice over the mesh, on particular hardware. Meshtastic limits it to the 2.4 GHz band, so it does
not work on EU_868.

| Setting | What it does |
|---|---|
| codec2 enabled | Turns it on. |
| ptt pin | Push-to-talk pin. |
| bitrate | Voice quality. |
| i2s ws, i2s sd, i2s din, i2s sck | Audio chip pins. |

### Module: remote hardware
Lets other radios read or switch pins on this one. Leave off unless you built something for it.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| allow undefined pin access | Allows any pin (risky). |
| available pins | Named pins offered (not editable here). |

### Module: neighbor info
| Setting | What it does |
|---|---|
| enabled | Collects which stations are heard directly. |
| update interval | At least 4 hours. |
| transmit over lora | Also sends it by radio (not on the default public channel). |

### Module: ambient lighting
An RGB light, where fitted.

| Setting | What it does |
|---|---|
| led state | On or off. |
| current | Brightness drive. |
| red, green, blue | Colour, 0 to 255 each. |

### Module: detection sensor
Sends a message when a pin changes, for example a door or motion sensor.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| monitor pin | Pin to watch. |
| detection trigger type | Which change counts. |
| use pullup | Internal pull-up resistor. |
| name | Name used in the message. |
| minimum broadcast secs | Shortest gap between alerts. |
| state broadcast secs | Regular status report; 0 only alerts. |
| send bell | Adds the bell character. |

### Module: paxcounter
Counts nearby Wi-Fi and Bluetooth devices as a rough measure of how busy a place is.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| paxcounter update interval | How often it reports. |
| wifi threshold, ble threshold | Ignore signals weaker than this. |

### Module: traffic management
For busy meshes and relay nodes; firmware support varies. Ordinary users should leave it off.

| Setting | What it does |
|---|---|
| enabled | Turns it on. |
| position dedup enabled, position precision bits, position min interval secs | Drop repeated position reports: whether, how close counts as the same, and how long for. |
| nodeinfo direct response, nodeinfo direct response max hops | Answer name requests from memory, and how far away. |
| rate limit enabled, rate limit window secs, rate limit max packets | Limit how much one station can get relayed. |
| drop unknown enabled, unknown packet threshold | Drop stations sending many unreadable packets. |
| exhaust hop telemetry, exhaust hop position | Stop those reports being relayed further. |
| router preserve hops | Routers do not use up a hop. |

## 17. Help
Shows this manual and the version. With the installed package it shows **Start MeshDesk when I
log in**. When run from a folder it also has **Install as an app**, which adds or removes a menu
shortcut to that folder.

## 18. What transmits, and how often
| Action | Sends |
|---|---|
| Send, quick status, Start net | One message each time you press it |
| PING reply (if on) | At most one per station per 30 seconds |
| BBS (if on) | At most 12 replies per station per 5 minutes |
| Range test ping (if set) | One every 60 seconds or slower, until stopped |
| Traceroute | One request each time |
| Spot alerts (if set to a station) | At most 1 per 2 minutes, 10 an hour |
| Weather (if set to a channel) | Each new warning once |

The radio also sends its own name, position and telemetry according to its settings, with or
without MeshDesk.

## 19. Privacy and safety
- Anyone with a channel's key can read it. The default channel's key is public.
- Position sharing can reveal where you live.
- Share codes contain your channel keys.
- Mesh radio is not guaranteed. Do not depend on it for emergencies.

## 20. ThinkNode M6, phone and 3D case
The M6 is a solar node with Bluetooth and no Wi-Fi, so leave Wi-Fi off. Suggested order: region
and names (Settings), **Set up as my base relay**, favourite your other radio, change the phone
code from 123456, choose position sharing, then back up (all Node tools).

**Phone:** install the Meshtastic app and pair by Bluetooth, from inside the app. Look for the
Bluetooth name shown on MeshDesk's Settings tab. The M2 shows the code on screen; the
M6 starts at 123456. Use the phone or MeshDesk, one at a time.

**Case for the M2:** https://www.printables.com/model/1614254-case-for-elecrow-thinknode-m2

## 21. Fault finding
| Problem | Try |
|---|---|
| Phone cannot find or connect | Scan inside the app; forget old entries on the phone; set a new pairing code on Node tools. |
| No radio found | Another cable; some only charge. |
| No permission for the port | `sudo usermod -aG dialout $USER`, then log out and in. |
| First start fails | `sudo apt install python3-venv libxcb-cursor0`, with internet on. |
| Will not connect | Close any web client or other program using the port. |
| Old version opens | Type `meshdesk` in a terminal once. |
| Others do not hear you | Region set? Same preset and channel? Antenna fitted? |

All commands below go in a **terminal on your Linux PC** with MeshDesk installed.

### "Could not exclusively lock port"
Another program, or another copy of MeshDesk, holds the port. Close the web flasher or web client, then:

    pkill -f meshdesk.py
    fuser -v /dev/ttyUSB0

If `fuser` lists anything, close that program. Change `ttyUSB0` to the port in the message.

### SenseCAP Indicator: which port?
It shows two. `/dev/ttyUSB0` is Meshtastic. `/dev/ttyACM0` is its second chip (RP2040) and will not
answer. The numbers can differ if other devices are plugged in. Pick from the list at the top.

### Touch screen devices: programming mode and code 123456
The Indicator's touch screen and an outside app (MeshDesk or the phone) cannot both use the radio.

- **To go into programming mode:** hold the Meshtastic logo while it starts up.
- **Code on the screen** (such as 123456): that is the Bluetooth pairing code. It is not a fault.
- **To get back to the normal screen:** press and hold the Bluetooth icon. It restarts.
- The phone can only find it over Bluetooth while it is in programming mode.

### Black screen after updating firmware
Seen on the Indicator going from 2.5 to 2.7 without erasing. Flash again with **Full Erase**, holding
the button while you plug it in. **Full Erase wipes settings and keys**, so back up first if you can.
Then set the region and names again.

### Web flasher will not see the radio
Use Chrome or Edge. Close MeshDesk first.

### Two radios cannot see each other
Check all of these on **both**:

1. Same region (EU_868 in the UK) and same preset (LongFast unless your group uses another).
2. Same main channel: same name and same key. A channel with encryption off does not match the
   standard one.
3. Aerials fitted, and the radios a few metres apart.
4. Send a message from each end and wait a few minutes for the node list to fill.

To see a radio's settings, plug in **only that radio**, close MeshDesk and paste the lines below.
Change the port if yours differs. Channel keys are left out, so the result is safe to send to
someone helping you.

    M=~/.local/share/meshdesk/venv/bin/meshtastic
    $M --port /dev/ttyACM0 --get lora.region --get lora.use_preset --get lora.modem_preset --get lora.channel_num
    $M --port /dev/ttyACM0 --info | grep -E 'Index [0-9]+:' | sed -E 's/"psk": *"[^"]*",? *//'

Region 3 is EU_868 and preset 0 is LongFast. `psk=default` is the standard channel.
If the main channel shows `psk=unencrypted` and you want the standard one:

    $M --port /dev/ttyACM0 --ch-set psk default --ch-index 0

The standard channel can be read by anyone with a Meshtastic radio. Do this on every radio that
should be on it. Licensed (ham) mode turns encryption off on purpose, so leave it if you use that.

### Messages when starting from a terminal
`Failed to register with host portal` is harmless.

## 22. Files, rebuilding and source
On your PC, in `~/.local/share/meshdesk`:

| File | Holds |
|---|---|
| messages.db | Messages, BBS entries and battery history. **Back this up.** |
| prefs.json | Your ticks and filters |
| warned.json | Weather warnings already sent |
| venv | Python parts; rebuilt automatically |

Source files: meshdesk.py (window and radio link), settings.py, allsettings.py, nodetools.py,
prep.py, bbs.py, rangetest.py, trace.py, radar.py, alerts.py, morse.py, helptab.py, demo.py,
run.sh, requirements.txt. `bash build-deb.sh` makes the package in `dist/`.

Every update gets a new version number and an entry in CHANGELOG.md.
