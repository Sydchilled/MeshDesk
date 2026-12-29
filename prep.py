"""Quick status messages and net roll call."""

import csv
import time
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHeaderView, QLabel,
    QLineEdit, QPushButton, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

STATUSES = ["I'm OK", "Need help, not urgent", "Power is out here",
            "Heading home", "At the meeting point", "Radio check please"]
NET_CALL = "NET CHECK-IN: please reply with your name, location and status."


class PrepTab(QWidget):
    """send(channel_index, text) returns True if the message went to the radio."""

    def __init__(self, send):
        super().__init__()
        self.send = send
        self.net_open = False
        self.checked_in = {}

        self.channel = QComboBox()
        self.location = QLineEdit()
        self.location.setMaxLength(60)
        self.location.setPlaceholderText("Optional location or note, added to statuses")

        top = QHBoxLayout()
        top.addWidget(QLabel("Send on"))
        top.addWidget(self.channel)
        top.addWidget(self.location, 1)

        quick = QGroupBox("Quick status (one click sends)")
        grid = QGridLayout(quick)
        for i, text in enumerate(STATUSES):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, t=text: self.post(t))
            grid.addWidget(button, i // 3, i % 3)
        self.auto_reply = QCheckBox(
            "Answer a direct message saying PING with a signal report")

        net = QGroupBox("Net roll call")
        col = QVBoxLayout(net)
        row = QHBoxLayout()
        self.net_button = QPushButton("Start net")
        self.net_button.clicked.connect(self.toggle_net)
        export = QPushButton("Export roll call")
        export.clicked.connect(self.export)
        self.count = QLabel("Net closed")
        row.addWidget(self.net_button)
        row.addWidget(export)
        row.addWidget(self.count)
        row.addStretch()
        col.addLayout(row)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Time", "Station", "SNR", "Hops", "Message"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        col.addWidget(self.table)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(quick)
        layout.addWidget(self.auto_reply)
        layout.addWidget(net, 1)

    def set_channels(self, names):
        current = self.channel.currentData()
        self.channel.clear()
        for index, name in names.items():
            self.channel.addItem(name, index)
        self.channel.setCurrentIndex(max(0, self.channel.findData(current)))

    def _with_note(self, text):
        note = self.location.text().strip()
        full = f"{text} ({note})" if note else text
        return full.encode("utf-8")[:200].decode("utf-8", "ignore")

    def post(self, text):
        return self.send(self.channel.currentData() or 0, self._with_note(text))

    def toggle_net(self):
        if self.net_open:
            self.net_open = False
        else:
            if not self.send(self.channel.currentData() or 0, NET_CALL):
                return
            self.net_open = True
            self.net_channel = self.channel.currentData() or 0
            self.checked_in = {}
            self.table.setRowCount(0)
        self.net_button.setText("Close net" if self.net_open else "Start net")
        self._show_count()

    def _show_count(self):
        state = "Net open" if self.net_open else "Net closed"
        self.count.setText(f"{state}: {len(self.checked_in)} checked in")

    def check_in(self, node_id, name, channel, snr, hops, text):
        """channel is None for a direct message."""
        if not self.net_open or channel not in (None, self.net_channel):
            return
        if node_id not in self.checked_in:
            self.checked_in[node_id] = self.table.rowCount()
            self.table.insertRow(self.checked_in[node_id])
        row = self.checked_in[node_id]
        values = [time.strftime("%H:%M:%S"), name, "" if snr is None else str(snr),
                  "" if hops is None else str(hops), text]
        for c, v in enumerate(values):
            self.table.setItem(row, c, QTableWidgetItem(v))
        self._show_count()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export roll call", str(Path.home() / "net-rollcall.csv"), "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(["time", "station", "snr", "hops", "message"])
            for r in range(self.table.rowCount()):
                values = [self.table.item(r, c).text() for c in range(5)]
                # SNR may be negative; only text from the air needs defusing.
                for c in (1, 4):
                    if values[c][:1] in "=+-@\t\r":
                        values[c] = "'" + values[c]
                out.writerow(values)
