"""A sweeping radar of the nodes heard. Closer to the middle means fewer hops and
a better signal. It is not a map: the angle only keeps each node in its own place."""

import math
import time
import zlib

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QConicalGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget


class Radar(QWidget):
    def __init__(self):
        super().__init__()
        self.blips = []  # (node_id, label, hops, snr, last_heard)
        self.angle = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)

    def showEvent(self, event):
        self.timer.start(40)

    def hideEvent(self, event):
        self.timer.stop()

    def step(self):
        self.angle = (self.angle + 2.4) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#06130b"))
        c = QPointF(self.width() / 2, self.height() / 2)
        r = max(50.0, min(self.width(), self.height()) / 2 - 20)
        p.setPen(QPen(QColor(40, 140, 80), 1))
        for k in (0.25, 0.5, 0.75, 1.0):
            p.drawEllipse(c, r * k, r * k)
        p.drawLine(QPointF(c.x() - r, c.y()), QPointF(c.x() + r, c.y()))
        p.drawLine(QPointF(c.x(), c.y() - r), QPointF(c.x(), c.y() + r))

        sweep = QConicalGradient(c, self.angle)
        sweep.setColorAt(0.0, QColor(60, 255, 130, 130))
        sweep.setColorAt(0.2, QColor(60, 255, 130, 0))
        sweep.setColorAt(1.0, QColor(60, 255, 130, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(sweep)
        p.drawEllipse(c, r, r)

        now = time.time()
        for node_id, label, hops, snr, heard in self.blips:
            direction = zlib.crc32(node_id.encode()) % 360
            signal = 0.5 if snr is None else min(1.0, max(0.0, (snr + 20) / 30))
            distance = min(0.95, 0.15 + 0.2 * (hops or 0) + 0.18 * (1 - signal))
            x = c.x() + r * distance * math.cos(math.radians(direction))
            y = c.y() - r * distance * math.sin(math.radians(direction))
            behind = (direction - self.angle) % 360  # how long since the beam passed
            glow = max(80, 255 - int(behind * 0.6))
            old = now - heard > 3600
            colour = QColor(150, 150, 150, glow) if old else QColor(90, 255, 150, glow)
            p.setPen(Qt.NoPen)
            p.setBrush(colour)
            p.drawEllipse(QPointF(x, y), 6, 6)
            p.setPen(colour)
            p.drawText(QPointF(x + 9, y + 4), label)
        p.setPen(QColor(90, 200, 130))
        p.drawText(10, 20, f"{len(self.blips)} stations   (centre = you, grey = quiet for an hour)")
