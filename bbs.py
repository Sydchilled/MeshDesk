"""A small bulletin board that stations use by sending direct messages."""

import sqlite3
import time

from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

HELP = ("BBS: LIST, READ 3, POST your notice, MAIL shortname your message, INBOX. "
        "The sysop can see all posts and mail.")
MAX_REPLY = 200
MAX_POSTS_HOUR = 5      # per station, notices and mail together
MAX_REPLIES_5MIN = 12   # per station, to protect airtime
MAX_STORED = 500


def clip(text, limit=MAX_REPLY):
    return text.encode("utf-8")[:limit].decode("utf-8", "ignore")


class Board:
    """The rules and storage. handle() returns a reply, or None to stay quiet."""

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " ts REAL, author_id TEXT, author TEXT, to_id TEXT, text TEXT, read INTEGER DEFAULT 0)")
        self.db.commit()
        self.replies = {}

    def add(self, author_id, author, text, to_id=""):
        cur = self.db.execute(
            "INSERT INTO posts (ts, author_id, author, to_id, text) VALUES (?,?,?,?,?)",
            (time.time(), author_id, author, to_id, text))
        self.db.execute("DELETE FROM posts WHERE id <= ?", (cur.lastrowid - MAX_STORED,))
        self.db.commit()
        return cur.lastrowid

    def delete(self, post_id):
        self.db.execute("DELETE FROM posts WHERE id=?", (post_id,))
        self.db.commit()

    def all(self):
        return self.db.execute(
            "SELECT id, ts, author, to_id, text FROM posts ORDER BY id DESC").fetchall()

    def handle(self, sender, name, text, stations):
        """stations maps a lower-case short name to a list of node IDs."""
        parts = text.strip().split(maxsplit=1)
        if not parts:
            return None
        command, rest = parts[0].lower(), parts[1].strip() if len(parts) > 1 else ""
        # Strict forms only, so ordinary chat is left for the human.
        if not ((command in ("bbs", "list", "inbox") and not rest)
                or (command == "read" and rest.isascii() and rest.isdigit() and len(rest) < 10)
                or (command in ("post", "mail") and rest)):
            return None
        now = time.time()
        recent = [t for t in self.replies.get(sender, []) if now - t < 300]
        if len(recent) >= MAX_REPLIES_5MIN:
            return None
        self.replies[sender] = recent + [now]
        return clip(getattr(self, "_" + command)(sender, name, rest, stations))

    def _bbs(self, sender, name, rest, stations):
        return HELP

    def _list(self, sender, name, rest, stations):
        rows = self.db.execute(
            "SELECT id, author, text FROM posts WHERE to_id='' ORDER BY id DESC LIMIT 5").fetchall()
        if not rows:
            return "No notices yet. Send POST followed by your notice."
        return "\n".join(f"{i} {a[:10]}: {t[:22]}" for i, a, t in rows)

    def _read(self, sender, name, rest, stations):
        row = self.db.execute(
            "SELECT author, text, to_id FROM posts WHERE id=?", (int(rest),)).fetchone()
        if not row or row[2] not in ("", sender):
            return "No such message."
        if row[2]:
            self.db.execute("UPDATE posts SET read=1 WHERE id=?", (int(rest),))
            self.db.commit()
        return f"{row[0][:16]}: {row[1]}"

    def _inbox(self, sender, name, rest, stations):
        rows = self.db.execute(
            "SELECT id, author, read FROM posts WHERE to_id=? ORDER BY id DESC LIMIT 6",
            (sender,)).fetchall()
        if not rows:
            return "No mail for you."
        return "Mail (send READ n): " + ", ".join(
            f"{i} from {a[:10]}{'' if r else ' *new'}" for i, a, r in rows)

    def _full(self, sender):
        count = self.db.execute(
            "SELECT COUNT(*) FROM posts WHERE author_id=? AND ts>?",
            (sender, time.time() - 3600)).fetchone()[0]
        return count >= MAX_POSTS_HOUR

    def _post(self, sender, name, rest, stations):
        if self._full(sender):
            return "Hourly posting limit reached. Try later."
        return f"Posted as number {self.add(sender, name, rest)}."

    def _mail(self, sender, name, rest, stations):
        parts = rest.split(maxsplit=1)
        if len(parts) < 2:
            return "Use: MAIL shortname your message"
        found = stations.get(parts[0].lower(), [])
        if len(found) != 1:
            return ("More than one station uses that short name." if found
                    else "I have not heard a station with that short name.")
        if self._full(sender):
            return "Hourly posting limit reached. Try later."
        self.add(sender, name, parts[1], found[0])
        return "Mail stored. They can send INBOX to this station."


class BbsTab(QWidget):
    def __init__(self, board, name_of):
        super().__init__()
        self.board, self.name_of = board, name_of
        self.enabled = QCheckBox("BBS on: answer BBS commands sent to me by direct message")
        help_text = QLabel("Stations send BBS to your node to see the commands.")
        self.notice = QLineEdit()
        self.notice.setMaxLength(150)
        self.notice.setPlaceholderText("Write a notice for the board (nothing is transmitted)")
        self.notice.returnPressed.connect(self.add_notice)
        add = QPushButton("Add notice")
        add.clicked.connect(self.add_notice)
        remove = QPushButton("Delete selected")
        remove.clicked.connect(self.delete_selected)
        row = QHBoxLayout()
        row.addWidget(self.notice, 1)
        row.addWidget(add)
        row.addWidget(remove)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["No.", "When", "From", "To", "Message"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout = QVBoxLayout(self)
        for w in (self.enabled, help_text):
            layout.addWidget(w)
        layout.addLayout(row)
        layout.addWidget(self.table)
        self.refresh()

    def add_notice(self):
        text = self.notice.text().strip()
        if text:
            self.board.add("sysop", "Sysop", text)
            self.notice.clear()
            self.refresh()

    def delete_selected(self):
        for row in {i.row() for i in self.table.selectedIndexes()}:
            self.board.delete(int(self.table.item(row, 0).text()))
        self.refresh()

    def refresh(self):
        rows = self.board.all()
        self.table.setRowCount(len(rows))
        for r, (post_id, ts, author, to_id, text) in enumerate(rows):
            values = [str(post_id), time.strftime("%d %b %H:%M", time.localtime(ts)), author,
                      self.name_of(to_id) if to_id else "Everyone", text]
            for c, v in enumerate(values):
                self.table.setItem(r, c, QTableWidgetItem(v))
