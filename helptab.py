"""Help tab: the manual, the version, and installing as a normal app."""

import os
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

APP_DIR = Path(__file__).resolve().parent


def data_home():
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def config_home():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def menu_file():
    return data_home() / "applications/meshdesk.desktop"


def icon_file():
    return data_home() / "icons/meshdesk.png"


def autostart_file():
    return config_home() / "autostart/meshdesk.desktop"


def desktop_entry():
    # Characters that are special inside a quoted Exec argument need escaping.
    run = str(APP_DIR / "run.sh")
    for c in ('\\', '"', '`', '$'):
        run = run.replace(c, "\\\\" + c)
    run = run.replace("%", "%%")
    return ("[Desktop Entry]\nType=Application\nName=MeshDesk\n"
            "Comment=Meshtastic monitor and messenger, by SydSoft\n"
            f'Exec=bash "{run}"\nIcon={icon_file()}\nCategories=HamRadio;Network;\n')


class HelpTab(QWidget):
    def __init__(self, version, icon):
        super().__init__()
        self.icon = icon
        title = QLabel(f"<h2>MeshDesk {version}</h2><b>SydSoft</b>")
        self.install_button = QPushButton()
        self.install_button.clicked.connect(self.toggle_install)
        self.autostart = QCheckBox("Start MeshDesk when I log in")
        self.autostart.toggled.connect(self.set_autostart)
        self.state = QLabel()
        row = QHBoxLayout()
        row.addWidget(self.install_button)
        row.addWidget(self.autostart)
        row.addWidget(self.state, 1)

        manual = QTextBrowser()
        manual.setOpenExternalLinks(True)
        try:
            manual.setMarkdown((APP_DIR / "MANUAL.md").read_text(encoding="utf-8"))
        except OSError:
            manual.setPlainText("MANUAL.md is missing from the MeshDesk folder.")

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(row)
        layout.addWidget(manual)
        self.refresh()

    def refresh(self):
        installed = menu_file().exists()
        self.install_button.setText("Remove from applications menu" if installed
                                    else "Install as an app")
        self.autostart.blockSignals(True)
        self.autostart.setChecked(autostart_file().exists())
        self.autostart.blockSignals(False)
        self.state.setText("Installed" if installed else "Not installed")

    def _write(self, path):
        icon_file().parent.mkdir(parents=True, exist_ok=True)
        self.icon.pixmap(64, 64).save(str(icon_file()), "PNG")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(desktop_entry(), encoding="utf-8")

    def toggle_install(self):
        try:
            if menu_file().exists():
                for path in (menu_file(), autostart_file(), icon_file()):
                    path.unlink(missing_ok=True)
            else:
                self._write(menu_file())
        except OSError as e:
            self.state.setText(f"Failed: {e}")
            return
        self.refresh()

    def set_autostart(self, on):
        try:
            if on:
                self._write(autostart_file())
            else:
                autostart_file().unlink(missing_ok=True)
        except OSError as e:
            self.state.setText(f"Failed: {e}")
            return
        self.refresh()
