"""All settings tab: every setting the Meshtastic library knows, built from its own list."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

HIDDEN = {"private_key", "public_key"}
SECRET = {"wifi_psk", "password"}
CANNOT_WRITE = {"version", "statusmessage", "tak"}
RISKY = {"lora": "A wrong radio setting can stop this radio hearing anyone, or break the rules "
                 "for your area.",
         "device": "The role changes how this radio treats the whole mesh.",
         "security": "A wrong security setting can lock you out of the radio.",
         "serial": "This can stop MeshDesk talking to the radio over USB.",
         "bluetooth": "Your phone may no longer connect.",
         "network": "Your phone may no longer connect.",
         "power": "Power saving can make the radio stop answering over USB."}
NOTES = {("lora", "region"): "UK: EU_868",
         ("device", "role"): "CLIENT, CLIENT_MUTE or CLIENT_BASE suit nearly everyone"}

INT_LIMITS = {3: (-2**63, 2**63 - 1), 4: (0, 2**64 - 1), 5: (-2**31, 2**31 - 1),
              13: (0, 2**32 - 1), 7: (0, 2**32 - 1), 6: (0, 2**64 - 1),
              15: (-2**31, 2**31 - 1), 16: (-2**63, 2**63 - 1),
              17: (-2**31, 2**31 - 1), 18: (-2**63, 2**63 - 1)}
BOOL, STRING, MESSAGE, BYTES, ENUM, FLOATS = 8, 9, 11, 12, 14, (1, 2)


class AllSettingsTab(QWidget):
    def __init__(self, radio, notify):
        super().__init__()
        self.radio, self.notify = radio, notify
        self.editors = {}  # field name -> (field, widget, value when shown)
        layout = QVBoxLayout(self)
        note = QLabel("Every setting on the radio. Change only what you understand: the other "
                      "tabs cover normal use. Back up first (Node tools tab).")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.section = QComboBox()
        self.section.currentIndexChanged.connect(lambda _: self.show_section())
        layout.addWidget(self.section)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        layout.addWidget(self.scroll)
        self.save_button = QPushButton("Save this section to the radio")
        self.save_button.clicked.connect(lambda _=False: self.save())
        layout.addWidget(self.save_button)

    def set_ready(self, ready):
        for w in (self.section, self.scroll, self.save_button):
            w.setEnabled(ready)

    def configs(self):
        node = self.radio.iface.localNode
        return (("Radio", node.localConfig), ("Module", node.moduleConfig))

    def load(self):
        chosen = self.section.currentData()
        self.section.blockSignals(True)
        self.section.clear()
        for group, config in self.configs():
            for field in config.DESCRIPTOR.fields:
                if field.name not in CANNOT_WRITE and field.message_type is not None:
                    self.section.addItem(f"{group}: {field.name.replace('_', ' ')}", field.name)
        self.section.setCurrentIndex(max(self.section.findData(chosen), 0))
        self.section.blockSignals(False)
        self.show_section()

    def message(self, name):
        for _, config in self.configs():
            if name in config.DESCRIPTOR.fields_by_name:
                return getattr(config, name)

    def show_section(self):
        name = self.section.currentData()
        self.editors = {}
        if not name or not self.radio.iface:
            return
        message = self.message(name)
        body = QWidget()
        form = QFormLayout(body)
        for field in message.DESCRIPTOR.fields:
            if field.name in HIDDEN:
                continue
            label = field.name.replace("_", " ")
            value = getattr(message, field.name)
            if field.is_repeated or field.type in (MESSAGE, BYTES):
                shown = QLabel("set on the radio; not editable here")
                shown.setEnabled(False)
                form.addRow(label, shown)
                continue
            if field.type == BOOL:
                widget = QCheckBox()
                widget.setChecked(value)
            elif field.type == ENUM:
                widget = QComboBox()
                for option in field.enum_type.values:
                    deprecated = option.GetOptions().deprecated
                    if not deprecated or option.number == value:
                        widget.addItem(option.name, option.number)
                widget.setCurrentIndex(widget.findData(value))
            else:
                widget = QLineEdit()
                if field.name in SECRET:
                    widget.setEchoMode(QLineEdit.Password)
                    widget.setPlaceholderText("leave empty to keep the current one")
                else:
                    widget.setText(str(value))
            if (name, field.name) in NOTES:
                widget.setToolTip(NOTES[(name, field.name)])
                label += f"  ({NOTES[(name, field.name)]})"
            form.addRow(label, widget)
            self.editors[field.name] = (field, widget, self.read(widget))
        self.scroll.setWidget(body)

    @staticmethod
    def read(widget):
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        if isinstance(widget, QComboBox):
            return widget.currentData()
        return widget.text()

    @staticmethod
    def convert(field, raw):
        if field.type in (BOOL, ENUM, STRING):
            return raw
        if field.type in FLOATS:
            return float(raw)
        number = int(raw)
        low, high = INT_LIMITS[field.type]
        if not low <= number <= high:
            raise ValueError("number out of range")
        return number

    def changes(self):
        out = {}
        for key, (field, widget, before) in self.editors.items():
            raw = self.read(widget)
            if raw == before or raw is None:
                continue
            try:
                out[key] = self.convert(field, raw)
            except ValueError:
                raise ValueError(f"'{key.replace('_', ' ')}' is not a valid number") from None
        return out

    def save(self):
        name = self.section.currentData()
        try:
            changes = self.changes()
            if not changes:
                self.notify("Nothing has been changed.")
                return
            message = self.message(name)
            trial = type(message)()
            trial.CopyFrom(message)
            for key, value in changes.items():
                setattr(trial, key, value)  # refuses bad values before anything is altered
        except (ValueError, TypeError) as e:
            QMessageBox.warning(self, "MeshDesk", str(e))
            return
        listed = ", ".join(k.replace("_", " ") for k in changes)
        question = f"Change {listed}? The radio may restart."
        if name in RISKY:
            question = RISKY[name] + "\n\n" + question
        if QMessageBox.question(self, "MeshDesk", question) != QMessageBox.Yes:
            return
        try:
            message.CopyFrom(trial)
            self.radio.iface.localNode.writeConfig(name)
        except BaseException as e:  # the library can raise SystemExit
            QMessageBox.warning(self, "MeshDesk", f"Could not change the radio: {e}")
            return
        self.notify("Saved to the radio.")
        self.show_section()
