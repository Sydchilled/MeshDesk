"""A pretend radio for trying MeshDesk without transmitting anything."""

import time

from PySide6.QtCore import QTimer


def fake_interface(nodes):
    """The real library with no radio behind it, so every tab has settings to show."""
    from meshtastic.mesh_interface import MeshInterface
    from meshtastic.protobuf import channel_pb2, mesh_pb2
    iface = MeshInterface(noProto=True)
    iface.myInfo = mesh_pb2.MyNodeInfo(my_node_num=1)
    iface.nodesByNum = {n["num"]: n for n in nodes}
    iface.nodes = {n["user"]["id"]: n for n in nodes}
    node = iface.localNode
    node.nodeNum = 1
    node.channels = [channel_pb2.Channel(index=i, role=1 if i == 0 else 0) for i in range(8)]
    for name in ("writeConfig", "writeChannel", "setFavorite", "removeFavorite", "setIgnored",
                 "removeIgnored", "setFixedPosition", "removeFixedPosition", "reboot",
                 "shutdown", "resetNodeDb", "beginSettingsTransaction",
                 "commitSettingsTransaction"):
        setattr(node, name, lambda *args: None)  # pretend: nothing is sent
    return iface


class DemoRadio:
    busy = False

    def __init__(self, bridge):
        self.bridge = bridge
        self.iface = None
        self._region = "EU_868"
        self._channels = [(0, "LongFast"), (1, "Friends")]

    def ident(self, port):
        return port

    def ports(self):
        return ["demo"]

    def connect(self, port):
        self.iface = fake_interface(self.nodes())
        QTimer.singleShot(100, lambda: self.bridge.connected.emit(self.iface))
        QTimer.singleShot(400, lambda: self._incoming("!0000beef", "^all", "Morning all, demo net here"))
        QTimer.singleShot(700, lambda: self._incoming("!0000cafe", "!00000001", "Are you receiving me?"))

    def _incoming(self, sender, dest, text):
        if self.iface:
            self.bridge.packet.emit({
                "fromId": sender, "toId": dest, "channel": 0, "rxSnr": 6.5, "rxRssi": -92,
                "decoded": {"portnum": "TEXT_MESSAGE_APP", "text": text}}, self.iface)

    def close(self):
        self.iface = None

    def send(self, text, dest, channel, row):
        status = "heard by mesh" if dest == "^all" else "delivered"
        QTimer.singleShot(800, lambda: self.bridge.ack.emit(row, status))

    def traceroute(self, dest):
        QTimer.singleShot(600, lambda: self.bridge.traced.emit({
            "route": ["!0000beef"], "snr_towards": [26, 9],
            "route_back": ["!0000beef"], "snr_back": [11, -128]}))

    def my_id(self):
        return "!00000001"

    def nodes(self):
        now = time.time()
        rows = [(1, "My M2", "ME", None, 0, 101, 0), (0xbeef, "Demo Hilltop", "HILL", 6.5, 1, 87, 40),
                (0xcafe, "Demo Mobile", "MOB", -3.2, 2, 54, 600)]
        return [{"num": n, "user": {"id": "!%08x" % n, "longName": long, "shortName": short},
                 "snr": snr, "hopsAway": hops, "lastHeard": now - age,
                 "deviceMetrics": {"batteryLevel": batt},
                 # Made-up spots: Hilltop to the north-east, Mobile to the west.
                 "position": {1: {"latitude": 51.5, "longitude": -0.12},
                              0xbeef: {"latitude": 51.53, "longitude": -0.07},
                              0xcafe: {"latitude": 51.5, "longitude": -0.23}}[n]}
                for n, long, short, snr, hops, batt, age in rows]

    def channels(self):
        return list(self._channels)

    def region(self):
        return self._region

    def set_region_eu868(self):
        self._region = "EU_868"

    def set_owner(self, long_name, short_name):
        pass

    def settings(self):
        return {"long_name": "My M2", "short_name": "ME", "region": self._region,
                "role": "CLIENT", "hops": 3, "bluetooth": True, "wifi": False, "ssid": ""}

    def set_lora(self, role, hops):
        pass

    def set_links(self, bluetooth, wifi, ssid, password):
        pass

    def add_channel(self, name):
        self._channels.append((len(self._channels), name))

    def share_url(self):
        return "https://meshtastic.org/e/#demo-only-not-a-real-channel"
