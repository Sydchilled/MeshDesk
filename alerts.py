"""POTA spot alerts and Met Office weather warnings, passed on over the mesh.

Both need the internet on this PC.
"""

import html
import json
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QVBoxLayout, QWidget,
)

POTA_URL = "https://api.pota.app/spot/activator"
# London and South East England.
WEATHER_URL = "https://www.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/se"
SPOT_GAP = 120        # seconds between spot messages
SPOTS_PER_HOUR = 10

BANDS = [(1800, 2000, "160m"), (3500, 3800, "80m"), (5250, 5410, "60m"), (7000, 7200, "40m"),
         (10100, 10150, "30m"), (14000, 14350, "20m"), (18068, 18168, "17m"),
         (21000, 21450, "15m"), (24890, 24990, "12m"), (28000, 29700, "10m"),
         (50000, 52000, "6m"), (144000, 146000, "2m"), (430000, 440000, "70cm")]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "MeshDesk"})
    with urllib.request.urlopen(request, timeout=20) as reply:
        return reply.read(2_000_000)


def band_of(khz):
    return next((name for low, high, name in BANDS if low <= khz <= high), "?")


def clean(value, limit):
    """Text from the internet, flattened to one short line."""
    text = re.sub(r"<[^>]*>", " ", html.unescape(str(value or "")))
    return " ".join(text.split())[:limit]


def match_spots(data, prefix, bands, modes):
    """Return (key, message) for each POTA spot that passes the filters."""
    prefixes = prefix.upper().split()
    bands, modes = bands.lower().split(), modes.upper().split()
    out = []
    for spot in json.loads(data):
        try:
            khz = float(spot["frequency"])
        except (KeyError, TypeError, ValueError):
            continue
        band = band_of(khz)
        call, ref = clean(spot.get("activator"), 14), clean(spot.get("reference"), 12)
        mode = clean(spot.get("mode"), 8).upper()
        if ((prefixes and not any(ref.upper().startswith(p) for p in prefixes))
                or (bands and band not in bands) or (modes and mode not in modes)):
            continue
        message = f"POTA {call} {ref} {khz:g} kHz {mode} {clean(spot.get('name'), 60)}"
        out.append((f"{call} {ref} {band}", message.strip()))
    return out


def parse_warnings(data):
    """Return (key, message) for each item in the Met Office feed."""
    out = []
    for item in ET.fromstring(data).iter("item"):
        title = clean(item.findtext("title"), 150)
        if title:
            # The description is in the key so that a revised warning is sent again.
            key = f"{item.findtext('guid') or ''} {title} {clean(item.findtext('description'), 200)}"
            out.append((key, "MET OFFICE: " + title))
    return out


class AlertsTab(QWidget):
    """send(conversation, text) returns True if the message went to the radio."""

    spots_in = Signal(object)
    weather_in = Signal(object)

    def __init__(self, send, seen_path):
        super().__init__()
        self.send, self.seen_path = send, seen_path
        self.spot_seen, self.spot_times, self.spot_primed = {}, [], False
        try:
            self.warned = set(json.loads(seen_path.read_text()))
        except (OSError, ValueError):
            self.warned = set()

        self.spots_on = QCheckBox("Watch POTA spots")
        self.station = QComboBox()
        self.prefix = QLineEdit("GB-")
        self.bands = QLineEdit("40m 20m")
        self.modes = QLineEdit("SSB CW FT8")
        self.spot_list = QListWidget()
        spots = QGroupBox("Spot alerts (needs internet)")
        col = QVBoxLayout(spots)
        row = QHBoxLayout()
        row.addWidget(self.spots_on)
        row.addWidget(QLabel("Send to"))
        row.addWidget(self.station, 1)
        col.addLayout(row)
        row = QHBoxLayout()
        for label, box in (("Parks start", self.prefix), ("Bands", self.bands),
                           ("Modes", self.modes)):
            row.addWidget(QLabel(label))
            row.addWidget(box)
        col.addLayout(row)
        col.addWidget(self.spot_list)

        self.weather_on = QCheckBox("Watch weather warnings (London and South East)")
        self.channel = QComboBox()
        self.weather_list = QListWidget()
        weather = QGroupBox("Weather warnings (needs internet)")
        col = QVBoxLayout(weather)
        row = QHBoxLayout()
        row.addWidget(self.weather_on)
        row.addWidget(QLabel("Send on private channel"))
        row.addWidget(self.channel, 1)
        col.addLayout(row)
        col.addWidget(self.weather_list)

        layout = QVBoxLayout(self)
        layout.addWidget(spots)
        layout.addWidget(weather)
        self.set_stations([])
        self.set_channels({})
        for box in (self.station, self.channel):  # a choice by hand wins
            box.activated.connect(lambda _=0, b=box: setattr(b, "wanted", None))

        self.spots_in.connect(self.got_spots)
        self.weather_in.connect(self.got_weather)
        self.spot_timer, self.weather_timer = QTimer(self), QTimer(self)
        self.spot_timer.timeout.connect(self.poll_spots)
        self.weather_timer.timeout.connect(self.poll_weather)
        self.spots_on.toggled.connect(self.toggle_spots)
        self.weather_on.toggled.connect(self.toggle_weather)

    @staticmethod
    def _fill(box, items):
        wanted = getattr(box, "wanted", None)  # remembered from last time
        current = box.currentData() if wanted is None else wanted
        box.clear()
        for data, label in items:
            box.addItem(label, data)
        if wanted is not None and box.findData(wanted) >= 0:
            box.wanted = None
        box.setCurrentIndex(max(0, box.findData(current)))

    def set_stations(self, stations):
        self._fill(self.station, [("", "nobody (just list them)")] + sorted(
            stations, key=lambda s: s[1].lower()))

    def set_channels(self, names):
        # Never the primary channel: warnings would go to everyone in range.
        self._fill(self.channel, [(-1, "do not send")] +
                   [(i, n) for i, n in names.items() if i > 0])

    def toggle_spots(self, on):
        if on:
            self.spot_primed = False
            self.spot_timer.start(SPOT_GAP * 1000)
            self.poll_spots()
        else:
            self.spot_timer.stop()

    def toggle_weather(self, on):
        if on:
            self.weather_timer.start(15 * 60 * 1000)
            self.poll_weather()
        else:
            self.weather_timer.stop()

    def _background(self, url, signal):
        def work():
            try:
                signal.emit(fetch(url))
            except Exception as e:
                signal.emit(e)
        threading.Thread(target=work, daemon=True).start()

    def poll_spots(self):
        self._background(POTA_URL, self.spots_in)

    def poll_weather(self):
        self._background(WEATHER_URL, self.weather_in)

    @staticmethod
    def _show(widget, text):
        widget.insertItem(0, f"{time.strftime('%H:%M')}  {text}")
        while widget.count() > 100:
            widget.takeItem(widget.count() - 1)

    def got_spots(self, data):
        if not self.spots_on.isChecked():
            return
        try:
            if isinstance(data, Exception):
                raise data
            found = match_spots(data, self.prefix.text(), self.bands.text(), self.modes.text())
        except Exception as e:
            self._show(self.spot_list, f"Could not get spots: {e}")
            return
        now = time.time()
        self.spot_seen = {k: t for k, t in self.spot_seen.items() if now - t < 3600}
        fresh = [(k, m) for k, m in found if k not in self.spot_seen]
        for key, message in fresh:
            self.spot_seen[key] = now
            self._show(self.spot_list, message)
        if not self.spot_primed:  # the first look is for the list only
            self.spot_primed = True
            return
        self.spot_times = [t for t in self.spot_times if now - t < 3600]
        target = self.station.currentData()
        if (fresh and target and len(self.spot_times) < SPOTS_PER_HOUR
                and (not self.spot_times or now - self.spot_times[-1] >= SPOT_GAP - 5)):
            if self.send(f"dm:{target}", fresh[0][1].encode()[:200].decode("utf-8", "ignore")):
                self.spot_times.append(now)

    def got_weather(self, data):
        if not self.weather_on.isChecked():
            return
        try:
            if isinstance(data, Exception):
                raise data
            found = parse_warnings(data)
        except Exception as e:
            self._show(self.weather_list, f"Could not get warnings: {e}")
            return
        if not found:
            self._show(self.weather_list, "No warnings at the moment.")
            return
        channel = self.channel.currentData()
        for key, message in found[:3]:
            if key in self.warned:
                continue
            self._show(self.weather_list, message)
            if channel > 0 and self.send(f"ch:{channel}", message.encode()[:200].decode("utf-8", "ignore")):
                self.warned.add(key)
                self.seen_path.write_text(json.dumps(sorted(self.warned)[-200:]))
