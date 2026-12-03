"""AEGIS main window."""
import os
import sys

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QPolygonF
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QListWidget,
                               QListWidgetItem, QStackedWidget, QFrame, QLabel, QStatusBar)

from .. import __version__, APP_NAME
from ..core.db import Store
from .common import QSS, label, ACCENT, MUTED
from .pages import PAGES

ICONS = ["▦", "◈", "⚠", "⛬", "✓", "⚗", "∑", "⛨", "▤", "⚙"]


def app_icon():
    from PySide6.QtCore import QPointF
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(ACCENT))
    p.setPen(Qt.NoPen)
    p.drawPolygon(QPolygonF([QPointF(32, 3), QPointF(58, 13), QPointF(54, 42), QPointF(32, 61), QPointF(10, 42), QPointF(6, 13)]))
    p.setPen(QPen(QColor("white"), 5))
    p.drawLine(22, 44, 32, 18)
    p.drawLine(32, 18, 42, 44)
    p.drawLine(26, 35, 38, 35)
    p.end()
    return QIcon(pm)


class MainWindow(QMainWindow):
    def __init__(self, store):
        super().__init__()
        self.store = store
        self.setWindowTitle(f"{APP_NAME} — Cryptographic Research, Intelligence & Assurance  v{__version__}")
        self.setWindowIcon(app_icon())
        self.resize(1480, 920)
        root = QWidget()
        root.setObjectName("root")
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(232)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(6, 16, 6, 12)
        brand = label("  ⛨  AEGIS", "h1")
        sl.addWidget(brand)
        sl.addWidget(label("    research prototype · offline", "muted"))
        sl.addSpacing(10)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setIconSize(QSize(18, 18))
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sl.addWidget(self.nav, 1)
        self.chain = label("", "muted")
        sl.addWidget(self.chain)
        h.addWidget(side)
        self.stack = QStackedWidget()
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.setStatusBar(QStatusBar())
        self.pages = []
        for ic, P in zip(ICONS, PAGES):
            pg = P(self)
            self.pages.append(pg)
            self.stack.addWidget(pg)
            self.nav.addItem(QListWidgetItem(f"{ic}   {P.title}"))
        self.nav.currentRowChanged.connect(self.go)
        self.nav.setCurrentRow(0)

    def go(self, i):
        self.stack.setCurrentIndex(i)
        self.pages[i].refresh()
        self.update_chain()

    def refresh_all(self):
        self.pages[self.stack.currentIndex()].refresh()
        self.update_chain()
        self.status("ready")

    def update_chain(self):
        ch = self.store.verify_audit_chain()
        self.chain.setText(f"  audit chain: {'intact' if ch['ok'] else 'BROKEN'} · {ch['rows']} rows")

    def status(self, msg):
        self.statusBar().showMessage(msg)


def main(argv=None, db=None):
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(QSS)
    store = Store(db)
    store.actor = store.get_meta("actor", None) or os.environ.get("USERNAME") or os.environ.get("USER") or "local-user"
    store.audit("app.start", "app", None, dict(version=__version__))
    w = MainWindow(store)
    w.show()
    return app.exec()
