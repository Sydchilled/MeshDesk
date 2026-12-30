"""Radar: north up, sweeping clockwise. With positions, stations sit at their true
bearing and distance. Without your own position they are placed by hops and signal,
and the angle means nothing."""

import math
import time
import zlib

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QConicalGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

RANGES = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)  # km at the outer ring


def bearing_distance(a, b):
    """True bearing (degrees clockwise from north) and distance (km) from a to b."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    d = lon2 - lon1
    bearing = math.degrees(math.atan2(
        math.sin(d) * math.cos(lat2),
        math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(d)))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin(d / 2) ** 2)
    return bearing % 360, 12742 * math.asin(min(1.0, math.sqrt(h)))


def position_of(node):
    """(latitude, longitude) from a node record, or None."""
    p = node.get("position") or {}
    lat, lon = p.get("latitude"), p.get("longitude")
    if lat is None or lon is None or not (lat or lon):
        return None
    return lat, lon


class Radar(QWidget):
    def __init__(self):
        super().__init__()
        self.blips = []  # (node_id, label, hops, snr, last_heard, position or None)
        self.home = None  # own position
        self.bearing = 0.0  # where the beam points, clockwise from north
        self.clock = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)

    def showEvent(self, event):
        self.clock = time.monotonic()
        self.timer.start(40)

    def hideEvent(self, event):
        self.timer.stop()

    def step(self):
        now = time.monotonic()
        self.bearing = (self.bearing + (now - self.clock) * 60) % 360  # one turn in 6 s
        self.clock = now
        self.update()

    def plot(self):
        """Where each station goes: (bearing, fraction of radius, blip), range, unplaced."""
        if self.home is None:
            placed = []
            for blip in self.blips:
                node_id, _, hops, snr = blip[:4]
                signal = 0.5 if snr is None else min(1.0, max(0.0, (snr + 20) / 30))
                distance = min(0.95, 0.15 + 0.2 * (hops or 0) + 0.18 * (1 - signal))
                placed.append((zlib.crc32(node_id.encode()) % 360, distance, blip))
            return placed, None, []
        found = [(bearing_distance(self.home, b[5]), b) for b in self.blips if b[5]]
        far = max((km for (_, km), _ in found), default=0)
        scale = next((r for r in RANGES if far <= r), RANGES[-1])
        placed = [(bearing, min(km / scale, 1.0), b) for (bearing, km), b in found]
        return placed, scale, [b for b in self.blips if not b[5]]

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#06130b"))
        c = QPointF(self.width() / 2, self.height() / 2)
        r = max(50.0, min(self.width(), self.height()) / 2 - 45)

        def point(bearing, distance):
            a = math.radians(bearing)
            return QPointF(c.x() + r * distance * math.sin(a), c.y() - r * distance * math.cos(a))

        placed, scale, unplaced = self.plot()
        grid = QColor(40, 140, 80)
        p.setPen(QPen(grid, 1))
        for k in (0.25, 0.5, 0.75, 1.0):
            p.drawEllipse(c, r * k, r * k)
        for bearing in range(0, 360, 30):
            p.drawLine(c, point(bearing, 1.0))
        p.setPen(QColor(90, 200, 130))
        for bearing, name in zip(range(0, 360, 30), "N 030 060 E 120 150 S 210 240 W 300 330".split()):
            at = point(bearing, 1.0 + 16 / r)
            p.drawText(QRectF(at.x() - 20, at.y() - 8, 40, 16), Qt.AlignCenter, name)
        if scale:
            for k in (0.25, 0.5, 0.75, 1.0):
                p.drawText(QPointF(c.x() + 4, c.y() - r * k + 14), f"{scale * k:g} km")

        # Qt measures anticlockwise from east, so the trail lies behind a clockwise beam.
        sweep = QConicalGradient(c, (90 - self.bearing) % 360)
        sweep.setColorAt(0.0, QColor(60, 255, 130, 140))
        sweep.setColorAt(0.2, QColor(60, 255, 130, 0))
        sweep.setColorAt(1.0, QColor(60, 255, 130, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(sweep)
        p.drawEllipse(c, r, r)
        p.setPen(QPen(QColor(120, 255, 170), 2))
        p.drawLine(c, point(self.bearing, 1.0))

        now = time.time()
        for bearing, distance, (node_id, label, hops, snr, heard, _) in placed:
            x, y = point(bearing, distance).x(), point(bearing, distance).y()
            since = (self.bearing - bearing) % 360  # degrees since the beam passed
            glow = max(60, 255 - int(since * 0.6))  # lights up, then fades
            old = now - heard > 3600
            colour = QColor(160, 160, 160, glow) if old else QColor(90, 255, 150, glow)
            p.setPen(Qt.NoPen)
            p.setBrush(colour)
            p.drawEllipse(QPointF(x, y), 6, 6)
            p.setPen(colour)
            p.drawText(QPointF(x + 9, y + 4), label)

        p.setPen(QColor(90, 200, 130))
        if scale:
            p.drawText(10, 20, f"True bearing and distance. {len(placed)} of {len(self.blips)} "
                               "stations share a position.  Grey = quiet for an hour.")
            if unplaced:
                names = ", ".join(b[1] for b in unplaced)
                p.drawText(QRectF(10, self.height() - 40, self.width() - 20, 36),
                           Qt.TextWordWrap | Qt.AlignBottom, f"No position: {names}")
        else:
            p.drawText(10, 20, "Your position is not known: direction means nothing here. "
                               "Distance shows hops and signal.")
            p.drawText(10, 36, "Set it under Node tools > Position for true bearings.")
