"""Settings tab: everything about the radio that most people need to change."""

import base64

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

ROLES = [("CLIENT", "Client (normal, relays others)"),
         ("CLIENT_MUTE", "Client mute (does not relay)"),
         ("CLIENT_BASE", "Client base (home relay, favours your radios)"),
         ("ROUTER_LATE", "Router late (fills a dead spot)"),
         ("ROUTER", "Router (high site only)")]


def qr_pixmap(text, size=260):
    import qrcode
    code = qrcode.QRCode(border=4)
    code.add_data(text)
    code.make(fit=True)
    matrix = code.get_matrix()
    image = QImage(size, size, QImage.Format_RGB32)
    image.fill(QColor("white"))
    cell = size / len(matrix)
    p = QPainter(image)
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                p.fillRect(QRectF(x * cell, y * cell, cell, cell), QColor("black"))
    p.end()
    return QPixmap.fromImage(image)


def radio_ids(iface, ssid="", wifi_on=False):
    """The names and addresses to look for on a phone or a router, as lines of text."""
    num = iface.myInfo.my_node_num
    user = (iface.nodesByNum or {}).get(num, {}).get("user", {})
    try:
        mac = base64.b64decode(user.get("macaddr") or "", validate=True)
    except ValueError:
        mac = b""
    if len(mac) != 6:
        mac = b""
    # The firmware uses the last two bytes of the address; the node ID ends the same way.
    tail = mac[-2:].hex() if mac else "%04x" % (num & 0xffff)
    short = user.get("shortName") or ""
    name = f"Meshtastic_{tail}" if short in ("", tail) else f"{short}_{tail}"
    meta = getattr(iface, "metadata", None)
    has_wifi = getattr(meta, "hasWifi", None) if meta else None
    show = lambda b: ":".join("%02X" % x for x in b)
    lines = [f"Node ID: !{num:08x}", f"Bluetooth name: {name}"]
    if mac and has_wifi is not None:
        # ESP32 radios use the base address for Wi-Fi and base + 2 for Bluetooth.
        bt = mac[:5] + bytes([(mac[5] + 2) & 0xff]) if has_wifi else mac
        lines.append(f"Bluetooth address: {show(bt)}")
    if has_wifi is False:
        lines.append("Wi-Fi: this radio has none")
    else:
        if mac and has_wifi:
            lines.append(f"Wi-Fi address (MAC): {show(mac)}")
        lines.append(f"Wi-Fi name on your router: Meshtastic-{tail}")
        lines.append("Wi-Fi: " + (f"on, joins {ssid or '(no network set)'}" if wifi_on else "off"))
    return "\n".join(lines)


class SettingsTab(QScrollArea):
    def __init__(self, radio, notify):
        super().__init__()
        self.radio, self.notify = radio, notify
        self.setWidgetResizable(True)
        self.body = QWidget()
        layout = QVBoxLayout(self.body)

        box, form = self._group(layout, "Your node")
        self.long_name = QLineEdit()
        self.long_name.setMaxLength(36)
        self.short_name = QLineEdit()
        self.short_name.setMaxLength(4)
        form.addRow("Long name", self.long_name)
        form.addRow("Short name (4)", self.short_name)
        self._button(form, "Save names", self.save_names)

        box, form = self._group(layout, "Radio")
        self.region = QLabel()
        form.addRow("Region", self.region)
        self.eu = self._button(form, "Set region to EU_868 (UK)", self.set_region)
        self.role = QComboBox()
        for value, label in ROLES:
            self.role.addItem(label, value)
        self.hops = QSpinBox()
        self.hops.setRange(1, 7)
        form.addRow("Role", self.role)
        form.addRow("Hop limit (3 is normal)", self.hops)
        self._button(form, "Save radio settings", self.save_lora)

        box, form = self._group(layout, "Phone and Wi-Fi")
        self.bluetooth = QCheckBox("Bluetooth on (for the phone app)")
        self.wifi = QCheckBox("Wi-Fi on (this switches Bluetooth off)")
        self.ssid = QLineEdit()
        self.ssid.setMaxLength(32)
        self.password = QLineEdit()
        self.password.setMaxLength(64)
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("leave empty to keep the current one")
        self.ids = QLabel()
        self.ids.setTextFormat(Qt.PlainText)
        self.ids.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow(self.ids)
        form.addRow(self.bluetooth)
        form.addRow(self.wifi)
        form.addRow("Wi-Fi name", self.ssid)
        form.addRow("Wi-Fi password", self.password)
        self._button(form, "Save connection settings", self.save_links)

        box, form = self._group(layout, "Private channel")
        self.channels = QLabel()
        self.channels.setTextFormat(Qt.PlainText)
        self.new_channel = QLineEdit()
        self.new_channel.setMaxLength(11)
        self.new_channel.setPlaceholderText("Name, e.g. Friends")
        form.addRow("Channels now", self.channels)
        form.addRow("New channel", self.new_channel)
        self._button(form, "Create private channel", self.create_channel)
        self._button(form, "Show share code", self.share)
        self.qr = QLabel()
        self.link = QLineEdit()
        self.link.setReadOnly(True)
        self.warning = QLabel("Anyone who has this code or link can read and send on your "
                              "channels. Only show it to friends.")
        self.warning.setWordWrap(True)
        for w in (self.warning, self.qr, self.link):
            form.addRow(w)
            w.hide()

        reload_button = QPushButton("Reload from radio")
        reload_button.clicked.connect(self.load)
        layout.addWidget(reload_button)
        layout.addStretch()
        self.setWidget(self.body)

    @staticmethod
    def _group(layout, title):
        box = QGroupBox(title)
        layout.addWidget(box)
        return box, QFormLayout(box)

    @staticmethod
    def _button(form, text, action):
        button = QPushButton(text)
        button.clicked.connect(lambda _=False: action())
        form.addRow(button)
        return button

    def set_ready(self, ready):
        self.body.setEnabled(ready)
        if not ready:
            for w in (self.warning, self.qr, self.link):
                w.hide()

    def load(self):
        try:
            s = self.radio.settings()
        except Exception as e:
            self.notify(f"Could not read the radio settings: {e}")
            return
        self.long_name.setText(s["long_name"])
        self.short_name.setText(s["short_name"])
        self.region.setText(s["region"])
        self.eu.setEnabled(s["region"] != "EU_868")
        self.role.setCurrentIndex(self.role.findData(s["role"]))  # blank if another role
        self.hops.setValue(s["hops"])
        self.bluetooth.setChecked(s["bluetooth"])
        self.wifi.setChecked(s["wifi"])
        self.ssid.setText(s["ssid"])
        self.password.clear()
        iface = getattr(self.radio, "iface", None)
        self.ids.setText(radio_ids(iface, s["ssid"], s["wifi"]) if iface else "")
        self.channels.setText(", ".join(name for _, name in self.radio.channels()))

    def _apply(self, action, done):
        try:
            action()
        except BaseException as e:  # the library can raise SystemExit
            QMessageBox.warning(self, "MeshDesk", f"Could not change the radio: {e}")
            return False
        self.notify(done)
        return True

    def save_names(self):
        self._apply(lambda: self.radio.set_owner(self.long_name.text().strip() or None,
                                                 self.short_name.text().strip() or None),
                    "Names saved. The radio may restart.")

    def set_region(self):
        self._apply(self.radio.set_region_eu868, "Region set. The radio will restart.")

    def save_lora(self):
        if self.role.currentData() in ("ROUTER", "ROUTER_LATE") and QMessageBox.question(
                self, "MeshDesk", "Router roles can harm the mesh unless the radio is at a "
                "well chosen high site. Carry on?") != QMessageBox.Yes:
            return
        self._apply(lambda: self.radio.set_lora(self.role.currentData(), self.hops.value()),
                    "Radio settings saved. The radio may restart.")

    def save_links(self):
        if self.wifi.isChecked() and not self.ssid.text().strip():
            QMessageBox.warning(self, "MeshDesk", "Enter the Wi-Fi name first.")
            return
        if self.wifi.isChecked() or not self.bluetooth.isChecked():
            answer = QMessageBox.question(
                self, "MeshDesk", "Your phone will no longer connect by Bluetooth. Carry on?")
            if answer != QMessageBox.Yes:
                return
        self._apply(lambda: self.radio.set_links(
            self.bluetooth.isChecked(), self.wifi.isChecked(),
            self.ssid.text().strip(), self.password.text()),
            "Connection settings saved. The radio will restart.")
        self.password.clear()

    def create_channel(self):
        name = self.new_channel.text().strip()
        if not name or len(name.encode()) > 11:
            self.notify("Give the channel a short name (11 characters or fewer).")
            return
        if name.lower() == "admin" or name in [n for _, n in self.radio.channels()]:
            self.notify("Choose a different channel name.")
            return
        if self._apply(lambda: self.radio.add_channel(name),
                       f"Channel {name} created. Use Show share code to invite friends."):
            self.new_channel.clear()
            self.channels.setText(", ".join(n for _, n in self.radio.channels()))

    def share(self):
        def show():
            url = self.radio.share_url()
            self.link.setText(url)
            self.qr.setPixmap(qr_pixmap(url))
        if self._apply(show, "Scan the code with the Meshtastic phone app."):
            for w in (self.warning, self.qr, self.link):
                w.show()
