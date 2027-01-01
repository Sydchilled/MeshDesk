#!/usr/bin/env python3
"""MeshDesk: a desktop monitor and messenger for a Meshtastic radio on USB."""

import argparse
import csv
import html
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPushButton, QSplitter, QSystemTrayIcon, QTableWidget,
    QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from alerts import AlertsTab
from allsettings import AllSettingsTab
from bbs import BbsTab, Board
from helptab import HelpTab
from morse import write_wav
from nodetools import NodeTab
from prep import PrepTab
from radar import Radar, position_of
from rangetest import RangeTab
from settings import SettingsTab
from trace import TraceTab

VERSION = "1.6.7"
MAX_BYTES = 200  # safe text length for one Meshtastic packet
BROADCAST = "^all"
PING_GAP = 30  # seconds between signal reports to one station
DATA_DIR = Path(os.environ.get("MESHDESK_DATA", Path.home() / ".local/share/meshdesk"))


class Store:
    """Message history, kept on this computer only."""

    def __init__(self, path):
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, ts REAL,"
            " conv TEXT, sender TEXT, text TEXT, mine INTEGER, status TEXT)")
        # Anything still waiting from last time will never be answered now.
        self.db.execute("UPDATE messages SET status='no reply' WHERE status='sending'")
        self.db.commit()

    def add(self, conv, sender, text, mine=False, status=""):
        cur = self.db.execute(
            "INSERT INTO messages (ts, conv, sender, text, mine, status) VALUES (?,?,?,?,?,?)",
            (time.time(), conv, sender, text, int(mine), status))
        self.db.commit()
        return cur.lastrowid

    def set_status(self, row, status):
        self.db.execute("UPDATE messages SET status=? WHERE id=?", (status, row))
        self.db.commit()

    def history(self, conv, limit=500):
        rows = self.db.execute(
            "SELECT ts, sender, text, mine, status FROM messages WHERE conv=?"
            " ORDER BY id DESC LIMIT ?", (conv, limit)).fetchall()
        return rows[::-1]

    def conversations(self):
        return [r[0] for r in self.db.execute("SELECT DISTINCT conv FROM messages")]

    def export(self, path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(["time", "conversation", "sender", "text", "status"])
            for ts, conv, sender, text, status in self.db.execute(
                    "SELECT ts, conv, sender, text, status FROM messages ORDER BY id"):
                # Stop a spreadsheet treating text from the air as a formula.
                safe = [("'" + v) if v[:1] in "=+-@\t\r" else v
                        for v in (conv, sender, text, status)]
                out.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)), *safe])


class Bridge(QObject):
    """Carries events from the radio threads to the window."""
    connected = Signal(object)
    failed = Signal(str)
    lost = Signal(object)
    packet = Signal(dict, object)
    ack = Signal(int, str)
    notice = Signal(str)
    traced = Signal(dict)


class Radio:
    """Everything that touches the Meshtastic library."""

    def __init__(self, bridge):
        from pubsub import pub
        self.bridge = bridge
        self.iface = None
        self.busy = False
        pub.subscribe(self._on_receive, "meshtastic.receive")
        pub.subscribe(self._on_lost, "meshtastic.connection.lost")
        pub.subscribe(self._on_notice, "meshtastic.clientNotification")

    def _on_receive(self, packet, interface):
        self.bridge.packet.emit(packet, interface)

    def _on_lost(self, interface):
        self.bridge.lost.emit(interface)

    def _on_notice(self, notification, interface):
        self.bridge.notice.emit(notification.message)

    @staticmethod
    def ports():
        # Every USB serial port, likeliest first. RP2040 ports go last: on boards
        # such as the SenseCAP Indicator that chip is not the Meshtastic one.
        from meshtastic.util import blacklistVids, whitelistVids
        from serial.tools import list_ports
        found = [p for p in list_ports.comports()
                 if p.vid is not None and p.vid not in blacklistVids]
        found.sort(key=lambda p: (p.vid == 0x2E8A, p.vid not in whitelistVids, p.device))
        return [p.device for p in found]

    @staticmethod
    def ident(port):
        """USB maker, model and serial number, which survive a change of port name."""
        from serial.tools import list_ports
        for p in list_ports.comports():
            if p.device == port and p.vid is not None:
                return f"{p.vid:04x}:{p.pid:04x}:{p.serial_number or ''}"
        return port

    def connect(self, port):
        self.busy = True

        def work():
            try:
                from meshtastic.serial_interface import SerialInterface
                iface = SerialInterface(devPath=port, timeout=30)
                self.iface = iface
                self.bridge.connected.emit(iface)
            except BaseException as e:  # the library can raise SystemExit
                self.bridge.failed.emit(str(e) or type(e).__name__)
            finally:
                self.busy = False

        threading.Thread(target=work, daemon=True).start()

    def close(self):
        iface, self.iface = self.iface, None
        if iface:
            t = threading.Thread(target=iface.close, daemon=True)
            t.start()
            t.join(3)

    def send(self, text, dest, channel, row):
        from meshtastic.protobuf import portnums_pb2
        my_num = self.iface.myInfo.my_node_num

        def on_reply(packet):
            routing = packet.get("decoded", {}).get("routing", {})
            error = routing.get("errorReason", "NONE")
            if error != "NONE":
                status = "failed: " + error.replace("_", " ").lower()
            elif dest != BROADCAST and packet.get("from") != my_num:
                status = "delivered"
            else:
                status = "heard by mesh"
            self.bridge.ack.emit(row, status)

        self.iface.sendData(
            text.encode("utf-8"), dest, portNum=portnums_pb2.PortNum.TEXT_MESSAGE_APP,
            wantAck=True, onResponse=on_reply, onResponseAckPermitted=True,
            channelIndex=channel)

    def traceroute(self, dest):
        from meshtastic.protobuf import mesh_pb2, portnums_pb2

        def on_reply(packet):
            decoded = packet.get("decoded", {})
            if decoded.get("portnum") == "ROUTING_APP":
                error = decoded.get("routing", {}).get("errorReason", "NONE")
                if error != "NONE":
                    self.bridge.traced.emit({"error": error.replace("_", " ").lower()})
                return
            found = mesh_pb2.RouteDiscovery()
            found.ParseFromString(decoded["payload"])
            self.bridge.traced.emit({
                "route": ["!%08x" % n for n in found.route],
                "snr_towards": list(found.snr_towards),
                "route_back": ["!%08x" % n for n in found.route_back],
                "snr_back": list(found.snr_back)})

        hop_limit = self.iface.localNode.localConfig.lora.hop_limit or 3
        self.iface.sendData(
            mesh_pb2.RouteDiscovery(), dest, portNum=portnums_pb2.PortNum.TRACEROUTE_APP,
            wantResponse=True, onResponse=on_reply, hopLimit=hop_limit)

    # Radio details, all read from what the library has already downloaded.
    def my_id(self):
        return "!%08x" % self.iface.myInfo.my_node_num

    def nodes(self):
        return list((self.iface.nodesByNum or {}).values())

    def channels(self):
        out = []
        for ch in self.iface.localNode.channels or []:
            if ch.role:  # 0 means disabled
                name = ch.settings.name or ("Primary" if ch.role == 1 else f"Channel {ch.index}")
                out.append((ch.index, name))
        return out or [(0, "Primary")]

    def region(self):
        from meshtastic.protobuf import config_pb2
        value = self.iface.localNode.localConfig.lora.region
        return config_pb2.Config.LoRaConfig.RegionCode.Name(value)

    def set_region_eu868(self):
        from meshtastic.protobuf import config_pb2
        node = self.iface.localNode
        node.localConfig.lora.region = config_pb2.Config.LoRaConfig.RegionCode.EU_868
        node.writeConfig("lora")

    def set_owner(self, long_name, short_name):
        self.iface.localNode.setOwner(long_name, short_name)

    def settings(self):
        from meshtastic.protobuf import config_pb2
        config = self.iface.localNode.localConfig
        my_num = self.iface.myInfo.my_node_num
        user = next((n for n in self.nodes() if n["num"] == my_num), {}).get("user", {})
        return {"long_name": user.get("longName", ""), "short_name": user.get("shortName", ""),
                "region": self.region(),
                "role": config_pb2.Config.DeviceConfig.Role.Name(config.device.role),
                "hops": config.lora.hop_limit or 3,
                "bluetooth": config.bluetooth.enabled, "wifi": config.network.wifi_enabled,
                "ssid": config.network.wifi_ssid}

    def set_lora(self, role, hops):
        from meshtastic.protobuf import config_pb2
        node = self.iface.localNode
        config = node.localConfig
        if config.lora.hop_limit != hops:
            config.lora.hop_limit = hops
            node.writeConfig("lora")
        if role:  # None means the radio has a role this tab does not offer
            value = config_pb2.Config.DeviceConfig.Role.Value(role)
            if config.device.role != value:
                config.device.role = value
                node.writeConfig("device")

    def set_links(self, bluetooth, wifi, ssid, password):
        node = self.iface.localNode
        config = node.localConfig
        config.bluetooth.enabled = bluetooth
        config.network.wifi_enabled = wifi
        config.network.wifi_ssid = ssid
        if password:
            config.network.wifi_psk = password
        node.writeConfig("bluetooth")
        node.writeConfig("network")

    def add_channel(self, name):
        from meshtastic.protobuf import channel_pb2
        node = self.iface.localNode
        channel = node.getDisabledChannel()
        if channel is None:
            raise RuntimeError("all eight channels are in use")
        channel.settings.name = name
        channel.settings.psk = os.urandom(32)
        channel.role = channel_pb2.Channel.Role.SECONDARY
        node.writeChannel(channel.index)

    def share_url(self):
        return self.iface.localNode.getURL(includeAll=True)


def ago(ts):
    if not ts:
        return ""
    s = max(0, int(time.time() - ts))
    if s < 60:
        return f"{s}s ago"
    if s < 3600:
        return f"{s // 60}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


class SortItem(QTableWidgetItem):
    def __init__(self, text, key):
        super().__init__(text)
        self.key = key

    def __lt__(self, other):
        return self.key < other.key


def make_table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.setSelectionBehavior(QTableWidget.SelectRows)
    t.verticalHeader().hide()
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    return t


def app_icon():
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#2e9e5b"))
    p.drawRoundedRect(0, 0, 64, 64, 14, 14)
    p.setBrush(QColor("white"))
    for x, y in ((14, 44), (32, 16), (50, 44)):
        p.drawEllipse(x - 7, y - 7, 14, 14)
    p.end()
    return QIcon(pix)


class Window(QMainWindow):
    def __init__(self, radio, bridge, store, port=None):
        super().__init__()
        self.radio, self.store = radio, store
        self.picked = port      # port chosen by hand; None means look for one
        self.trying = None      # port being connected to
        self.tried = set()      # ports that did not answer
        self.seen_ports = []
        self.last_radio = None  # the radio that last connected
        self.ready = False
        self.want_connection = True
        self.current = "ch:0"
        self.unread = {}
        self.names = {}
        self.channel_names = {0: "Primary"}
        self.pinged = {}
        self.setWindowTitle(f"MeshDesk {VERSION} by SydSoft")
        self.setWindowIcon(app_icon())
        self.resize(1000, 650)

        self.port_box = QComboBox()
        self.port_box.setMinimumWidth(190)
        self.port_box.textActivated.connect(self.pick_port)
        self.connect_button = QPushButton("Connect")
        self.connect_button.clicked.connect(self.toggle_connection)
        self.status = QLabel("Not connected")
        self.status.setTextFormat(Qt.PlainText)
        export = QPushButton("Export messages")
        export.clicked.connect(self.export)
        top = QHBoxLayout()
        for w in (self.port_box, self.connect_button, self.status):
            top.addWidget(w)
        top.addStretch()
        self.speak = QCheckBox("Read messages aloud")
        if not shutil.which("spd-say"):
            self.speak.setEnabled(False)
            self.speak.setToolTip("Needs: sudo apt install speech-dispatcher")
        top.addWidget(self.speak)
        self.morse = QCheckBox("Morse")
        self.player = next((p for p in ("paplay", "pw-play", "aplay") if shutil.which(p)), None)
        self.morse.setEnabled(bool(self.player))
        self.morse.setToolTip("Sound new messages in Morse code")
        self.morse_proc = None
        top.addWidget(self.morse)
        top.addWidget(export)

        # Messages tab
        self.convs = QListWidget()
        self.convs.currentItemChanged.connect(self.pick_conversation)
        self.chat = QTextBrowser()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Type a message and press Enter")
        self.entry.textChanged.connect(self.count_bytes)
        self.entry.returnPressed.connect(self.send)
        self.counter = QLabel()
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send)
        row = QHBoxLayout()
        row.addWidget(self.entry)
        row.addWidget(self.counter)
        row.addWidget(self.send_button)
        right = QWidget()
        col = QVBoxLayout(right)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.chat)
        col.addLayout(row)
        split = QSplitter()
        split.addWidget(self.convs)
        split.addWidget(right)
        split.setSizes([220, 780])

        # Nodes tab
        self.node_filter = QLineEdit()
        self.node_filter.setPlaceholderText("Search nodes (double-click one to message it)")
        self.node_filter.textChanged.connect(self.refresh_nodes)
        self.node_table = make_table(
            ["Name", "Short", "ID", "Last heard", "SNR (dB)", "Hops", "Battery"])
        self.node_table.setSortingEnabled(True)
        self.node_table.sortByColumn(3, Qt.AscendingOrder)
        self.node_table.cellDoubleClicked.connect(self.message_node)
        nodes_tab = QWidget()
        col = QVBoxLayout(nodes_tab)
        col.addWidget(self.node_filter)
        col.addWidget(self.node_table)

        # Monitor tab
        self.log = make_table(["Time", "From", "To", "Type", "SNR", "RSSI", "Detail"])

        self.tabs = QTabWidget()
        self.tabs.addTab(split, "Messages")
        self.tabs.addTab(nodes_tab, "Nodes")
        self.tabs.addTab(self.log, "Monitor")
        self.radar = Radar()
        self.prep = PrepTab(self.send_channel)
        self.prep.set_channels(self.channel_names)
        self.tabs.addTab(self.radar, "Radar")
        self.tabs.addTab(self.prep, "Status and net")
        self.bbs = BbsTab(Board(store.path), self.name_of)
        self.tabs.addTab(self.bbs, "BBS")
        self.range = RangeTab(self.range_ping)
        self.tabs.addTab(self.range, "Range test")
        self.trace = TraceTab(self.start_trace, self.name_of)
        self.tabs.addTab(self.trace, "Traceroute")
        self.alerts = AlertsTab(self.send_message, Path(store.path).parent / "warned.json")
        self.tabs.addTab(self.alerts, "Alerts")
        self.settings = SettingsTab(radio, lambda m: self.statusBar().showMessage(m, 15000))
        self.tabs.addTab(self.settings, "Settings")
        say = lambda m: self.statusBar().showMessage(m, 15000)
        self.node_tools = NodeTab(radio, store.path, self.name_of, say)
        self.tabs.addTab(self.node_tools, "Node tools")
        self.all_settings = AllSettingsTab(radio, say)
        self.tabs.addTab(self.all_settings, "All settings")
        self.tabs.addTab(HelpTab(VERSION, app_icon()), "Help")
        self.prefs_path = Path(store.path).parent / "prefs.json"
        self.saved_prefs = None
        bridge.traced.connect(lambda d: self.ready and self.trace.result(self.radio.my_id(), d))

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.addLayout(top)
        layout.addWidget(self.tabs)
        self.setCentralWidget(body)

        self.tray = QSystemTrayIcon(app_icon(), self)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

        bridge.connected.connect(self.on_connected)
        bridge.failed.connect(self.on_failed)
        bridge.lost.connect(self.on_lost)
        bridge.packet.connect(self.on_packet)
        bridge.ack.connect(self.on_ack)
        bridge.notice.connect(lambda m: self.statusBar().showMessage("Radio: " + m, 15000))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(5000)

        self.rebuild_conversations()
        self.set_ready(False)
        self.count_bytes()
        self.load_prefs()
        self.tick()

    # ---- connection -----------------------------------------------------
    def refresh_ports(self):
        ports = self.radio.ports()
        if self.picked and self.picked not in ports and os.path.exists(self.picked):
            ports.append(self.picked)  # typed with --port and not a USB port
        if ports != self.seen_ports:
            self.seen_ports = ports
            self.tried.clear()
            chosen = self.trying if self.ready else self.picked or self.port_box.currentText()
            self.port_box.clear()
            self.port_box.addItems(ports)
            if chosen in ports:
                self.port_box.setCurrentText(chosen)
        return ports

    def tick(self):
        self.save_prefs()
        ports = self.refresh_ports()
        if self.ready:
            names = dict(self.radio.channels())
            if names != self.channel_names:
                self.channel_names = names
                self.prep.set_channels(names)
                self.alerts.set_channels(names)
                self.rebuild_conversations()
            self.refresh_nodes()
            self.node_tools.update_nodes(self.radio.nodes())
            return
        if self.radio.busy or not self.want_connection:
            return
        if not ports:
            self.status.setText("No radio found. Plug it in with a data USB cable.")
            return
        port = self.next_port(ports)
        if port:
            self.start_connect(port)
        elif self.picked:
            self.status.setText(f"Waiting for {self.picked}, or pick another port")
        else:
            self.status.setText("No radio answered. Pick a port, or press Connect to retry.")

    def next_port(self, ports):
        if self.picked:
            return self.picked if self.picked in ports else None
        if self.last_radio:
            same = [p for p in ports if self.radio.ident(p) == self.last_radio["id"]]
            if same:  # keep to the known radio and leave other devices alone
                return self.last_radio["port"] if self.last_radio["port"] in same else same[0]
        return next((p for p in ports if p not in self.tried), None)

    def pick_port(self, port):
        if self.ready:
            if port == self.trying:
                return
            self.drop_link()
        self.picked = port
        self.want_connection = True
        self.tried.clear()
        self.tick()

    def drop_link(self):
        self.radio.close()
        self.set_ready(False)
        self.range.stop()

    def start_connect(self, port):
        self.trying = port
        self.port_box.setCurrentText(port)
        self.status.setText(f"Connecting to {port}…")
        self.connect_button.setText("Stop")
        self.radio.connect(port)

    def toggle_connection(self):
        if self.ready or (self.radio.busy and self.want_connection):
            self.want_connection = False
            if self.ready:
                self.drop_link()
                self.status.setText("Disconnected")
            else:
                self.connect_button.setText("Connect")
                self.status.setText("Stopped")
        else:
            self.want_connection = True
            self.tried.clear()
            self.tick()

    def set_ready(self, ready):
        self.ready = ready
        self.connect_button.setText("Disconnect" if ready else "Connect")
        for w in (self.entry, self.send_button, self.prep, self.range, self.trace):
            w.setEnabled(ready)
        for tab in (self.settings, self.node_tools, self.all_settings):
            tab.set_ready(ready)

    def on_connected(self, iface):
        if not self.want_connection or (self.picked and self.picked != self.trying):
            self.radio.close()  # stopped, or another port was picked meanwhile
            self.set_ready(False)
            self.tick()
            return
        self.last_radio = {"id": self.radio.ident(self.trying), "port": self.trying}
        self.picked = None  # from now on follow this radio, even if its port is renamed
        self.tried.clear()
        self.set_ready(True)
        self.channel_names = dict(self.radio.channels())
        self.prep.set_channels(self.channel_names)
        self.alerts.set_channels(self.channel_names)
        self.refresh_nodes()
        self.rebuild_conversations()
        self.settings.load()
        self.node_tools.load()
        self.all_settings.load()
        region = self.radio.region()
        me = self.name_of(self.radio.my_id())
        self.status.setText(f"Connected: {me}  |  region {region}")
        if region == "UNSET":
            self.statusBar().showMessage(
                "Region is not set, so the radio will not transmit. Open the Settings tab.")

    def on_failed(self, message):
        self.set_ready(False)
        if "ermission" in message:
            message = ("No permission for the port. In a terminal on this PC run: "
                       "sudo usermod -aG dialout $USER  then log out and back in.")
        elif "exclusively lock" in message:
            message = "Another program, or another copy of MeshDesk, is using that port."
        self.tried.add(self.trying)
        if self.want_connection:
            self.status.setText(f"Could not connect to {self.trying}")
        self.statusBar().showMessage(message)

    def on_lost(self, iface):
        if iface is not self.radio.iface or not self.ready:
            return
        self.radio.close()
        self.range.stop()
        self.set_ready(False)
        self.status.setText("Radio disconnected. Waiting for it to come back…")

    # ---- incoming -------------------------------------------------------
    def name_of(self, node_id):
        return self.names.get(node_id, node_id)

    def on_packet(self, packet, iface):
        if iface is not self.radio.iface:
            return
        decoded = packet.get("decoded", {})
        sender = packet.get("fromId") or "!%08x" % packet.get("from", 0)
        dest = packet.get("toId") or BROADCAST
        kind = decoded.get("portnum", "ENCRYPTED").replace("_APP", "").replace("_", " ").title()
        text = decoded.get("text", "")
        detail = text
        telemetry = decoded.get("telemetry", {})
        self.node_tools.heard(sender, telemetry)
        metrics = telemetry.get("deviceMetrics")
        if metrics:
            detail = ", ".join(f"{k} {v:.1f}" if isinstance(v, float) else f"{k} {v}"
                               for k, v in metrics.items())
        self.add_log([time.strftime("%H:%M:%S"), self.name_of(sender),
                      "All" if dest == BROADCAST else self.name_of(dest), kind,
                      str(packet.get("rxSnr", "")), str(packet.get("rxRssi", "")), detail])

        start = packet.get("hopStart")
        hops = None if start is None else start - packet.get("hopLimit", 0)
        self.range.heard(sender, packet.get("rxSnr"), packet.get("rxRssi"), hops)

        if decoded.get("portnum") != "TEXT_MESSAGE_APP" or not text:
            return
        mine = sender == self.radio.my_id()
        if mine:
            return
        conv = f"ch:{packet.get('channel', 0)}" if dest == BROADCAST else f"dm:{sender}"
        self.store.add(conv, self.name_of(sender), text)
        direct = dest == self.radio.my_id()
        channel = None if direct else packet.get("channel", 0)
        self.prep.check_in(sender, self.name_of(sender), channel,
                           packet.get("rxSnr"), hops, text)
        if direct and text.strip().lower() == "ping" and self.prep.auto_reply.isChecked():
            self.pong(sender, packet, hops)
        elif direct and self.bbs.enabled.isChecked():
            self.answer_bbs(sender, text)
        if self.speak.isChecked():
            self.say(f"{self.name_of(sender)} says {text}")
        if self.morse.isChecked():
            self.sound_morse(text)
        seen = conv == self.current and self.isActiveWindow() and self.tabs.currentIndex() == 0
        if not seen and conv != self.current:
            self.unread[conv] = self.unread.get(conv, 0) + 1
        self.rebuild_conversations()
        if conv == self.current:
            self.show_chat()
        if not seen and self.tray.isVisible():
            self.tray.showMessage(html.escape(self.name_of(sender)), html.escape(text), app_icon())

    def say(self, words):
        # A list and "--" so that text from the air is only ever spoken.
        subprocess.Popen(["spd-say", "--", words[:250]],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def sound_morse(self, words):
        if self.morse_proc and self.morse_proc.poll() is None:
            return  # still sending the last one
        path = Path(self.store.path).parent / "morse.wav"
        write_wav(path, words[:80])
        self.morse_proc = subprocess.Popen([self.player, str(path)],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def start_trace(self, node_id):
        if not self.ready or self.radio.region() == "UNSET":
            return False
        try:
            self.radio.traceroute(node_id)
        except Exception as e:
            self.statusBar().showMessage(f"Traceroute failed: {e}", 8000)
            return False
        return True

    def range_ping(self, node_id):
        if not self.ready or self.radio.region() == "UNSET":
            return False
        try:
            self.radio.send("Range test ping", node_id, 0, -1)  # not kept in history
        except Exception as e:
            self.statusBar().showMessage(f"Ping failed: {e}", 8000)
            return False
        return True

    def add_log(self, values):
        self.log.insertRow(0)
        for i, v in enumerate(values):
            self.log.setItem(0, i, QTableWidgetItem(v))
        if self.log.rowCount() > 1000:
            self.log.removeRow(1000)

    def on_ack(self, row, status):
        self.store.set_status(row, status)
        self.show_chat()

    # ---- nodes ----------------------------------------------------------
    def refresh_nodes(self):
        if not self.ready:
            return
        nodes = self.radio.nodes()
        for n in nodes:
            user = n.get("user", {})
            node_id = user.get("id") or "!%08x" % n["num"]
            self.names[node_id] = user.get("longName") or node_id
        wanted = self.node_filter.text().lower()
        t = self.node_table
        selected = t.item(t.currentRow(), 2).text() if t.currentRow() >= 0 else None
        t.setSortingEnabled(False)
        t.setRowCount(0)
        for n in nodes:
            user = n.get("user", {})
            node_id = user.get("id") or "!%08x" % n["num"]
            name, short = self.name_of(node_id), user.get("shortName", "")
            if wanted and wanted not in f"{name} {short} {node_id}".lower():
                continue
            heard = n.get("lastHeard", 0)
            snr, hops = n.get("snr"), n.get("hopsAway")
            batt = n.get("deviceMetrics", {}).get("batteryLevel")
            cells = [
                SortItem(name, name.lower()), SortItem(short, short.lower()),
                SortItem(node_id, node_id), SortItem(ago(heard), -heard),
                SortItem("" if snr is None else f"{snr:.1f}", -999 if snr is None else snr),
                SortItem("" if hops is None else str(hops), 99 if hops is None else hops),
                SortItem("" if batt is None else ("USB" if batt > 100 else f"{batt}%"),
                         -1 if batt is None else batt),
            ]
            r = t.rowCount()
            t.insertRow(r)
            for c, item in enumerate(cells):
                t.setItem(r, c, item)
        t.setSortingEnabled(True)
        me = self.radio.my_id()
        others = [(i, self.name_of(i)) for n in nodes
                  for i in [n.get("user", {}).get("id") or "!%08x" % n["num"]] if i != me]
        for tab in (self.range, self.trace, self.alerts):
            tab.set_stations(others)
        self.radar.home = next((position_of(n) for n in nodes
                                if (n.get("user", {}).get("id") or "!%08x" % n["num"]) == me), None)
        self.radar.blips = [
            (i, n.get("user", {}).get("shortName") or i[-4:], n.get("hopsAway"),
             n.get("snr"), n.get("lastHeard", 0), position_of(n))
            for n in nodes
            for i in [n.get("user", {}).get("id") or "!%08x" % n["num"]] if i != me]
        for r in range(t.rowCount()):
            if t.item(r, 2).text() == selected:
                t.selectRow(r)
        self.tabs.setTabText(1, f"Nodes ({len(nodes)})")

    def message_node(self, row, _column):
        node_id = self.node_table.item(row, 2).text()
        if self.ready and node_id == self.radio.my_id():
            return
        self.current = f"dm:{node_id}"
        self.rebuild_conversations()
        self.show_chat()
        self.tabs.setCurrentIndex(0)
        self.entry.setFocus()

    # ---- messages -------------------------------------------------------
    def conv_title(self, conv):
        kind, key = conv.split(":", 1)
        if kind == "ch":
            return "# " + self.channel_names.get(int(key), f"Channel {key}")
        return self.name_of(key)

    def rebuild_conversations(self):
        convs = [f"ch:{i}" for i in self.channel_names]
        for c in self.store.conversations() + [self.current]:
            if c not in convs:
                convs.append(c)
        self.convs.blockSignals(True)
        self.convs.clear()
        for c in convs:
            count = self.unread.get(c)
            item = QListWidgetItem(self.conv_title(c) + (f"  ({count} new)" if count else ""))
            item.setData(Qt.UserRole, c)
            self.convs.addItem(item)
            if c == self.current:
                self.convs.setCurrentItem(item)
        self.convs.blockSignals(False)

    def pick_conversation(self, item, _previous=None):
        if not item:
            return
        self.current = item.data(Qt.UserRole)
        self.unread.pop(self.current, None)
        item.setText(self.conv_title(self.current))
        self.show_chat()

    def show_chat(self):
        lines = []
        day = None
        for ts, sender, text, mine, status in self.store.history(self.current):
            date = time.strftime("%a %d %b %Y", time.localtime(ts))
            if date != day:
                day = date
                lines.append(f"<p align='center' style='color:gray'>{date}</p>")
            colour = "#2e9e5b" if mine else "#3b82c4"
            extra = f" <span style='color:gray'>[{html.escape(status)}]</span>" if status else ""
            lines.append(
                f"<p><span style='color:gray'>{time.strftime('%H:%M', time.localtime(ts))}</span> "
                f"<b style='color:{colour}'>{html.escape(sender)}</b>: "
                f"{html.escape(text)}{extra}</p>")
        self.chat.setHtml("".join(lines))
        bar = self.chat.verticalScrollBar()
        bar.setValue(bar.maximum())

    def count_bytes(self):
        used = len(self.entry.text().encode("utf-8"))
        self.counter.setText(f"{used}/{MAX_BYTES}")
        self.counter.setStyleSheet("color:red" if used > MAX_BYTES else "")

    def send(self):
        text = self.entry.text().strip()
        if not text or not self.ready:
            return
        if len(text.encode("utf-8")) > MAX_BYTES:
            self.statusBar().showMessage("Too long for one message. Please shorten it.", 8000)
            return
        if self.radio.region() == "UNSET":
            self.statusBar().showMessage("Set the region on the Settings tab first.", 8000)
            return
        if self.send_message(self.current, text):
            self.entry.clear()

    def send_message(self, conv, text):
        if not self.ready:
            return False
        if self.radio.region() == "UNSET":
            self.statusBar().showMessage("Set the region on the Settings tab first.", 8000)
            return False
        kind, key = conv.split(":", 1)
        dest, channel = (BROADCAST, int(key)) if kind == "ch" else (key, 0)
        row = self.store.add(conv, "Me", text, mine=True, status="sending")
        ok = True
        try:
            self.radio.send(text, dest, channel, row)
        except Exception as e:
            ok = False
            self.store.set_status(row, "failed")
            self.statusBar().showMessage(f"Send failed: {e}", 10000)
        self.rebuild_conversations()
        self.show_chat()
        return ok

    def send_channel(self, channel, text):
        ok = self.send_message(f"ch:{channel}", text)
        if ok:
            self.statusBar().showMessage(f"Sent: {text}", 8000)
        return ok

    def answer_bbs(self, sender, text):
        stations = {}
        for n in self.radio.nodes():
            user = n.get("user", {})
            if user.get("shortName") and user.get("id"):
                stations.setdefault(user["shortName"].lower(), []).append(user["id"])
        reply = self.bbs.board.handle(sender, self.name_of(sender), text, stations)
        if reply:
            self.send_message(f"dm:{sender}", reply)
            self.bbs.refresh()

    def pong(self, sender, packet, hops):
        if time.time() - self.pinged.get(sender, 0) < PING_GAP:
            return
        self.pinged[sender] = time.time()
        report = f"PONG: heard you at SNR {packet.get('rxSnr', '?')} dB, RSSI {packet.get('rxRssi', '?')}"
        if hops is not None:
            report += f", {hops} hops"
        self.send_message(f"dm:{sender}", report)

    # ---- extras ---------------------------------------------------------
    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export messages", str(Path.home() / "meshdesk-messages.csv"), "CSV (*.csv)")
        if path:
            self.store.export(path)

    # ---- remembered choices ---------------------------------------------
    def pref_widgets(self):
        a = self.alerts
        ticks = {"speak": self.speak, "morse": self.morse, "bbs": self.bbs.enabled,
                 "ping_reply": self.prep.auto_reply, "spots_on": a.spots_on,
                 "weather_on": a.weather_on}
        texts = {"prefix": a.prefix, "bands": a.bands, "modes": a.modes,
                 "location": self.prep.location}
        combos = {"spot_station": a.station, "weather_channel": a.channel}
        return ticks, texts, combos

    def load_prefs(self):
        try:
            prefs = json.loads(self.prefs_path.read_text())
        except (OSError, ValueError):
            return
        last = prefs.get("radio")
        if isinstance(last, dict) and {"id", "port"} <= last.keys():
            self.last_radio = last
        ticks, texts, combos = self.pref_widgets()
        for key, box in combos.items():
            if key in prefs:
                box.wanted = prefs[key]  # applied once the radio lists it
        for key, box in texts.items():
            if isinstance(prefs.get(key), str):
                box.setText(prefs[key])
        for key, box in ticks.items():
            if prefs.get(key) is True and (key not in ("speak", "morse") or box.isEnabled()):
                box.setChecked(True)

    def save_prefs(self):
        ticks, texts, combos = self.pref_widgets()
        prefs = {k: w.isChecked() for k, w in ticks.items()}
        prefs.update({k: w.text() for k, w in texts.items()})
        prefs["radio"] = self.last_radio
        for key, box in combos.items():
            wanted = getattr(box, "wanted", None)
            prefs[key] = box.currentData() if wanted is None else wanted
        if prefs != self.saved_prefs:
            try:
                self.prefs_path.write_text(json.dumps(prefs, indent=1))
                self.saved_prefs = prefs
            except OSError as e:
                self.statusBar().showMessage(f"Could not save your choices: {e}", 8000)

    def closeEvent(self, event):
        self.save_prefs()
        self.want_connection = False
        self.tray.hide()
        self.radio.close()
        event.accept()


def main():
    parser = argparse.ArgumentParser(description="Meshtastic desktop monitor and messenger")
    parser.add_argument("--port", help="serial port, e.g. /dev/ttyACM0 (default: auto)")
    parser.add_argument("--demo", action="store_true", help="pretend radio, nothing is transmitted")
    args = parser.parse_args()

    app = QApplication(sys.argv[:1])
    app.setApplicationName("MeshDesk")
    app.setDesktopFileName("meshdesk")
    data = DATA_DIR / "demo" if args.demo else DATA_DIR
    data.mkdir(parents=True, exist_ok=True)
    bridge = Bridge()
    if args.demo:
        from demo import DemoRadio
        radio = DemoRadio(bridge)
    else:
        radio = Radio(bridge)
    window = Window(radio, bridge, Store(data / "messages.db"), args.port)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
