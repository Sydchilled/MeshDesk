"""Node tools tab: the jobs a fixed or solar node such as the ThinkNode M6 needs."""

import base64
import json
import sqlite3
import time
from pathlib import Path

from google.protobuf.json_format import MessageToDict, ParseDict
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from settings import radio_ids

# Position precision is the number of bits of the position that are shared.
PRECISION = [(0, "Do not share position"), (11, "Within about 12 km"), (13, "Within about 3 km"),
             (15, "Within about 700 m"), (32, "Exact")]
SECRETS = {"network": "wifi_psk", "mqtt": "password"}  # never written to a backup
NO_BACKUP = {"version", "security"}


def make_backup(iface):
    """Settings as a plain dictionary, with keys and passwords left out."""
    node = iface.localNode
    out = {}
    for group, config in (("config", node.localConfig), ("module", node.moduleConfig)):
        out[group] = {}
        for field in config.DESCRIPTOR.fields:
            if field.name in NO_BACKUP or field.message_type is None:
                continue
            data = MessageToDict(getattr(config, field.name), preserving_proto_field_name=True)
            data.pop(SECRETS.get(field.name, ""), None)
            out[group][field.name] = data
    return out


def restore_backup(iface, data):
    """Put a backup back. Everything is checked before anything is written."""
    node = iface.localNode
    changes = []
    for group, config in (("config", node.localConfig), ("module", node.moduleConfig)):
        for name, values in data[group].items():
            if name in NO_BACKUP or name not in config.DESCRIPTOR.fields_by_name:
                continue
            current = getattr(config, name)
            new = ParseDict(values, type(current)(), ignore_unknown_fields=True)
            secret = SECRETS.get(name)
            if secret:
                setattr(new, secret, getattr(current, secret))
            if new != current:
                changes.append((name, current, new))
    if changes:
        node.beginSettingsTransaction()
        for name, current, new in changes:
            if name in ("statusmessage", "tak"):
                continue  # the library cannot write these
            current.CopyFrom(new)
            node.writeConfig(name)
        node.commitSettingsTransaction()
    return [name for name, _, _ in changes]


class History(QWidget):
    """Battery level over time."""

    def __init__(self):
        super().__init__()
        self.points = []  # (time, percent, volts)
        self.setMinimumHeight(180)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width() - 50, self.height() - 30
        p.setPen(QColor("gray"))
        for percent in (0, 50, 100):
            y = 10 + h * (1 - percent / 100)
            p.drawLine(40, int(y), 40 + w, int(y))
            p.drawText(2, int(y) + 4, f"{percent}%")
        if not self.points:
            p.drawText(self.rect(), Qt.AlignCenter, "No battery reports heard yet")
            return
        first, last = self.points[0][0], self.points[-1][0]
        span = max(last - first, 1)
        spots = [QPointF(40 + w * (t - first) / span, 10 + h * (1 - min(v, 100) / 100))
                 for t, v, _ in self.points]
        p.setPen(QPen(QColor("#2e9e5b"), 2))
        for a, b in zip(spots, spots[1:]):
            p.drawLine(a, b)
        p.drawEllipse(spots[-1], 3, 3)
        p.setPen(QColor("gray"))
        stamp = lambda t: time.strftime("%d %b %H:%M", time.localtime(t))
        p.drawText(40, self.height() - 4, stamp(first))
        p.drawText(self.width() - 100, self.height() - 4, stamp(last))


class NodeTab(QScrollArea):
    def __init__(self, radio, db_path, name_of, notify):
        super().__init__()
        self.radio, self.name_of, self.notify = radio, name_of, notify
        self.db = sqlite3.connect(db_path)
        self.db.execute("CREATE TABLE IF NOT EXISTS battery (ts REAL, node TEXT,"
                        " level INTEGER, volts REAL)")
        self.db.commit()
        self.sensors = {}
        self.setWidgetResizable(True)
        self.body = QWidget()
        layout = QVBoxLayout(self.body)

        form = self._group(layout, "This radio")
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow(self.info)
        self._button(form, "Refresh", self.load)

        form = self._group(layout, "Set up as an outdoor relay (M6 up high)")
        form.addRow(self._text("Sets the role to CLIENT_BASE: it gives priority to messages "
                               "to and from your favourite radios. Then add your M2 as a "
                               "favourite below."))
        self._button(form, "Set up as my base relay", self.base_setup)

        form = self._group(layout, "Favourites and ignored radios")
        self.who = QComboBox()
        form.addRow("Radio", self.who)
        row = QHBoxLayout()
        for text, method in (("Add favourite", "setFavorite"), ("Remove favourite", "removeFavorite"),
                             ("Ignore", "setIgnored"), ("Stop ignoring", "removeIgnored")):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, m=method: self.mark(m))
            row.addWidget(button)
        form.addRow(row)
        self.marked = self._text("")
        form.addRow(self.marked)

        form = self._group(layout, "Position")
        form.addRow(self._text("Position is sent over the air. Do not share an exact home "
                               "position unless you mean to."))
        self.precision = QComboBox()
        for bits, label in PRECISION:
            self.precision.addItem(label, bits)
        form.addRow("Shared on main channel", self.precision)
        self._button(form, "Save sharing", self.save_precision)
        self.lat, self.lon, self.alt = QLineEdit(), QLineEdit(), QLineEdit()
        self.lat.setPlaceholderText("e.g. 51.500")
        self.lon.setPlaceholderText("e.g. -0.120")
        self.alt.setPlaceholderText("metres above sea level (optional)")
        form.addRow("Latitude", self.lat)
        form.addRow("Longitude", self.lon)
        form.addRow("Height", self.alt)
        self._button(form, "Fix this position (for a node that never moves)", self.fix_position)
        self._button(form, "Remove fixed position (use GPS)", self.unfix_position)

        form = self._group(layout, "Phone pairing code")
        self.pin = QLineEdit()
        self.pin.setMaxLength(6)
        self.pin.setEchoMode(QLineEdit.Password)
        self.pin.setPlaceholderText("six digits, not 123456")
        form.addRow("New code", self.pin)
        self._button(form, "Set code", self.set_pin)

        form = self._group(layout, "Manage this radio from another one")
        form.addRow(self._text("Plug in the M6, pick your M2 here and allow it. You can then "
                               "change the M6's settings over the air from a phone joined to "
                               "the M2. Only ever pick a radio you own."))
        self.admin = QComboBox()
        form.addRow("Allow", self.admin)
        self._button(form, "Allow this radio to manage", self.allow_admin)
        self._button(form, "Remove all remote managers", self.clear_admin)

        form = self._group(layout, "Battery history (for solar nodes)")
        self.battery_of = QComboBox()
        self.battery_of.currentIndexChanged.connect(self.draw)
        form.addRow("Radio", self.battery_of)
        self.latest = self._text("")
        form.addRow(self.latest)
        self.graph = History()
        form.addRow(self.graph)

        form = self._group(layout, "Sensors heard (temperature and so on)")
        self.sensor_text = self._text("Nothing heard yet. To switch a sensor plugged into this "
                                      "radio on, use All settings > telemetry.")
        form.addRow(self.sensor_text)

        form = self._group(layout, "Backup and restart")
        form.addRow(self._text("Backups leave out security keys and passwords, and do not "
                               "include channels."))
        self._button(form, "Back up settings to a file", self.backup)
        self._button(form, "Restore settings from a file", self.restore)
        self._button(form, "Restart radio", lambda: self.command(
            "Restart the radio now?", "reboot", "Restarting."))
        self._button(form, "Shut radio down", lambda: self.command(
            "Shut down? Someone must press the button on the radio to start it again.",
            "shutdown", "Shutting down."))
        self._button(form, "Clear the radio's list of heard nodes", lambda: self.command(
            "Clear the node list, including favourites?", "resetNodeDb", "Node list cleared."))

        layout.addStretch()
        self.setWidget(self.body)

    @staticmethod
    def _group(layout, title):
        box = QGroupBox(title)
        layout.addWidget(box)
        return QFormLayout(box)

    @staticmethod
    def _text(words):
        label = QLabel(words)
        label.setTextFormat(Qt.PlainText)
        label.setWordWrap(True)
        return label

    @staticmethod
    def _button(form, text, action):
        button = QPushButton(text)
        button.clicked.connect(lambda _=False: action())
        form.addRow(button)

    def set_ready(self, ready):
        self.body.setEnabled(ready)

    def ask(self, question):
        return QMessageBox.question(self, "MeshDesk", question) == QMessageBox.Yes

    def apply(self, action, done):
        try:
            action()
        except BaseException as e:  # the library can raise SystemExit
            QMessageBox.warning(self, "MeshDesk", f"Could not do that: {e}")
            return False
        self.notify(done)
        return True

    # ---- what is shown ----------------------------------------------------
    def mine(self):
        iface = self.radio.iface
        return (iface.nodesByNum or {}).get(iface.myInfo.my_node_num, {})

    def load(self):
        if not self.radio.iface:
            return
        iface = self.radio.iface
        me = self.mine()
        metrics = me.get("deviceMetrics", {})
        meta = getattr(iface, "metadata", None)
        lines = [f"Model: {me.get('user', {}).get('hwModel', 'unknown')}",
                 f"Firmware: {getattr(meta, 'firmware_version', '') or 'unknown'}"]
        for key, label, unit in (("batteryLevel", "Battery", "%"), ("voltage", "Voltage", " V"),
                                 ("channelUtilization", "Channel busy", "%"),
                                 ("airUtilTx", "Your airtime", "%")):
            if key in metrics:
                value = metrics[key]
                if key == "batteryLevel" and value > 100:
                    lines.append("Battery: on USB power")
                    continue
                lines.append(f"{label}: {value:.1f}{unit}" if isinstance(value, float)
                             else f"{label}: {value}{unit}")
        network = iface.localNode.localConfig.network
        lines.append(radio_ids(iface, network.wifi_ssid, network.wifi_enabled))
        self.info.setText("\n".join(lines))
        channel = iface.localNode.channels[0]
        bits = channel.settings.module_settings.position_precision
        self.precision.setCurrentIndex(self.precision.findData(bits))  # blank if another value
        self.update_nodes(list((iface.nodesByNum or {}).values()))

    def update_nodes(self, nodes):
        if not self.radio.iface:
            return
        my_num = self.radio.iface.myInfo.my_node_num
        everyone = [(n.get("user", {}).get("id") or "!%08x" % n["num"], n) for n in nodes]
        others = [(i, n) for i, n in everyone if n["num"] != my_num]
        for box, rows in ((self.who, others), (self.admin, others), (self.battery_of, everyone)):
            wanted = [i for i, _ in rows]
            if wanted == [box.itemData(k) for k in range(box.count())]:
                continue
            chosen = box.currentData()
            box.blockSignals(True)
            box.clear()
            for node_id, _ in rows:
                box.addItem(self.name_of(node_id), node_id)
            box.setCurrentIndex(max(box.findData(chosen), 0))
            box.blockSignals(False)
        names = lambda key: ", ".join(self.name_of(i) for i, n in others if n.get(key)) or "none"
        self.marked.setText(f"Favourites: {names('isFavorite')}\nIgnored: {names('isIgnored')}")
        self.draw()

    def heard(self, sender, telemetry):
        metrics = telemetry.get("deviceMetrics", {})
        if "batteryLevel" in metrics:
            self.db.execute("INSERT INTO battery VALUES (?,?,?,?)", (
                time.time(), sender, int(metrics["batteryLevel"]), metrics.get("voltage")))
            self.db.commit()
            self.draw()
        env = telemetry.get("environmentMetrics")
        if env:
            values = ", ".join(f"{k} {v:.1f}" if isinstance(v, float) else f"{k} {v}"
                               for k, v in env.items())
            self.sensors[sender] = f"{time.strftime('%H:%M')}  {self.name_of(sender)}: {values}"
            self.sensor_text.setText("\n".join(self.sensors.values()))

    def draw(self):
        rows = self.db.execute(
            "SELECT ts, level, volts FROM battery WHERE node=? ORDER BY ts DESC LIMIT 2000",
            (self.battery_of.currentData(),)).fetchall()[::-1]
        self.graph.points = rows
        self.graph.update()
        if not rows:
            self.latest.setText("")
            return
        _, level, volts = rows[-1]
        text = "On USB power" if level > 100 else f"Latest: {level}%"
        self.latest.setText(text + (f", {volts:.2f} V" if volts else ""))

    # ---- changes ----------------------------------------------------------
    def base_setup(self):
        if not self.ask("Set this radio's role to CLIENT_BASE? It may restart."):
            return

        def change():
            from meshtastic.protobuf import config_pb2
            node = self.radio.iface.localNode
            device = node.localConfig.device
            device.role = config_pb2.Config.DeviceConfig.Role.CLIENT_BASE
            device.rebroadcast_mode = config_pb2.Config.DeviceConfig.RebroadcastMode.ALL
            node.writeConfig("device")
        self.apply(change, "Set as base relay. Now add your other radio as a favourite.")

    def mark(self, method):
        node_id = self.who.currentData()
        if not node_id:
            return
        key = "isFavorite" if "Favorite" in method else "isIgnored"

        def change():
            getattr(self.radio.iface.localNode, method)(node_id)
            for n in self.radio.iface.nodesByNum.values():
                if (n.get("user", {}).get("id") or "!%08x" % n["num"]) == node_id:
                    n[key] = method.startswith("set")
        if self.apply(change, "Saved on the radio."):
            self.update_nodes(list(self.radio.iface.nodesByNum.values()))

    def save_precision(self):
        bits = self.precision.currentData()
        if bits is None:
            return
        if bits == 32 and not self.ask("Share your exact position with everyone on the channel?"):
            return

        def change():
            node = self.radio.iface.localNode
            node.channels[0].settings.module_settings.position_precision = bits
            node.writeChannel(0)
        self.apply(change, "Position sharing saved.")

    def fix_position(self):
        try:
            lat, lon = float(self.lat.text()), float(self.lon.text())
            alt = int(float(self.alt.text() or 0))
            if not (-90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon)):
                raise ValueError
        except (ValueError, OverflowError):
            self.notify("Enter latitude and longitude as decimal numbers.")
            return
        self.apply(lambda: self.radio.iface.localNode.setFixedPosition(lat, lon, alt),
                   "Fixed position set.")

    def unfix_position(self):
        self.apply(self.radio.iface.localNode.removeFixedPosition, "Fixed position removed.")

    def set_pin(self):
        text = self.pin.text()
        if not (len(text) == 6 and text.isascii() and text.isdigit()
                and text[0] != "0" and text != "123456"):
            self.notify("Use six digits, not starting with 0 and not 123456.")
            return

        def change():
            from meshtastic.protobuf import config_pb2
            node = self.radio.iface.localNode
            node.localConfig.bluetooth.mode = config_pb2.Config.BluetoothConfig.PairingMode.FIXED_PIN
            node.localConfig.bluetooth.fixed_pin = int(text)
            node.writeConfig("bluetooth")
        if self.apply(change, "Pairing code changed. The radio may restart."):
            self.pin.clear()

    def allow_admin(self):
        node_id = self.admin.currentData()
        user = next((n.get("user", {}) for n in self.radio.iface.nodesByNum.values()
                     if n.get("user", {}).get("id") == node_id), {})
        if not user.get("publicKey"):
            self.notify("That radio's key has not been heard yet. Leave both on for a while.")
            return
        if not self.ask(f"Let '{self.name_of(node_id)}' ({node_id}) change every setting on "
                        "this radio? Only say yes if you own it."):
            return

        def change():
            node = self.radio.iface.localNode
            key = base64.b64decode(user["publicKey"])
            keys = node.localConfig.security.admin_key
            if key in keys:
                return
            if len(keys) >= 3:
                raise RuntimeError("three managers is the most; remove them first")
            keys.append(key)
            node.writeConfig("security")
        self.apply(change, "That radio can now manage this one.")

    def clear_admin(self):
        if not self.ask("Remove every remote manager from this radio?"):
            return

        def change():
            node = self.radio.iface.localNode
            del node.localConfig.security.admin_key[:]
            node.writeConfig("security")
        self.apply(change, "Remote managers removed.")

    def command(self, question, method, done):
        if self.ask(question):
            self.apply(getattr(self.radio.iface.localNode, method), done)

    def backup(self):
        folder = Path(self.db.execute("PRAGMA database_list").fetchone()[2]).parent
        default = folder / time.strftime("radio-settings-%Y-%m-%d-%H%M.json")
        path, _ = QFileDialog.getSaveFileName(self, "Back up settings", str(default), "JSON (*.json)")
        if path:
            self.apply(lambda: Path(path).write_text(
                json.dumps(make_backup(self.radio.iface), indent=1)), "Settings backed up.")

    def restore(self):
        folder = Path(self.db.execute("PRAGMA database_list").fetchone()[2]).parent
        path, _ = QFileDialog.getOpenFileName(self, "Restore settings", str(folder), "JSON (*.json)")
        if path and self.ask("Replace the radio's settings with the ones in this file? "
                             "Only use a file you made yourself."):
            self.apply(lambda: restore_backup(
                self.radio.iface, json.loads(Path(path).read_text())),
                "Settings restored. The radio may restart.")
