"""Range test: log how well one station is heard while it moves about."""

import csv
import time
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

HEADERS = ["Time", "Where", "SNR", "RSSI", "Hops"]


class Graph(QWidget):
    """SNR of each packet. Green was heard direct, grey came through a relay."""

    TOP, BOTTOM = 12.0, -22.0

    def __init__(self):
        super().__init__()
        self.points = []  # (snr, direct)
        self.setMinimumHeight(180)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#06130b"))
        left, height, width = 40, self.height() - 20, self.width() - 55

        def y(snr):
            snr = min(self.TOP, max(self.BOTTOM, snr))
            return 10 + height * (self.TOP - snr) / (self.TOP - self.BOTTOM)

        for snr in (10, 0, -10, -20):
            p.setPen(QPen(QColor(40, 110, 70), 1))
            p.drawLine(QPointF(left, y(snr)), QPointF(left + width, y(snr)))
            p.setPen(QColor(90, 200, 130))
            p.drawText(6, int(y(snr)) + 4, f"{snr}")
        points = self.points[-100:]
        step = width / max(1, len(points) - 1)
        for i, (snr, direct) in enumerate(points):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(90, 255, 150) if direct else QColor(150, 150, 150))
            p.drawEllipse(QPointF(left + i * step, y(snr)), 4, 4)


class RangeTab(QWidget):
    """ping(node_id) sends one test message and returns True if it went."""

    def __init__(self, ping):
        super().__init__()
        self.ping = ping
        self.running = False
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.send_ping)

        self.station = QComboBox()
        self.station.setMinimumWidth(180)
        self.every = QSpinBox()
        self.every.setRange(0, 600)
        self.every.setValue(0)
        self.every.setSpecialValueText("off")
        self.every.setSuffix(" s")
        self.every.editingFinished.connect(self._limit)
        self.where = QLineEdit()
        self.where.setPlaceholderText("Where the other station is now, e.g. end of the road")
        self.button = QPushButton("Start test")
        self.button.clicked.connect(self.toggle)
        export = QPushButton("Export")
        export.clicked.connect(self.export)

        top = QHBoxLayout()
        for w in (QLabel("Station"), self.station, QLabel("Ping every"), self.every,
                  self.button, export):
            top.addWidget(w)
        top.addStretch()
        self.summary = QLabel("Pick the station you are testing with, then Start.")
        self.graph = Graph()
        self.table = QTableWidget(0, len(HEADERS))
        self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.where)
        layout.addWidget(self.summary)
        layout.addWidget(self.graph)
        layout.addWidget(self.table, 1)

    def _limit(self):
        if 0 < self.every.value() < 60:  # protect airtime
            self.every.setValue(60)

    def set_stations(self, stations):
        """stations: list of (node_id, name)."""
        if self.running:
            return
        current = self.station.currentData()
        self.station.clear()
        for node_id, name in sorted(stations, key=lambda s: s[1].lower()):
            self.station.addItem(name, node_id)
        self.station.setCurrentIndex(max(0, self.station.findData(current)))

    def toggle(self):
        if self.running:
            self.stop()
            return
        if not self.station.currentData():
            return
        self._limit()
        self.running = True
        self.table.setRowCount(0)
        self.graph.points = []
        self.graph.update()
        self.button.setText("Stop test")
        self.station.setEnabled(False)
        self.every.setEnabled(False)
        self.summary.setText("Waiting to hear the station…")
        if self.every.value():
            self.timer.start(self.every.value() * 1000)
            self.send_ping()

    def stop(self):
        self.running = False
        self.timer.stop()
        self.button.setText("Start test")
        self.station.setEnabled(True)
        self.every.setEnabled(True)

    def send_ping(self):
        if not self.ping(self.station.currentData()):
            self.stop()
            self.summary.setText("Test stopped: the ping could not be sent.")

    def heard(self, node_id, snr, rssi, hops):
        if not self.running or node_id != self.station.currentData() or snr is None:
            return
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [time.strftime("%H:%M:%S"), self.where.text().strip(), str(snr),
                  "" if rssi is None else str(rssi), "" if hops is None else str(hops)]
        for c, v in enumerate(values):
            self.table.setItem(row, c, QTableWidgetItem(v))
        self.table.scrollToBottom()
        self.graph.points.append((snr, not hops))
        self.graph.update()
        direct = [s for s, d in self.graph.points if d]
        text = f"{row + 1} packets heard"
        if direct:
            text += f"  |  direct: best {max(direct)} dB, worst {min(direct)} dB"
        self.summary.setText(text)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export range test", str(Path.home() / "range-test.csv"), "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f)
            out.writerow(HEADERS)
            for r in range(self.table.rowCount()):
                values = [self.table.item(r, c).text() for c in range(len(HEADERS))]
                if values[1][:1] in "=+-@\t\r":
                    values[1] = "'" + values[1]
                out.writerow(values)
