"""Shared UI pieces: theme, cards, table helper, background worker, matplotlib canvas."""
import json
import traceback

from PySide6.QtCore import Qt, QThread, Signal, QObject
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
                               QHeaderView, QAbstractItemView, QPlainTextEdit, QWidget, QSizePolicy)

BG, PANEL, PANEL2, BORDER = "#0b1220", "#111a2e", "#16213a", "#24314f"
TEXT, MUTED, ACCENT = "#e6edf7", "#8fa3c0", "#3d8bfd"
SEV = {"critical": "#e5484d", "high": "#f76b15", "medium": "#f5c542", "low": "#3d8bfd", "info": "#8fa3c0"}
CONF = {"confirmed": "#3d8bfd", "inferred": "#f5a524", "unknown": "#8fa3c0"}
CLAIM = {"measured": "#30a46c", "theoretical": "#8e4ec6", "heuristic": "#f5a524", "unverified": "#8fa3c0"}

QSS = f"""
* {{ font-family: 'Segoe UI', 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 10pt; color: {TEXT}; }}
QMainWindow, QWidget#root, QStackedWidget, QScrollArea {{ background: {BG}; }}
QWidget {{ background: transparent; }}
QFrame#card {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#sidebar {{ background: #0e1628; border-right: 1px solid {BORDER}; }}
QFrame#header {{ background: #0e1628; border-bottom: 1px solid {BORDER}; }}
QListWidget#nav {{ background: transparent; border: none; outline: none; }}
QListWidget#nav QScrollBar:horizontal {{ height: 0px; }}
QListWidget#nav::item {{ padding: 10px 14px; border-radius: 8px; margin: 2px 8px; color: {MUTED}; }}
QListWidget#nav::item:selected {{ background: #1b3a6b; color: white; }}
QListWidget#nav::item:hover {{ background: #15233f; color: {TEXT}; }}
QLabel#h1 {{ font-size: 18pt; font-weight: 600; }}
QLabel#h2 {{ font-size: 12pt; font-weight: 600; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#kpi {{ font-size: 22pt; font-weight: 600; }}
QLabel#demo {{ background: #5a1d1d; color: #ffb4b4; border-radius: 6px; padding: 3px 8px; font-weight: 600; }}
QPushButton {{ background: {PANEL2}; border: 1px solid {BORDER}; border-radius: 7px; padding: 6px 14px; }}
QPushButton:hover {{ border-color: {ACCENT}; }}
QPushButton#primary {{ background: {ACCENT}; border: none; color: white; font-weight: 600; }}
QPushButton:disabled {{ color: #5c6b85; }}
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QListWidget {{ background: {PANEL2}; border: 1px solid {BORDER};
  border-radius: 6px; padding: 4px; selection-background-color: #1b3a6b; }}
QTableWidget {{ background: {PANEL}; alternate-background-color: #131d33; gridline-color: {BORDER}; border: 1px solid {BORDER};
  border-radius: 8px; selection-background-color: #1b3a6b; }}
QHeaderView::section {{ background: {PANEL2}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER}; padding: 5px; }}
QCheckBox::indicator {{ width: 15px; height: 15px; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; }}
QTabBar::tab {{ background: {PANEL2}; padding: 6px 14px; border-top-left-radius: 6px; border-top-right-radius: 6px; color: {MUTED}; }}
QTabBar::tab:selected {{ background: {PANEL}; color: {TEXT}; }}
QStatusBar {{ background: #0e1628; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QToolTip {{ background: {PANEL2}; color: {TEXT}; border: 1px solid {BORDER}; }}
QScrollBar:vertical {{ background: {BG}; width: 10px; }} QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; }}
"""


def label(text, obj=None, wrap=False):
    l = QLabel(text)
    if obj:
        l.setObjectName(obj)
    l.setWordWrap(wrap)
    l.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return l


class Card(QFrame):
    def __init__(self, title=None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(14, 12, 14, 12)
        if title:
            self.lay.addWidget(label(title, "h2"))


class KPI(Card):
    def __init__(self, title, color=ACCENT, note=""):
        super().__init__()
        self.setMinimumHeight(96)
        bar = QFrame()
        bar.setFixedHeight(3)
        bar.setStyleSheet(f"background:{color}; border-radius:1px;")
        self.lay.addWidget(bar)
        self.value = label("—", "kpi")
        self.lay.addWidget(self.value)
        self.title = label(title, "muted")
        self.lay.addWidget(self.title)
        self.note = label(note, "muted")
        self.note.setStyleSheet("font-size:8pt;")
        self.lay.addWidget(self.note)

    def set(self, v, note=None):
        self.value.setText(str(v))
        if note is not None:
            self.note.setText(note)


def make_table(headers, stretch_last=True):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    t.horizontalHeader().setStretchLastSection(stretch_last)
    t.setWordWrap(False)
    return t


def fill_table(t, rows, keys, colors=None):
    t.setSortingEnabled(False)
    t.setRowCount(len(rows))
    for i, r in enumerate(rows):
        for j, k in enumerate(keys):
            v = r.get(k, "")
            if isinstance(v, (list, dict)):
                v = json.dumps(v)[:200]
            it = QTableWidgetItem("" if v is None else str(v))
            it.setData(Qt.UserRole, r)
            if colors and k in colors:
                c = colors[k].get(str(v))
                if c:
                    it.setForeground(QColor(c))
                    f = QFont()
                    f.setBold(True)
                    it.setFont(f)
            t.setItem(i, j, it)
    t.setSortingEnabled(True)
    t.resizeColumnsToContents()
    for j in range(t.columnCount()):
        if t.columnWidth(j) > 360:
            t.setColumnWidth(j, 360)


def json_view():
    v = QPlainTextEdit()
    v.setReadOnly(True)
    v.setStyleSheet("font-family: 'Consolas','DejaVu Sans Mono',monospace; font-size: 9pt;")
    return v


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, fn, *a, **k):
        super().__init__()
        self.fn, self.a, self.k = fn, a, k

    def run(self):
        try:
            self.done.emit(self.fn(*self.a, **self.k))
        except Exception:
            self.failed.emit(traceback.format_exc())


def mpl_canvas(w=5, h=3):
    import matplotlib
    matplotlib.use("QtAgg")
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
    from matplotlib.figure import Figure
    matplotlib.rcParams.update({"font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
                                "legend.fontsize": 7, "font.family": ["DejaVu Sans"]})
    fig = Figure(figsize=(w, h), facecolor=PANEL, dpi=100)
    c = FigureCanvasQTAgg(fig)
    c.setStyleSheet(f"background:{PANEL};")
    return c, fig


def style_ax(ax):
    ax.set_facecolor(PANEL)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(BORDER)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    ax.title.set_color(TEXT)


def hbox(*ws, stretch_at=None):
    w = QWidget()
    l = QHBoxLayout(w)
    l.setContentsMargins(0, 0, 0, 0)
    for i, x in enumerate(ws):
        if x == "stretch":
            l.addStretch(1)
        else:
            l.addWidget(x)
    return w
