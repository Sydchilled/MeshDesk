"""Traceroute map: which nodes a message passes through, there and back."""

import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

WAIT = 30  # the radio only allows one traceroute in this many seconds
UNKNOWN_SNR = -128


def legs(route, snrs):
    """route is a list of node IDs; snrs are quarter-dB, one per hop."""
    values = [None if i >= len(snrs) or snrs[i] == UNKNOWN_SNR else snrs[i] / 4
              for i in range(len(route) - 1)]
    return route, values


class Map(QWidget):
    def __init__(self):
        super().__init__()
        self.paths = []  # (title, names, snrs)
        self.setMinimumHeight(260)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#06130b"))
        for line, (title, names, snrs) in enumerate(self.paths):
            y = 70 + line * 120
            p.setPen(QColor(90, 200, 130))
            p.drawText(12, y - 42, title)
            step = (self.width() - 140) / max(1, len(names) - 1)
            points = [QPointF(70 + i * step, y) for i in range(len(names))]
            for i, snr in enumerate(snrs):
                p.setPen(QPen(QColor(60, 255, 130), 2))
                p.drawLine(points[i], points[i + 1])
                p.setPen(QColor(200, 255, 220))
                p.drawText(QRectF(points[i].x(), y - 22, step, 16), Qt.AlignCenter,
                           "? dB" if snr is None else f"{snr:g} dB")
            for point, name in zip(points, names):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(90, 255, 150))
                p.drawEllipse(point, 9, 9)
                p.setPen(QColor(90, 255, 150))
                p.drawText(QRectF(point.x() - 65, y + 14, 130, 36),
                           Qt.AlignHCenter | Qt.TextWordWrap, name)


class TraceTab(QWidget):
    """trace(node_id) returns True if the request went to the radio."""

    def __init__(self, trace, name_of):
        super().__init__()
        self.trace, self.name_of = trace, name_of
        self.target = None
        self.station = QComboBox()
        self.station.setMinimumWidth(200)
        self.button = QPushButton("Trace route")
        self.button.clicked.connect(self.start)
        self.note = QLabel("Pick a station to see how your messages reach it.")
        self.note.setWordWrap(True)
        self.map = Map()
        top = QHBoxLayout()
        top.addWidget(self.station)
        top.addWidget(self.button)
        top.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.note)
        layout.addWidget(self.map, 1)

    def set_stations(self, stations):
        current = self.station.currentData()
        self.station.clear()
        for node_id, name in sorted(stations, key=lambda s: s[1].lower()):
            self.station.addItem(name, node_id)
        self.station.setCurrentIndex(max(0, self.station.findData(current)))

    def start(self):
        target = self.station.currentData()
        if not target or not self.trace(target):
            return
        self.target = target
        self.map.paths = []
        self.map.update()
        self.note.setText(f"Tracing to {self.name_of(target)}… this can take half a minute.")
        self.button.setEnabled(False)
        QTimer.singleShot(WAIT * 1000, lambda: self.button.setEnabled(True))

    def result(self, me, data):
        """data: {'error': text} or {'route', 'snr_towards', 'route_back', 'snr_back'}."""
        if "error" in data:
            self.note.setText(f"Traceroute failed: {data['error']}")
            return
        paths = []
        out = [me, *data["route"], self.target]
        paths.append(("There", *legs(out, data["snr_towards"])))
        if len(data["snr_back"]) == len(data["route_back"]) + 1:
            back = [self.target, *data["route_back"], me]
            paths.append(("Back", *legs(back, data["snr_back"])))
        self.map.paths = [(t, [self.name_of(i) for i in ids], snrs) for t, ids, snrs in paths]
        self.map.update()
        relays = len(data["route"])
        self.note.setText(f"{time.strftime('%H:%M')}: "
                          + ("direct, no relays." if not relays else f"{relays} relay(s) on the way."))
