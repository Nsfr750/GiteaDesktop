#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gitea Desktop - client Git desktop in stile GitHub Desktop per server Gitea.

Requisiti : Python 3.10+, PySide6, Git installato e nel PATH
Opzionale : keyring (per salvare il token nel Credential Manager di Windows)
Avvio     : python main.py
"""
from __future__ import annotations

import http.server
import json
import os
import re
import secrets
import ssl
import hashlib
import hmac
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from PySide6.QtCore import (QEvent, QObject, QPoint, QRect, QRunnable,
                            QSettings, QThreadPool, QTimer, QUrl, Qt,
                            Signal, Slot)
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QIcon,
                           QKeySequence, QPainter, QPalette, QPixmap,
                           QShortcut, QSyntaxHighlighter, QTextCharFormat,
                           QTextCursor, QTextDocument)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDockWidget, QFileDialog,
    QFormLayout, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox,
    QSplitter, QStackedWidget, QStyledItemDelegate, QTabWidget, QTextEdit,
    QToolBar, QToolButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QSizePolicy)

import logger
import update
from about import AboutDialog
from help import HelpDialog
from lang.language_manager import LanguageManager
from sponsor import SponsorDialog
from view_log import LogViewerDialog

try:
    import keyring  # type: ignore
except Exception:  # keyring è opzionale
    keyring = None

APP = "Gitea Desktop"
UR = Qt.ItemDataRole.UserRole
GR = UR + 1  # ruolo per i dati del grafo dei branch
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CONFLICT_CODES = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}
IMG_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".ico"}
GRAPH_COLORS = ("#58a6ff", "#f0883e", "#3fb950", "#d2a8ff", "#ff7b72",
                "#e3b341", "#76e3ea", "#f778ba")
REACTIONS = {"+1": "👍", "-1": "👎", "laugh": "😄", "hooray": "🎉",
             "confused": "😕", "heart": "❤️", "rocket": "🚀", "eyes": "👀"}

# ----------------------------------------------------------------------------
# Configurazione
# ----------------------------------------------------------------------------
_qs = QSettings("GiteaDesktop", "GiteaDesktop")


def cfg(key, default=None):
    v = _qs.value(key)
    if v is None:
        return default
    try:
        return json.loads(v)
    except Exception:
        return default


def set_cfg(key, val):
    _qs.setValue(key, json.dumps(val))


def get_token() -> str:
    srv = cfg("server", "")
    if keyring:
        try:
            t = keyring.get_password("GiteaDesktop", srv)
            if t:
                return t
        except Exception:
            pass
    return cfg("token", "")


def set_token(tok: str):
    srv = cfg("server", "")
    if keyring:
        try:
            keyring.set_password("GiteaDesktop", srv, tok)
            set_cfg("token", "")
            return
        except Exception:
            pass
    set_cfg("token", tok)


lang_mgr = LanguageManager(cfg("language", "it"))
log = logger.setup_logging()


def tr(text: str) -> str:
    """Return ``text`` translated into the active UI language.

    ``text`` is the Italian source string and doubles as the lookup
    key in ``lang/translations.py``.
    """
    return lang_mgr.t(text)


# ----------------------------------------------------------------------------
# Git
# ----------------------------------------------------------------------------
class GitError(Exception):
    pass


def net_args():
    a = []
    srv = cfg("server", "").rstrip("/")
    tok = get_token()
    if srv and tok:
        # header valido SOLO per l'URL del server configurato
        a += ["-c", f"http.{srv}/.extraHeader=Authorization: token {tok}"]
    if cfg("insecure", False):
        a += ["-c", "http.sslVerify=false"]
    return a


def run_git(args, cwd=None, network=False, check=True, input=None):
    cmd = ["git"] + (net_args() if network else []) + list(args)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never",
               GIT_LITERAL_PATHSPECS="1")
    data = input.encode("utf-8") if isinstance(input, str) else input
    try:
        p = subprocess.run(cmd, cwd=cwd, input=data, capture_output=True,
                           env=env, creationflags=NO_WINDOW)
    except FileNotFoundError:
        raise GitError(tr("Git non trovato. Installa Git for Windows e riavvia l'app."))
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    if check and p.returncode != 0:
        msg = (err or out).strip() or f"git {args[0]} non riuscito"
        log.warning("git %s fallito (%d): %s", " ".join(args), p.returncode, msg)
        raise GitError(msg)
    return p.returncode, out, err


def run_git_raw(args, cwd=None):
    """Esegue git restituendo stdout come bytes (per file binari)."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never",
               GIT_LITERAL_PATHSPECS="1")
    try:
        p = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True,
                           env=env, creationflags=NO_WINDOW)
    except FileNotFoundError:
        raise GitError("Git non trovato. Installa Git for Windows e riavvia l'app.")
    return p.returncode, p.stdout


def is_image(path):
    """True se il path ha un'estensione immagine visualizzabile."""
    return os.path.splitext(path)[1].lower() in IMG_EXTS


def parse_hunks(diff_text):
    """Divide un diff unificato in (header, [hunk, ...]).

    L'header comprende tutte le righe prima del primo ``@@``; ogni hunk
    inizia con la riga ``@@``. Restituisce ("", []) se non ci sono hunk.
    """
    lines = diff_text.splitlines(keepends=True)
    header, hunks, cur = [], [], []
    for line in lines:
        if line.startswith("@@"):
            if cur:
                hunks.append("".join(cur))
            cur = [line]
        elif cur:
            cur.append(line)
        else:
            header.append(line)
    if cur:
        hunks.append("".join(cur))
    return "".join(header), hunks


class Repo:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path.rstrip("/\\")) or path
        self._gd = None

    def g(self, *a, **k):
        return run_git(a, self.path, **k)

    def o(self, *a, **k):
        return self.g(*a, **k)[1]

    def g_raw(self, *a):
        return run_git_raw(list(a), self.path)

    def ok(self, *a):
        return self.g(*a, check=False)[0] == 0

    def has_head(self):
        return self.ok("rev-parse", "-q", "--verify", "HEAD")

    def branch(self):
        rc, o, _ = self.g("symbolic-ref", "-q", "--short", "HEAD", check=False)
        if rc == 0:
            return o.strip()
        rc, o, _ = self.g("rev-parse", "--short", "HEAD", check=False)
        return f"({o.strip()})" if rc == 0 else "main"

    def gitdir(self):
        if not self._gd:
            o = self.o("rev-parse", "--git-dir").strip()
            self._gd = o if os.path.isabs(o) else os.path.join(self.path, o)
        return self._gd

    def state(self):
        g = self.gitdir()

        def e(n):
            return os.path.exists(os.path.join(g, n))
        if e("rebase-merge") or e("rebase-apply"):
            return "rebase"
        if e("MERGE_HEAD"):
            return "merge"
        if e("CHERRY_PICK_HEAD"):
            return "cherry-pick"
        if e("REVERT_HEAD"):
            return "revert"
        return None

    def status(self):
        o = self.o("status", "--porcelain=v1", "-z", "-uall")
        parts = o.split("\0")
        i, res = 0, []
        while i < len(parts):
            e = parts[i]
            i += 1
            if len(e) < 4:
                continue
            x, y, path = e[0], e[1], e[3:]
            orig = None
            if x in "RC" or y in "RC":
                orig = parts[i] if i < len(parts) else None
                i += 1
            res.append({"x": x, "y": y, "path": path, "orig": orig})
        return res

    def ahead_behind(self):
        rc, o, _ = self.g("rev-list", "--left-right", "--count", "@{u}...HEAD", check=False)
        if rc != 0:
            return None
        b, a = o.split()
        return int(a), int(b)

    def git_version(self):
        """Versione di git come tupla ``(major, minor)``; ``None`` se ignota."""
        o = self.o("version", check=False)
        m = re.search(r"(\d+)\.(\d+)", o)
        return (int(m.group(1)), int(m.group(2))) if m else None

    def merge_conflicts(self, other):
        """File che confliggono unendo ``other`` in HEAD (merge-tree dry-run).

        Restituisce la lista dei path in conflitto (vuota = merge pulito)
        oppure ``None`` se il git installato non supporta
        ``merge-tree --write-tree`` (< 2.38) e la verifica non è possibile.
        """
        v = self.git_version()
        if not v or v < (2, 38):
            return None
        rc, o, _ = self.g("merge-tree", "--write-tree", "--name-only",
                          "--no-messages", "HEAD", other, check=False)
        if rc == 128:  # comando non supportato/errore interno
            return None
        # output: 1a riga = OID dell'albero; righe successive = path in conflitto
        paths = [l.strip() for l in o.splitlines()[1:] if l.strip()]
        return paths if rc != 0 else []

    def remote_name(self):
        rc, o, _ = self.g("remote", check=False)
        names = o.split()
        if not names:
            return None
        return "origin" if "origin" in names else names[0]

    def remote_url(self):
        n = self.remote_name()
        if not n:
            return ""
        return self.g("remote", "get-url", n, check=False)[1].strip()

    def branches(self):
        o = self.o("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
        local, remote = [], []
        for ref in o.splitlines():
            if ref.startswith("refs/heads/"):
                local.append(ref[11:])
            elif ref.startswith("refs/remotes/") and not ref.endswith("/HEAD"):
                remote.append(ref[13:])
        return sorted(local), sorted(remote)

    def log(self, all_branches=False, n=1000):
        fmt = "%H%x1f%an%x1f%ad%x1f%s%x1f%P%x1f%D%x1e"
        args = ["log", f"--pretty=format:{fmt}", "--date=format:%d/%m/%Y %H:%M", f"-n{n}"]
        if all_branches:
            args.append("--all")
        rc, o, _ = self.g(*args, check=False)
        res = []
        if rc != 0:
            return res
        for rec in o.split("\x1e"):
            rec = rec.strip("\n")
            f = rec.split("\x1f")
            if len(f) < 6:
                continue
            refs = f[5].replace("HEAD -> ", "")
            res.append({"hash": f[0], "author": f[1], "date": f[2], "subject": f[3],
                        "parents": f[4].split(), "refs": refs})
        return res


def parse_remote(url: str):
    url = url.strip()
    m = re.match(r"^[\w+.-]+://(?:[^@/]+@)?[^/]+/(.+?)(?:\.git)?/?$", url)
    if not m:
        m = re.match(r"^(?:[^@]+@)?[^:/]+:(.+?)(?:\.git)?/?$", url)
    if not m:
        return None
    parts = m.group(1).split("/")
    return (parts[-2], parts[-1]) if len(parts) >= 2 else None


# ----------------------------------------------------------------------------
# API Gitea
# ----------------------------------------------------------------------------
class ApiError(Exception):
    pass


def api(method, path, data=None, params=None, server=None, token=None, insecure=None):
    server = (server if server is not None else cfg("server", "")).rstrip("/")
    token = token if token is not None else get_token()
    insecure = cfg("insecure", False) if insecure is None else insecure
    if not server:
        raise ApiError(tr("Server Gitea non configurato (File > Opzioni)."))
    url = server + "/api/v1" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, method=method)
    if token:
        req.add_header("Authorization", f"token {token}")
    req.add_header("Accept", "application/json")
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        req.add_header("Content-Type", "application/json")
    ctx = ssl._create_unverified_context() if insecure else None
    try:
        with urllib.request.urlopen(req, body, timeout=30, context=ctx) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(msg).get("message", msg)
        except Exception:
            pass
        log.warning("API %s %s -> HTTP %d: %s", method, path, e.code, msg)
        raise ApiError(f"HTTP {e.code}: {msg}")
    except urllib.error.URLError as e:
        log.warning("API %s %s -> %s", method, path, e.reason)
        raise ApiError(str(e.reason))


def api_paged(path, params=None, limit=50):
    res, page = [], 1
    while True:
        p = dict(params or {}, page=page, limit=limit)
        chunk = api("GET", path, params=p)
        if isinstance(chunk, dict):  # es. /repos/search
            chunk = chunk.get("data", [])
        res += chunk or []
        if not chunk or len(chunk) < limit:
            return res
        page += 1


# ----------------------------------------------------------------------------
# Thread
# ----------------------------------------------------------------------------
class Bridge(QObject):
    call = Signal(object)

    def __init__(self):
        super().__init__()
        self.call.connect(self._run)

    @Slot(object)
    def _run(self, f):
        f()


bridge: Bridge | None = None


class Worker(QRunnable):
    def __init__(self, fn, ok, fail):
        super().__init__()
        self.fn, self.ok, self.fail = fn, ok, fail

    def run(self):
        ok, fail = self.ok, self.fail
        try:
            res = self.fn()
        except Exception as e:  # noqa
            m = str(e) or e.__class__.__name__
            bridge.call.emit(lambda: fail(m))
            return
        bridge.call.emit(lambda: ok(res))


# ----------------------------------------------------------------------------
# Utilità UI
# ----------------------------------------------------------------------------
def ask(parent, text, title=tr("Conferma")):
    return QMessageBox.question(parent, title, text) == QMessageBox.StandardButton.Yes


_icons = {}


def badge(letter, color):
    key = (letter, color)
    if key not in _icons:
        pm = QPixmap(16, 16)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(*color))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(1, 1, 14, 14, 3, 3)
        p.setPen(QColor("white"))
        f = QFont()
        f.setBold(True)
        f.setPixelSize(11)
        p.setFont(f)
        p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, letter)
        p.end()
        _icons[key] = QIcon(pm)
    return _icons[key]


def status_info(e):
    code = e["x"] + e["y"]
    if code in CONFLICT_CODES or "U" in code:
        return "!", (160, 90, 220), tr("Conflitto")
    if code == "??":
        return "+", (46, 160, 67), tr("Nuovo")
    if "D" in code:
        return "-", (218, 54, 51), tr("Eliminato")
    if "R" in code:
        return "R", (56, 139, 253), tr("Rinominato")
    if "A" in code:
        return "+", (46, 160, 67), tr("Aggiunto")
    return "M", (210, 153, 34), tr("Modificato")


class DiffHighlighter(QSyntaxHighlighter):
    def __init__(self, doc):
        super().__init__(doc)

        def fmt(bg=None, fg=None, bold=False):
            f = QTextCharFormat()
            if bg:
                f.setBackground(QColor(*bg))
            if fg:
                f.setForeground(QColor(*fg))
            if bold:
                f.setFontWeight(QFont.Weight.Bold)
            return f
        self.add = fmt(bg=(46, 160, 67, 80))
        self.rem = fmt(bg=(248, 81, 73, 80))
        self.hunk = fmt(bg=(56, 139, 253, 60))
        self.meta = fmt(fg=(140, 140, 140), bold=True)

    def highlightBlock(self, t):
        if t.startswith(("+++", "---", "diff ", "index ", "new file", "deleted file", "similarity", "rename ")):
            self.setFormat(0, len(t), self.meta)
        elif t.startswith("@@"):
            self.setFormat(0, len(t), self.hunk)
        elif t.startswith("+"):
            self.setFormat(0, len(t), self.add)
        elif t.startswith("-"):
            self.setFormat(0, len(t), self.rem)


class DiffView(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        f = QFont("Consolas")
        f.setStyleHint(QFont.StyleHint.Monospace)
        f.setPointSize(10)
        self.setFont(f)
        self.hl = DiffHighlighter(self.document())

    def show_diff(self, text):
        self.setPlainText(text)


class DiffPane(QWidget):
    """``DiffView`` con barra di ricerca full-text (Ctrl+F).

    Evidenzia tutte le occorrenze nel documento; Invio/«Successivo»
    porta alla corrispondenza seguente, Maiusc+Invio alla precedente.
    Espone ``show_diff`` come il ``DiffView`` interno (``.view``).
    """

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.view = DiffView()
        self.bar = QWidget()
        self.bar.hide()
        bl = QHBoxLayout(self.bar)
        bl.setContentsMargins(6, 3, 6, 3)
        self.find_edit = QLineEdit(placeholderText=tr("Cerca nel diff…"))
        self.find_edit.setClearButtonEnabled(True)
        self.find_edit.textChanged.connect(self.highlight)
        self.find_edit.returnPressed.connect(self.find_next)
        self.count_lbl = QLabel("")
        prev_b = QPushButton("↑")
        prev_b.setFixedWidth(30)
        prev_b.setToolTip(tr("Precedente"))
        prev_b.clicked.connect(self.find_prev)
        next_b = QPushButton("↓")
        next_b.setFixedWidth(30)
        next_b.setToolTip(tr("Successivo"))
        next_b.clicked.connect(self.find_next)
        x_b = QPushButton("✕")
        x_b.setFixedWidth(30)
        x_b.clicked.connect(self.hide_find)
        bl.addWidget(QLabel(tr("Trova:")))
        bl.addWidget(self.find_edit, 1)
        bl.addWidget(self.count_lbl)
        bl.addWidget(prev_b)
        bl.addWidget(next_b)
        bl.addWidget(x_b)
        lay.addWidget(self.bar)
        lay.addWidget(self.view, 1)
        QShortcut(QKeySequence.StandardKey.Find, self.view, self.show_find)
        QShortcut(QKeySequence("Esc"), self.find_edit, self.hide_find)

    def show_diff(self, text):
        self.view.show_diff(text)
        self.highlight(self.find_edit.text())

    def show_find(self):
        self.bar.show()
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def hide_find(self):
        self.bar.hide()
        self.highlight("")
        self.view.setFocus()

    def highlight(self, text):
        """Evidenzia tutte le occorrenze di ``text`` nel diff."""
        sels = []
        n = 0
        if text:
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(227, 179, 65, 70))
            cur = QTextCursor(self.view.document())
            cur.movePosition(QTextCursor.MoveOperation.Start)
            while True:
                cur = self.view.document().find(text, cur)
                if cur.isNull():
                    break
                s = QTextEdit.ExtraSelection()
                s.format = fmt
                s.cursor = cur
                sels.append(s)
                n += 1
                if n > 5000:
                    break
        self.count_lbl.setText(str(n) if text else "")
        self.view.setExtraSelections(sels)

    def find_next(self):
        t = self.find_edit.text()
        if t:
            if not self.view.find(t):
                self.view.moveCursor(QTextCursor.MoveOperation.Start)
                self.view.find(t)

    def find_prev(self):
        t = self.find_edit.text()
        if t:
            if not self.view.find(t, QTextDocument.FindFlag.FindBackward):
                self.view.moveCursor(QTextCursor.MoveOperation.End)
                self.view.find(t, QTextDocument.FindFlag.FindBackward)


class ImageDiff(QWidget):
    """Anteprima affiancata di un'immagine modificata (prima/dopo)."""

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        self.old_lbl = self._cell()
        self.new_lbl = self._cell()
        lay.addWidget(self.old_lbl, 1)
        lay.addWidget(self.new_lbl, 1)

    @staticmethod
    def _cell():
        lbl = QLabel(tr("(nessuna immagine)"))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setScaledContents(False)
        return lbl

    def _set(self, lbl, data, title):
        if not data:
            lbl.setPixmap(QPixmap())
            lbl.setText(title + "\n" + tr("(nessuna immagine)"))
            return
        pm = QPixmap()
        pm.loadFromData(data)
        if pm.isNull():
            lbl.setPixmap(QPixmap())
            lbl.setText(title + "\n" + tr("(formato non supportato)"))
            return
        w = max(64, self.width() // 2 - 32)
        lbl.setPixmap(pm.scaled(w, 480, Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation))
        lbl.setText("")

    def show_images(self, old_data, new_data):
        self._set(self.old_lbl, old_data, tr("Prima"))
        self._set(self.new_lbl, new_data, tr("Dopo"))


class GraphDelegate(QStyledItemDelegate):
    """Disegna il grafo dei branch nella prima colonna della cronologia.

    Ogni item porta in ``GR`` una tupla
    ``(lane, expected, up, down, edges)`` dove ``lane`` è la corsia del
    commit, ``expected`` indica se la corsia arriva dall'alto, ``up`` e
    ``down`` gli insiemi di corsie attive sopra/sotto la riga e ``edges``
    le diagonali ``(da_corsia, a_corsia)`` verso i genitori.
    """

    STEP = 14

    def paint(self, painter, option, index):
        data = index.data(GR)
        if not data:
            super().paint(painter, option, index)
            return
        lane, expected, up, down, edges = data
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = option.rect
        cy = r.y() + r.height() // 2
        top, bottom = r.y(), r.y() + r.height()

        def lx(l):
            return r.x() + 8 + l * self.STEP

        def pen(l):
            return QColor(GRAPH_COLORS[l % len(GRAPH_COLORS)])

        # segmenti verticali delle corsie attive
        for l in up:
            if l != lane:
                painter.setPen(pen(l))
                painter.drawLine(lx(l), top, lx(l), bottom)
        for l in down:
            painter.setPen(pen(l))
            painter.drawLine(lx(l), cy, lx(l), bottom)
        if expected:
            painter.setPen(pen(lane))
            painter.drawLine(lx(lane), top, lx(lane), cy)
        # diagonali verso i genitori (merge/split)
        for a, b in edges:
            painter.setPen(pen(b))
            painter.drawLine(lx(a), cy, lx(b), bottom)
        # nodo del commit
        painter.setBrush(pen(lane))
        painter.setPen(pen(lane))
        painter.drawEllipse(QPoint(lx(lane), cy), 4, 4)
        painter.restore()


def apply_theme(app):
    """Apply the Fusion dark theme (the only supported theme)."""
    app.setStyle("Fusion")
    p = QPalette()
    c = QColor
    p.setColor(QPalette.ColorRole.Window, c(36, 38, 41))
    p.setColor(QPalette.ColorRole.WindowText, c(230, 230, 230))
    p.setColor(QPalette.ColorRole.Base, c(26, 27, 30))
    p.setColor(QPalette.ColorRole.AlternateBase, c(40, 42, 46))
    p.setColor(QPalette.ColorRole.Text, c(230, 230, 230))
    p.setColor(QPalette.ColorRole.Button, c(48, 50, 54))
    p.setColor(QPalette.ColorRole.ButtonText, c(230, 230, 230))
    p.setColor(QPalette.ColorRole.ToolTipBase, c(48, 50, 54))
    p.setColor(QPalette.ColorRole.ToolTipText, c(230, 230, 230))
    p.setColor(QPalette.ColorRole.Highlight, c(47, 129, 247))
    p.setColor(QPalette.ColorRole.HighlightedText, c(255, 255, 255))
    p.setColor(QPalette.ColorRole.PlaceholderText, c(130, 130, 130))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, c(120, 120, 120))
    p.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, c(120, 120, 120))
    app.setPalette(p)


def open_terminal(path):
    if os.name == "nt":
        subprocess.Popen(["cmd.exe", "/K"], cwd=path,
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        for t in ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm"):
            try:
                subprocess.Popen([t], cwd=path)
                return
            except FileNotFoundError:
                continue


GITIGNORES = {
    tr("Nessuno"): "",
    "Python": "__pycache__/\n*.py[cod]\n.venv/\nvenv/\n*.egg-info/\ndist/\nbuild/\n.env\n",
    "Node": "node_modules/\nnpm-debug.log*\ndist/\n.env\n",
    "Visual Studio": ".vs/\nbin/\nobj/\n*.user\n*.suo\n",
    "Java": "*.class\ntarget/\n*.jar\n.idea/\n",
}


# ----------------------------------------------------------------------------
# Dialoghi
# ----------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(tr("Opzioni"))
        self.resize(520, 0)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.server = QLineEdit(cfg("server", ""))
        self.server.setPlaceholderText("https://gitea.miodominio.it")
        self.token = QLineEdit(get_token())
        self.token.setEchoMode(QLineEdit.EchoMode.Password)
        self.insecure = QCheckBox(tr("Ignora errori certificato SSL (certificati self-signed)"))
        self.insecure.setChecked(cfg("insecure", False))
        self.name = QLineEdit(run_git(["config", "--global", "user.name"], check=False)[1].strip())
        self.email = QLineEdit(run_git(["config", "--global", "user.email"], check=False)[1].strip())
        self.branch = QLineEdit(cfg("default_branch", "main"))
        self.editor = QLineEdit(cfg("editor", "code"))
        self.pull = QComboBox()
        for label, v in ((tr("Merge"), "merge"), (tr("Rebase"), "rebase"), (tr("Solo fast-forward"), "ff")):
            self.pull.addItem(label, v)
        self.pull.setCurrentIndex(max(0, self.pull.findData(cfg("pull", "merge"))))
        self.lang = QComboBox()
        for label, v in (("Italiano", "it"), ("English", "en")):
            self.lang.addItem(label, v)
        self.lang.setCurrentIndex(max(0, self.lang.findData(cfg("language", "it"))))
        self.oauth_id = QLineEdit(cfg("oauth_client_id", ""))
        self.oauth_id.setPlaceholderText(tr("Client ID dell'app OAuth (opzionale)"))
        form.addRow(tr("URL server Gitea:"), self.server)
        form.addRow(tr("Token di accesso:"), self.token)
        form.addRow(tr("OAuth client ID:"), self.oauth_id)
        form.addRow("", self.insecure)
        form.addRow(tr("Nome autore Git:"), self.name)
        form.addRow(tr("Email autore Git:"), self.email)
        form.addRow(tr("Branch predefinito:"), self.branch)
        form.addRow(tr("Strategia pull:"), self.pull)
        form.addRow(tr("Editor esterno:"), self.editor)
        self.sign = QCheckBox(tr("Firma i commit (GPG/SSH)"))
        self.sign.setChecked(cfg("sign_commits", False))
        self.sign_key = QLineEdit(cfg("signing_key", ""))
        self.sign_key.setPlaceholderText(
            tr("ID chiave GPG o percorso chiave SSH (vuoto = predefinita)"))
        form.addRow("", self.sign)
        form.addRow(tr("Chiave di firma:"), self.sign_key)
        form.addRow(tr("Lingua:"), self.lang)
        lay.addLayout(form)
        hint = QLabel(tr('Crea un token in Gitea: <i>Impostazioni → Applicazioni → Genera token</i> '
                         '(permessi: repository e organization in lettura/scrittura).'))
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.result_lbl = QLabel("")
        lay.addWidget(self.result_lbl)
        row = QHBoxLayout()
        b_test = QPushButton(tr("Verifica connessione"))
        b_test.clicked.connect(self.test)
        b_tok = QPushButton(tr("Apri pagina token"))
        b_tok.clicked.connect(self.open_tokens)
        b_oauth = QPushButton(tr("Accedi con OAuth"))
        b_oauth.clicked.connect(self.oauth_login)
        b_ok = QPushButton(tr("Salva"))
        b_ok.setDefault(True)
        b_ok.clicked.connect(self.save)
        b_ko = QPushButton(tr("Annulla"))
        b_ko.clicked.connect(self.reject)
        row.addWidget(b_test)
        row.addWidget(b_tok)
        row.addWidget(b_oauth)
        row.addStretch()
        row.addWidget(b_ok)
        row.addWidget(b_ko)
        lay.addLayout(row)

    def open_tokens(self):
        s = self.server.text().strip().rstrip("/")
        if s:
            QDesktopServices.openUrl(QUrl(s + "/user/settings/applications"))

    def oauth_login(self):
        """Avvia il flusso OAuth2 authorization code con redirect su localhost.

        Avvia un server HTTP temporaneo su 127.0.0.1:8765, apre il browser
        su /login/oauth/authorize e scambia il code ricevuto con
        /login/oauth/access_token. Richiede un'app OAuth registrata in
        Gitea con redirect URI ``http://127.0.0.1:8765/callback``.
        """
        srv = self.server.text().strip().rstrip("/")
        cid = self.oauth_id.text().strip()
        if not srv or not cid:
            QMessageBox.warning(
                self, APP,
                tr("Configura URL server e OAuth client ID per il login OAuth.\n"
                   "Registra un'app OAuth in Gitea con redirect "
                   "http://127.0.0.1:8765/callback"))
            return
        state = secrets.token_urlsafe(16)
        redirect = "http://127.0.0.1:8765/callback"
        result = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.urlparse(self.path).query
                params = urllib.parse.parse_qs(q)
                if params.get("state", [""])[0] == state:
                    result["code"] = params.get("code", [""])[0]
                    result["error"] = params.get("error", [""])[0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<h3>Login completato. Puoi chiudere questa pagina.</h3>")

            def log_message(self, *a):
                pass

        try:
            srv_http = http.server.HTTPServer(("127.0.0.1", 8765), Handler)
        except OSError as e:
            QMessageBox.warning(self, APP, tr("Porta 8765 occupata: {e}").format(e=e))
            return
        srv_http.timeout = 2
        url = (srv + "/login/oauth/authorize?response_type=code&client_id="
               + urllib.parse.quote(cid)
               + "&redirect_uri=" + urllib.parse.quote(redirect)
               + "&state=" + state)
        QDesktopServices.openUrl(QUrl(url))
        self.result_lbl.setText(tr("Attesa login nel browser…"))

        def wait_code():
            import time
            end = time.time() + 120
            while time.time() < end and "code" not in result:
                srv_http.handle_request()
            srv_http.server_close()
            code = result.get("code")
            if not code:
                raise ApiError(result.get("error") or tr("Timeout login OAuth"))
            body = urllib.parse.urlencode({
                "grant_type": "authorization_code",
                "client_id": cid,
                "code": code,
                "redirect_uri": redirect,
            }).encode()
            req = urllib.request.Request(
                srv + "/login/oauth/access_token", data=body, method="POST")
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
            ctx = ssl._create_unverified_context() if self.insecure.isChecked() else None
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                data = json.loads(r.read())
            return data["access_token"]

        def ok(tok):
            self.token.setText(tok)
            self.result_lbl.setText(tr("✔ Token OAuth ottenuto"))

        self.main.run_async(wait_code, ok,
                            lambda e: self.result_lbl.setText(tr("✘ {e}").format(e=e)),
                            block=False)

    def test(self):
        s, t, i = self.server.text().strip(), self.token.text().strip(), self.insecure.isChecked()
        self.result_lbl.setText(tr("Connessione…"))
        self.main.run_async(
            lambda: api("GET", "/user", server=s, token=t, insecure=i),
            lambda u: self.result_lbl.setText(tr("✔ Connesso come {login} ({email})").format(login=u.get('login'), email=u.get('email', ''))),
            lambda e: self.result_lbl.setText(tr("✘ {e}").format(e=e)), block=False)

    def save(self):
        set_cfg("server", self.server.text().strip().rstrip("/"))
        set_token(self.token.text().strip())
        set_cfg("oauth_client_id", self.oauth_id.text().strip())
        set_cfg("insecure", self.insecure.isChecked())
        set_cfg("default_branch", self.branch.text().strip() or "main")
        set_cfg("editor", self.editor.text().strip())
        set_cfg("pull", self.pull.currentData())
        set_cfg("sign_commits", self.sign.isChecked())
        set_cfg("signing_key", self.sign_key.text().strip())
        new_lang = self.lang.currentData()
        set_cfg("language", new_lang)
        for k, v in (("user.name", self.name.text().strip()), ("user.email", self.email.text().strip())):
            if v:
                run_git(["config", "--global", k, v], check=False)
        if new_lang != lang_mgr.language:
            lang_mgr.set_language(new_lang)
            self.main.retranslate()
        self.accept()


class CloneDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(tr("Clona repository"))
        self.resize(620, 520)
        lay = QVBoxLayout(self)
        self.tabs = QTabWidget()
        lay.addWidget(self.tabs)
        w1 = QWidget()
        l1 = QVBoxLayout(w1)
        self.filter = QLineEdit(placeholderText=tr("Filtra i repository del server…"))
        self.filter.textChanged.connect(self.apply_filter)
        self.listw = QListWidget()
        self.listw.currentItemChanged.connect(self.on_sel)
        self.info = QLabel(tr("Caricamento repository da Gitea…"))
        l1.addWidget(self.filter)
        l1.addWidget(self.listw)
        l1.addWidget(self.info)
        self.tabs.addTab(w1, "Gitea")
        w2 = QWidget()
        l2 = QFormLayout(w2)
        self.url = QLineEdit(placeholderText=tr("https://server/utente/repo.git oppure git@server:utente/repo.git"))
        self.url.textChanged.connect(self.on_url)
        l2.addRow("URL:", self.url)
        self.tabs.addTab(w2, "URL")
        row = QHBoxLayout()
        self.path = QLineEdit(cfg("clone_dir", os.path.join(os.path.expanduser("~"), "Documents", "Gitea")))
        b = QPushButton(tr("Sfoglia…"))
        b.clicked.connect(self.browse)
        row.addWidget(QLabel(tr("Percorso locale:")))
        row.addWidget(self.path)
        row.addWidget(b)
        lay.addLayout(row)
        btns = QHBoxLayout()
        btns.addStretch()
        self.ok = QPushButton(tr("Clona"))
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        btns.addWidget(self.ok)
        btns.addWidget(ko)
        lay.addLayout(btns)
        self.base = self.path.text()
        if main.need_server(silent=True):
            main.run_async(lambda: api_paged("/user/repos"), self.fill,
                           lambda e: self.info.setText(tr("Errore: {e}").format(e=e)), block=False)
        else:
            self.info.setText(tr("Server non configurato: usa la scheda URL o configura File > Opzioni."))

    def fill(self, repos):
        self.listw.clear()
        for r in sorted(repos, key=lambda x: x["full_name"].lower()):
            it = QListWidgetItem(("🔒 " if r.get("private") else "") + r["full_name"]
                                 + (f" — {r['description']}" if r.get("description") else ""))
            it.setData(UR, (r["clone_url"], r["name"]))
            self.listw.addItem(it)
        self.info.setText(tr("{n} repository disponibili").format(n=len(repos)))

    def apply_filter(self, t):
        for i in range(self.listw.count()):
            self.listw.item(i).setHidden(t.lower() not in self.listw.item(i).text().lower())

    def on_sel(self, cur, _):
        if cur:
            self.path.setText(os.path.join(self.base, cur.data(UR)[1]))

    def on_url(self, t):
        m = parse_remote(t)
        if m:
            self.path.setText(os.path.join(self.base, m[1]))

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("Cartella di destinazione"), self.base)
        if d:
            self.base = d
            cur = self.listw.currentItem()
            name = cur.data(UR)[1] if (cur and self.tabs.currentIndex() == 0) else (
                (parse_remote(self.url.text()) or ("", ""))[1])
            self.path.setText(os.path.join(d, name) if name else d)

    def values(self):
        if self.tabs.currentIndex() == 0:
            cur = self.listw.currentItem()
            url = cur.data(UR)[0] if cur else ""
        else:
            url = self.url.text().strip()
        return url, self.path.text().strip()


class NewRepoDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("Crea nuovo repository locale"))
        self.resize(480, 0)
        f = QFormLayout(self)
        self.name = QLineEdit()
        self.desc = QLineEdit()
        self.path = QLineEdit(cfg("clone_dir", os.path.join(os.path.expanduser("~"), "Documents", "Gitea")))
        b = QPushButton(tr("Sfoglia…"))
        b.clicked.connect(self.browse)
        row = QHBoxLayout()
        row.addWidget(self.path)
        row.addWidget(b)
        self.readme = QCheckBox(tr("Inizializza con un README"))
        self.readme.setChecked(True)
        self.ign = QComboBox()
        self.ign.addItems(list(GITIGNORES))
        self.branch = QLineEdit(cfg("default_branch", "main"))
        f.addRow(tr("Nome:"), self.name)
        f.addRow(tr("Descrizione:"), self.desc)
        f.addRow(tr("Percorso:"), row)
        f.addRow("", self.readme)
        f.addRow(tr(".gitignore:"), self.ign)
        f.addRow(tr("Branch iniziale:"), self.branch)
        bb = QHBoxLayout()
        ok = QPushButton(tr("Crea"))
        ok.setDefault(True)
        ok.clicked.connect(self.check)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        bb.addStretch()
        bb.addWidget(ok)
        bb.addWidget(ko)
        f.addRow(bb)

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("Cartella"), self.path.text())
        if d:
            self.path.setText(d)

    def check(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, APP, tr("Inserisci un nome."))
            return
        self.accept()


class PublishDialog(QDialog):
    def __init__(self, parent, repo_name, me, orgs):
        super().__init__(parent)
        self.setWindowTitle(tr("Pubblica repository su Gitea"))
        self.resize(460, 0)
        f = QFormLayout(self)
        self.name = QLineEdit(repo_name)
        self.desc = QLineEdit()
        self.owner = QComboBox()
        self.owner.addItem(me, me)
        for o in orgs:
            self.owner.addItem(o["username"] if "username" in o else o.get("name", ""),
                               o["username"] if "username" in o else o.get("name", ""))
        self.priv = QCheckBox(tr("Mantieni privato"))
        self.priv.setChecked(True)
        f.addRow(tr("Proprietario:"), self.owner)
        f.addRow(tr("Nome:"), self.name)
        f.addRow(tr("Descrizione:"), self.desc)
        f.addRow("", self.priv)
        bb = QHBoxLayout()
        ok = QPushButton(tr("Pubblica"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        bb.addStretch()
        bb.addWidget(ok)
        bb.addWidget(ko)
        f.addRow(bb)


class BranchDialog(QDialog):
    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo = repo
        self.result_data = None
        self.setWindowTitle(tr("Branch"))
        self.resize(520, 600)
        lay = QVBoxLayout(self)
        self.filter = QLineEdit(placeholderText=tr("Filtra branch…"))
        self.filter.textChanged.connect(self.apply_filter)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemDoubleClicked.connect(lambda *_: self.pick("checkout"))
        lay.addWidget(self.filter)
        lay.addWidget(self.tree)
        row = QHBoxLayout()
        for text, act in ((tr("Cambia branch"), "checkout"), (tr("Nuovo…"), "new"),
                          (tr("Unisci nel corrente"), "merge"), (tr("Rebase"), "rebase"),
                          (tr("Rinomina…"), "rename"), (tr("Elimina"), "delete")):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, a=act: self.pick(a))
            row.addWidget(b)
        lay.addLayout(row)
        self.fill()

    def fill(self):
        local, remote = self.repo.branches()
        cur = self.repo.branch()
        for title, items, is_remote in ((tr("Branch locali"), local, False), (tr("Branch remoti"), remote, True)):
            top = QTreeWidgetItem([title])
            f = top.font(0)
            f.setBold(True)
            top.setFont(0, f)
            top.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.tree.addTopLevelItem(top)
            for b in items:
                it = QTreeWidgetItem([("✓ " if (not is_remote and b == cur) else "") + b])
                it.setData(0, UR, {"full": b, "remote": is_remote,
                                   "name": b.split("/", 1)[1] if is_remote else b})
                top.addChild(it)
            top.setExpanded(True)

    def apply_filter(self, t):
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            for j in range(top.childCount()):
                top.child(j).setHidden(t.lower() not in top.child(j).text(0).lower())

    def pick(self, action):
        it = self.tree.currentItem()
        data = it.data(0, UR) if it else None
        if action != "new" and not data:
            QMessageBox.information(self, APP, tr("Seleziona un branch dall'elenco."))
            return
        self.result_data = dict(data or {}, action=action)
        self.accept()


class NewBranchDialog(QDialog):
    def __init__(self, parent, repo):
        super().__init__(parent)
        self.setWindowTitle(tr("Crea nuovo branch"))
        f = QFormLayout(self)
        self.name = QLineEdit()
        self.base = QComboBox()
        self.base.addItem(tr("Posizione corrente (HEAD)"), "")
        local, remote = repo.branches()
        for b in local + remote:
            self.base.addItem(b, b)
        self.sw = QCheckBox(tr("Passa al nuovo branch"))
        self.sw.setChecked(True)
        f.addRow(tr("Nome:"), self.name)
        f.addRow(tr("Basato su:"), self.base)
        f.addRow("", self.sw)
        bb = QHBoxLayout()
        ok = QPushButton(tr("Crea"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        bb.addStretch()
        bb.addWidget(ok)
        bb.addWidget(ko)
        f.addRow(bb)

    def values(self):
        return re.sub(r"\s+", "-", self.name.text().strip()), self.base.currentData(), self.sw.isChecked()


class PRDialog(QDialog):
    def __init__(self, parent, head, bases, default_base, title):
        super().__init__(parent)
        self.setWindowTitle(tr("Nuova pull request"))
        self.resize(520, 360)
        f = QFormLayout(self)
        self.base = QComboBox()
        self.base.addItems(bases)
        if default_base in bases:
            self.base.setCurrentText(default_base)
        self.title = QLineEdit(title)
        self.body = QPlainTextEdit()
        f.addRow(tr("Da (head):"), QLabel(f"<b>{head}</b>"))
        f.addRow(tr("Verso (base):"), self.base)
        f.addRow(tr("Titolo:"), self.title)
        f.addRow(tr("Descrizione:"), self.body)
        bb = QHBoxLayout()
        ok = QPushButton(tr("Crea pull request"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        bb.addStretch()
        bb.addWidget(ok)
        bb.addWidget(ko)
        f.addRow(bb)


class StashDialog(QDialog):
    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle(tr("Stash"))
        self.resize(760, 520)
        lay = QVBoxLayout(self)
        sp = QSplitter(Qt.Orientation.Vertical)
        self.listw = QListWidget()
        self.listw.currentItemChanged.connect(self.preview)
        self.diff = DiffPane()
        sp.addWidget(self.listw)
        sp.addWidget(self.diff)
        lay.addWidget(sp)
        row = QHBoxLayout()
        for text, fn in ((tr("Nuovo stash…"), self.new), (tr("Applica"), lambda: self.act("apply")),
                         (tr("Pop"), lambda: self.act("pop")), (tr("Elimina"), lambda: self.act("drop"))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        self.load()

    def load(self):
        self.listw.clear()
        self.diff.show_diff("")
        for line in self.repo.o("stash", "list", check=False).splitlines():
            ref = line.split(":", 1)[0]
            it = QListWidgetItem(line)
            it.setData(UR, ref)
            self.listw.addItem(it)

    def preview(self, cur, _):
        if cur:
            self.diff.show_diff(self.repo.g("stash", "show", "-p", "--include-untracked",
                                            cur.data(UR), check=False)[1])

    def new(self):
        msg, ok = QInputDialog.getText(self, tr("Nuovo stash"), tr("Messaggio (opzionale):"))
        if ok:
            try:
                self.repo.g("stash", "push", "-u", "-m", msg or tr("Stash da Gitea Desktop"))
            except GitError as e:
                QMessageBox.warning(self, APP, str(e))
            self.load()

    def act(self, what):
        cur = self.listw.currentItem()
        if not cur:
            return
        try:
            self.repo.g("stash", what, cur.data(UR))
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
        self.load()


class HunkStageDialog(QDialog):
    """Staging per hunk: seleziona i blocchi da mettere in stage.

    Il diff è quello worktree→index (``git diff``); gli hunk scelti
    vengono applicati all'indice con ``git apply --cached``.
    """

    def __init__(self, parent, repo, path):
        super().__init__(parent)
        self.repo, self.path = repo, path
        self.setWindowTitle(tr("Stage hunk — {path}").format(path=path))
        self.resize(900, 620)
        lay = QVBoxLayout(self)
        diff = repo.o("diff", "--no-color", "--no-ext-diff", "-M", "--", path,
                      check=False)
        self.header, self.hunks = parse_hunks(diff)
        info = QLabel(tr("{n} hunk da mettere in stage").format(n=len(self.hunks)))
        lay.addWidget(info)
        sp = QSplitter(Qt.Orientation.Vertical)
        self.listw = QListWidget()
        self.listw.currentItemChanged.connect(self.preview)
        for i, h in enumerate(self.hunks):
            first = h.splitlines()[0] if h.splitlines() else f"hunk {i + 1}"
            it = QListWidgetItem(first)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked)
            it.setData(UR, h)
            it.setToolTip(tr("Hunk {n}").format(n=i + 1))
            self.listw.addItem(it)
        self.diff = DiffPane()
        sp.addWidget(self.listw)
        sp.addWidget(self.diff)
        sp.setSizes([200, 400])
        lay.addWidget(sp)
        row = QHBoxLayout()
        b_all = QPushButton(tr("Seleziona tutti"))
        b_all.clicked.connect(lambda: self._check(True))
        b_none = QPushButton(tr("Deseleziona tutti"))
        b_none.clicked.connect(lambda: self._check(False))
        b_ok = QPushButton(tr("Stage hunk selezionati"))
        b_ok.setDefault(True)
        b_ok.clicked.connect(self.stage)
        b_ko = QPushButton(tr("Chiudi"))
        b_ko.clicked.connect(self.reject)
        row.addWidget(b_all)
        row.addWidget(b_none)
        row.addStretch()
        row.addWidget(b_ok)
        row.addWidget(b_ko)
        lay.addLayout(row)

    def _check(self, on):
        for i in range(self.listw.count()):
            self.listw.item(i).setCheckState(
                Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)

    def preview(self, cur, _):
        self.diff.show_diff(cur.data(UR) if cur else "")

    def stage(self):
        sel = [self.listw.item(i).data(UR) for i in range(self.listw.count())
               if self.listw.item(i).checkState() == Qt.CheckState.Checked]
        if not sel:
            QMessageBox.information(self, APP, tr("Seleziona almeno un hunk."))
            return
        patch = self.header + "".join(sel)
        try:
            self.repo.g("apply", "--cached", "--whitespace=nowarn", input=patch)
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
            return
        self.accept()


class SubmodulesDialog(QDialog):
    """Gestione dei submodule del repository corrente."""

    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle(tr("Submodule"))
        self.resize(680, 420)
        lay = QVBoxLayout(self)
        self.listw = QListWidget()
        lay.addWidget(self.listw)
        row = QHBoxLayout()
        for text, fn in ((tr("Aggiorna tutti"), self.update_all),
                         (tr("Aggiungi…"), self.add),
                         (tr("Sincronizza"), self.sync),
                         (tr("Apri cartella"), self.open_dir),
                         (tr("Deinizializza"), self.deinit)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        self.load()

    def load(self):
        self.listw.clear()
        out = self.repo.o("submodule", "status", "--recursive", check=False)
        if not out.strip():
            self.listw.addItem(QListWidgetItem(tr("(nessun submodule)")))
            return
        for line in out.splitlines():
            it = QListWidgetItem(line)
            parts = line.strip().split()
            it.setData(UR, parts[1] if len(parts) > 1 else "")
            self.listw.addItem(it)

    def _cur_path(self):
        it = self.listw.currentItem()
        return it.data(UR) if it and it.data(UR) else None

    def _run(self, args):
        try:
            self.repo.g(*args)
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
        self.load()

    def update_all(self):
        self._run(["submodule", "update", "--init", "--recursive"])

    def add(self):
        url, ok = QInputDialog.getText(self, tr("Aggiungi submodule"),
                                       tr("URL del repository:"))
        if not ok or not url.strip():
            return
        path, ok = QInputDialog.getText(
            self, tr("Aggiungi submodule"),
            tr("Percorso locale (vuoto = nome del repo):"))
        if not ok:
            return
        args = ["submodule", "add", url.strip()]
        if path.strip():
            args.append(path.strip())
        self._run(args)

    def sync(self):
        self._run(["submodule", "sync", "--recursive"])

    def open_dir(self):
        p = self._cur_path()
        if p:
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(os.path.join(self.repo.path, p)))

    def deinit(self):
        p = self._cur_path()
        if p and ask(self, tr("Deinizializzare il submodule '{p}'?").format(p=p)):
            self._run(["submodule", "deinit", "-f", p])


class LfsDialog(QDialog):
    """Gestione di Git LFS per il repository corrente."""

    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle("Git LFS")
        self.resize(720, 460)
        lay = QVBoxLayout(self)
        self.lfs_ok = repo.ok("lfs", "version")
        if not self.lfs_ok:
            info = QLabel(tr("Git LFS non è installato. Installalo e riavvia l'app."))
            info.setWordWrap(True)
            lay.addWidget(info)
        self.patterns = QListWidget()
        self.patterns.setMaximumHeight(120)
        self.files_lw = QListWidget()
        lay.addWidget(QLabel(tr("Pattern tracciati (.gitattributes):")))
        lay.addWidget(self.patterns)
        lay.addWidget(QLabel(tr("File LFS:")))
        lay.addWidget(self.files_lw, 1)
        row = QHBoxLayout()
        for text, fn in ((tr("Inizializza LFS"), self.install),
                         (tr("Traccia pattern…"), self.track),
                         (tr("Pull LFS"), self.pull),
                         (tr("Ambiente"), self.env)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            b.setEnabled(self.lfs_ok)
            row.addWidget(b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        if self.lfs_ok:
            self.load()

    def load(self):
        self.patterns.clear()
        gitattr = os.path.join(self.repo.path, ".gitattributes")
        try:
            lines = open(gitattr, encoding="utf-8").read().splitlines()
        except OSError:
            lines = []
        pats = [l.split()[0] for l in lines if "filter=lfs" in l]
        for p in pats:
            self.patterns.addItem(QListWidgetItem(p))
        if not pats:
            self.patterns.addItem(QListWidgetItem(tr("(nessun pattern)")))
        self.files_lw.clear()
        out = self.repo.o("lfs", "ls-files", "--long", check=False)
        if out.strip():
            for line in out.splitlines():
                self.files_lw.addItem(QListWidgetItem(line))
        else:
            self.files_lw.addItem(QListWidgetItem(tr("(nessun file LFS)")))

    def _run(self, args):
        try:
            self.repo.g(*args)
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
        self.load()

    def install(self):
        self._run(["lfs", "install", "--local"])

    def track(self):
        pat, ok = QInputDialog.getText(self, tr("Traccia pattern"),
                                       tr("Pattern da tracciare (es. *.psd):"))
        if ok and pat.strip():
            self._run(["lfs", "track", pat.strip()])

    def pull(self):
        self._run(["lfs", "pull"])

    def env(self):
        out = self.repo.o("lfs", "env", check=False)
        QMessageBox.information(self, tr("Ambiente Git LFS"), out or "—")


class NotificationsDialog(QDialog):
    """Notifiche Gitea: elenco, apertura nel browser, marcatura come lette.

    Le chiamate API sono delegate a ``win.run_async`` così il dialogo
    resta reattivo; ``win`` deve essere la ``MainWindow``.
    """

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr("Notifiche Gitea"))
        self.resize(760, 480)
        lay = QVBoxLayout(self)
        self.info = QLabel(tr("Caricamento…"))
        lay.addWidget(self.info)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Tipo"), tr("Titolo"), tr("Repository"), tr("Aggiornata")])
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(1, 330)
        self.tree.setColumnWidth(2, 200)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_sel())
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        for text, fn in ((tr("Aggiorna"), self.load),
                         (tr("Apri nel browser"), self.open_sel),
                         (tr("Segna come letta"), self.mark_one),
                         (tr("Segna tutte come lette"), self.mark_all)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.setStyleSheet("background:#c0392b;color:white;padding:4px 14px;")
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        self.load()

    def load(self):
        self.info.setText(tr("Caricamento…"))
        self.win.run_async(lambda: api_paged("/notifications"),
                           self.fill, self._fail, block=False)

    def _fail(self, e):
        self.info.setText(str(e))

    def fill(self, items):
        self.tree.clear()
        for n in items or []:
            subj = n.get("subject") or {}
            repo = (n.get("repository") or {}).get("full_name", "")
            date = (n.get("updated_at") or "")[:16].replace("T", " ")
            it = QTreeWidgetItem([subj.get("type", "?"), subj.get("title", ""),
                                  repo, date])
            it.setData(0, UR, n)
            if n.get("unread"):
                f = it.font(1)
                f.setBold(True)
                for col in range(4):
                    it.setFont(col, f)
            self.tree.addTopLevelItem(it)
        n_un = sum(1 for n in items or [] if n.get("unread"))
        self.info.setText(tr("{n} notifiche, {u} non lette").format(
            n=len(items or []), u=n_un))

    def _sel(self):
        it = self.tree.currentItem()
        return it.data(0, UR) if it else None

    @staticmethod
    def _html_url(n):
        """URL web della risorsa notificata (subject.html_url o derivato)."""
        subj = n.get("subject") or {}
        if subj.get("html_url"):
            return subj["html_url"]
        u = subj.get("url", "")
        srv = cfg("server", "").rstrip("/")
        api_base = srv + "/api/v1/repos"
        if u.startswith(api_base):
            return srv + u[len(api_base):]
        return (n.get("repository") or {}).get("html_url", "")

    def open_sel(self):
        n = self._sel()
        if not n:
            return
        u = self._html_url(n)
        if u:
            QDesktopServices.openUrl(QUrl(u))

    def mark_one(self):
        n = self._sel()
        if not n:
            return
        tid = n["id"]
        self.win.run_async(lambda: api("PATCH", f"/notifications/threads/{tid}"),
                           lambda _: self.load(), self._fail, block=False)

    def mark_all(self):
        self.win.run_async(lambda: api("PUT", "/notifications",
                                       params={"all": "true"}),
                           lambda _: self.load(), self._fail, block=False)


class ContribChart(QWidget):
    """Grafico a barre orizzontali dei commit per autore."""

    def __init__(self):
        super().__init__()
        self.data = []  # [(nome, count)]
        self.setMinimumHeight(160)

    def set_data(self, data):
        self.data = data
        self.setMinimumHeight(max(160, len(data) * 28 + 30))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        fg = pal.color(QPalette.ColorRole.Text)
        base = pal.color(QPalette.ColorRole.Base)
        p.setPen(fg)
        if not self.data:
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       tr("(nessun dato)"))
            return
        top = 10
        row_h = 26
        name_w = max(p.fontMetrics().horizontalAdvance(n) for n, _ in self.data) + 12
        cnt_w = 50
        bar_w = self.width() - name_w - cnt_w - 16
        mx = max(c for _, c in self.data) or 1
        for i, (name, cnt) in enumerate(self.data):
            y = top + i * row_h
            p.setPen(fg)
            p.drawText(QRect(4, y, name_w - 8, row_h - 6),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       name)
            w = max(2, int(bar_w * cnt / mx))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(GRAPH_COLORS[i % len(GRAPH_COLORS)]))
            p.drawRoundedRect(name_w, y + 2, w, row_h - 10, 3, 3)
            p.setPen(fg)
            p.drawText(QRect(name_w + w + 6, y, cnt_w, row_h - 6),
                       Qt.AlignmentFlag.AlignVCenter, str(cnt))
        p.end()


class ContributorsDialog(QDialog):
    """Grafico dei contributi (commit) per autore del repository corrente."""

    def __init__(self, parent, repo):
        super().__init__(parent)
        self.setWindowTitle(tr("Contributi per autore"))
        self.resize(640, 480)
        lay = QVBoxLayout(self)
        self.info = QLabel("")
        lay.addWidget(self.info)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.chart = ContribChart()
        scroll.setWidget(self.chart)
        lay.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.setStyleSheet("background:#c0392b;color:white;padding:4px 14px;")
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        out = repo.o("shortlog", "-sne", "--all", "HEAD", check=False)
        data = []
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            cnt, _, name = line.partition("\t")
            name = re.sub(r"\s*<[^>]*>", "", name).strip()
            try:
                data.append((name or "?", int(cnt.strip())))
            except ValueError:
                continue
        data.sort(key=lambda t: -t[1])
        self.chart.set_data(data)
        tot = sum(c for _, c in data)
        self.info.setText(tr("{a} autori, {n} commit totali").format(
            a=len(data), n=tot))


class TagDialog(QDialog):
    """Gestione dei tag del repository: elenco, creazione, elimina, push."""

    def __init__(self, win):
        super().__init__(win)
        self.win, self.repo = win, win.repo
        self.setWindowTitle(tr("Gestione tag"))
        self.resize(620, 420)
        lay = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Tag"), tr("Commit"), tr("Messaggio")])
        self.tree.setRootIsDecorated(False)
        self.tree.setColumnWidth(0, 160)
        self.tree.setColumnWidth(1, 90)
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        for text, fn in ((tr("Nuovo tag…"), self.new_tag),
                         (tr("Elimina"), self.del_tag),
                         (tr("Push tag"), self.push_tag),
                         (tr("Push di tutti i tag"), self.push_all),
                         (tr("Aggiorna"), self.load)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.setStyleSheet("background:#c0392b;color:white;padding:4px 14px;")
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        self.load()

    def load(self):
        self.tree.clear()
        out = self.repo.o("tag", "--list",
                          "--format=%(refname:short) %(objectname:short) %(subject)",
                          check=False)
        for line in out.splitlines():
            parts = (line.split(" ", 2) + ["", "", ""])[:3]
            it = QTreeWidgetItem(parts)
            it.setData(0, UR, parts[0])
            self.tree.addTopLevelItem(it)

    def _sel(self):
        it = self.tree.currentItem()
        return it.data(0, UR) if it else None

    def new_tag(self):
        name, ok = QInputDialog.getText(self, tr("Nuovo tag"), tr("Nome del tag:"))
        if not ok or not name.strip():
            return
        name = name.strip()
        msg, ok = QInputDialog.getText(
            self, tr("Nuovo tag"),
            tr("Messaggio (vuoto = tag leggero):"))
        if not ok:
            return
        try:
            if msg.strip():
                self.repo.g("tag", "-a", name, "-m", msg.strip())
            else:
                self.repo.g("tag", name)
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
        self.load()

    def del_tag(self):
        name = self._sel()
        if not name:
            return
        if not ask(self, tr("Eliminare il tag locale '{name}'?").format(name=name)):
            return
        try:
            self.repo.g("tag", "-d", name)
        except GitError as e:
            QMessageBox.warning(self, APP, str(e))
        rem = self.repo.remote_name()
        if rem and ask(self, tr("Eliminare anche il tag '{name}' dal remoto '{rem}'?").format(
                name=name, rem=rem)):
            self.win.run_async(
                lambda: self.repo.g("push", rem, ":refs/tags/" + name, network=True),
                lambda _: self.load(), msg=tr("Eliminazione tag remoto…"))
        self.load()

    def push_tag(self):
        name = self._sel()
        rem = self.repo.remote_name()
        if not name or not rem:
            return
        self.win.run_async(lambda: self.repo.g("push", rem, name, network=True),
                           lambda _: None, msg=tr("Push del tag…"))

    def push_all(self):
        rem = self.repo.remote_name()
        if rem:
            self.win.run_async(lambda: self.repo.g("push", rem, "--tags", network=True),
                               lambda _: None, msg=tr("Push dei tag…"))


class WebhookDialog(QDialog):
    """Server webhook locale per il refresh automatico del repository.

    Riceve le notifiche ``push`` configurate in Gitea (Repository →
    Settings → Webhooks) verso ``http://<questo-pc>:<porta>/`` e provoca
    un ``refresh`` della finestra. Il server resta attivo in un thread
    demone finché non viene fermato o l'app si chiude.
    """

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr("Webhook Gitea"))
        self.resize(560, 460)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.port = QSpinBox()
        self.port.setRange(1024, 65535)
        self.port.setValue(int(cfg("webhook_port", 8766)))
        form.addRow(tr("Porta:"), self.port)
        self.secret = QLineEdit(cfg("webhook_secret", ""))
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(tr("Segreto (opz.):"), self.secret)
        lay.addLayout(form)
        ips = []
        try:
            ips.append(socket.gethostbyname(socket.gethostname()))
        except OSError:
            pass
        ips.append("127.0.0.1")
        self.url_lbl = QLabel()
        self.url_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.url_lbl.setWordWrap(True)
        lay.addWidget(self.url_lbl)
        self.status_lbl = QLabel("")
        lay.addWidget(self.status_lbl)
        self.events = QPlainTextEdit()
        self.events.setReadOnly(True)
        lay.addWidget(QLabel(tr("Eventi ricevuti:")))
        lay.addWidget(self.events, 1)
        row = QHBoxLayout()
        self.start_b = QPushButton(tr("Avvia"))
        self.start_b.clicked.connect(self.start_srv)
        self.stop_b = QPushButton(tr("Ferma"))
        self.stop_b.clicked.connect(self.stop_srv)
        row.addWidget(self.start_b)
        row.addWidget(self.stop_b)
        s = self.win.slug()
        self.create_b = QPushButton(tr("Crea webhook sul repo…"))
        self.create_b.setEnabled(bool(s))
        self.create_b.setToolTip(tr("Registra il webhook su Gitea via API"))
        self.create_b.clicked.connect(self.create_hook)
        row.addWidget(self.create_b)
        row.addStretch()
        c = QPushButton(tr("Chiudi"))
        c.setStyleSheet("background:#c0392b;color:white;padding:4px 14px;")
        c.clicked.connect(self.accept)
        row.addWidget(c)
        lay.addLayout(row)
        self._ips = ips
        self._refresh_labels()
        self.port.valueChanged.connect(lambda *_: self._refresh_labels())

    def _url(self):
        return f"http://{self._ips[0]}:{self.port.value()}/"

    def _refresh_labels(self):
        self.url_lbl.setText(
            tr("Configura in Gitea (repo → Impostazioni → Webhook → Gitea) "
               "l'URL:") + f"  {self._url()}")
        srv = self.win.webhook_srv
        running = bool(srv)
        self.status_lbl.setText(
            tr("Stato: {s}").format(s=tr("in ascolto") if running else tr("fermo")))
        self.start_b.setEnabled(not running)
        self.stop_b.setEnabled(running)

    def log_event(self, text):
        if bridge:
            bridge.call.emit(lambda: self.events.appendPlainText(text))
        else:
            self.events.appendPlainText(text)

    def start_srv(self):
        port, secret = self.port.value(), self.secret.text().strip()
        set_cfg("webhook_port", port)
        set_cfg("webhook_secret", secret)
        dlg = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n)
                if secret:
                    sig = self.headers.get("X-Gitea-Signature", "")
                    exp = hmac.new(secret.encode(), body,
                                   hashlib.sha256).hexdigest()
                    if not hmac.compare_digest(sig, exp):
                        self.send_response(403)
                        self.end_headers()
                        dlg.log_event(tr("Rifiutato: firma non valida"))
                        return
                try:
                    ev = json.loads(body or b"{}")
                except ValueError:
                    ev = {}
                self.send_response(204)
                self.end_headers()
                repo = (ev.get("repository") or {}).get("full_name", "?")
                ref = ev.get("ref", "")
                dlg.log_event(tr("{t} push su {r} {ref}").format(
                    t=time.strftime("%H:%M:%S"), r=repo, ref=ref))
                if bridge:
                    bridge.call.emit(lambda: dlg.win.refresh(True))

            def log_message(self, *a):
                pass

        try:
            srv = http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler)
        except OSError as e:
            QMessageBox.warning(self, APP,
                                tr("Porta {p} non disponibile: {e}").format(p=port, e=e))
            return
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.win.webhook_srv = srv
        self._refresh_labels()

    def stop_srv(self):
        srv = self.win.webhook_srv
        if srv:
            threading.Thread(target=srv.shutdown, daemon=True).start()
        self.win.webhook_srv = None
        self._refresh_labels()

    def create_hook(self):
        s = self.win.slug()
        if not s:
            return
        o, n = s
        data = {"type": "gitea", "active": True,
                "events": ["push", "pull_request"],
                "config": {"url": self._url(), "content_type": "json"}}
        if self.secret.text().strip():
            data["config"]["secret"] = self.secret.text().strip()

        def done(res):
            if isinstance(res, dict) and res.get("id"):
                QMessageBox.information(self, APP, tr("Webhook creato su Gitea."))
        self.win.run_async(lambda: api("POST", f"/repos/{o}/{n}/hooks", data),
                           done, lambda e: QMessageBox.warning(self, APP, e))


class CommentDialog(QDialog):
    """Nuovo commento a una issue con supporto alle @menzioni.

    ``logins`` è l'elenco dei collaboratori usato per il pulsante
    «Inserisci menzione».
    """

    def __init__(self, parent, logins=()):
        super().__init__(parent)
        self.setWindowTitle(tr("Nuovo commento"))
        self.resize(560, 320)
        lay = QVBoxLayout(self)
        self.body = QPlainTextEdit()
        self.body.setPlaceholderText(tr("Testo del commento…"))
        lay.addWidget(self.body, 1)
        row = QHBoxLayout()
        if logins:
            row.addWidget(QLabel("@"))
            self.mention = QComboBox()
            self.mention.addItems(logins)
            row.addWidget(self.mention)
            b_ins = QPushButton(tr("Inserisci menzione"))
            b_ins.clicked.connect(
                lambda: self.body.insertPlainText(
                    "@" + self.mention.currentText() + " "))
            row.addWidget(b_ins)
        row.addStretch()
        ok = QPushButton(tr("Invia"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(ko)
        lay.addLayout(row)


class IssueDialog(QDialog):
    """Dialog di creazione di una nuova issue Gitea."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("Nuova issue"))
        self.resize(520, 360)
        f = QFormLayout(self)
        self.title = QLineEdit()
        self.body = QPlainTextEdit()
        f.addRow(tr("Titolo:"), self.title)
        f.addRow(tr("Descrizione:"), self.body)
        bb = QHBoxLayout()
        ok = QPushButton(tr("Crea issue"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        bb.addStretch()
        bb.addWidget(ok)
        bb.addWidget(ko)
        f.addRow(bb)


class RepoSettingsDialog(QDialog):
    def __init__(self, parent, repo):
        super().__init__(parent)
        self.repo = repo
        self.setWindowTitle(tr("Impostazioni repository — {name}").format(name=repo.name))
        self.resize(560, 420)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)
        w = QWidget()
        f = QFormLayout(w)
        self.url = QLineEdit(repo.remote_url())
        f.addRow(tr("URL remote (origin):"), self.url)
        self.uname = QLineEdit(repo.g("config", "--local", "user.name", check=False)[1].strip())
        self.uemail = QLineEdit(repo.g("config", "--local", "user.email", check=False)[1].strip())
        f.addRow(tr("Nome autore (solo qui):"), self.uname)
        f.addRow(tr("Email autore (solo qui):"), self.uemail)
        tabs.addTab(w, tr("Generale"))
        self.ign = QPlainTextEdit()
        self.ign_path = os.path.join(repo.path, ".gitignore")
        if os.path.exists(self.ign_path):
            with open(self.ign_path, encoding="utf-8", errors="replace") as fh:
                self.ign.setPlainText(fh.read())
        tabs.addTab(self.ign, ".gitignore")
        row = QHBoxLayout()
        row.addStretch()
        ok = QPushButton(tr("Salva"))
        ok.clicked.connect(self.save)
        ko = QPushButton(tr("Annulla"))
        ko.clicked.connect(self.reject)
        row.addWidget(ok)
        row.addWidget(ko)
        lay.addLayout(row)

    def save(self):
        r = self.repo
        try:
            url = self.url.text().strip()
            if url:
                name = r.remote_name()
                if name:
                    r.g("remote", "set-url", name, url)
                else:
                    r.g("remote", "add", "origin", url)
            for k, v in (("user.name", self.uname.text().strip()), ("user.email", self.uemail.text().strip())):
                if v:
                    r.g("config", "--local", k, v)
                else:
                    r.g("config", "--local", "--unset", k, check=False)
            txt = self.ign.toPlainText()
            if txt or os.path.exists(self.ign_path):
                with open(self.ign_path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(txt)
        except (GitError, OSError) as e:
            QMessageBox.warning(self, APP, str(e))
            return
        self.accept()


# ----------------------------------------------------------------------------
# Finestra principale
# ----------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP)
        self.resize(1360, 820)
        self.repo: Repo | None = None
        self.busy = False
        self._sig = None
        self.entries = []
        self.unchecked = set()
        self.sync_mode = "fetch"
        self.webhook_srv = None
        self.pool = QThreadPool.globalInstance()
        self._build_ui()
        self._build_menu()
        self.t_refresh = QTimer(self)
        self.t_refresh.timeout.connect(self.auto_refresh)
        self.t_refresh.start(4000)
        self.t_fetch = QTimer(self)
        self.t_fetch.timeout.connect(self.auto_fetch)
        self.t_fetch.start(5 * 60 * 1000)
        self.load_repos()
        last = cfg("last_repo", "")
        if last and os.path.isdir(last):
            self.open_repo(last)

    # ---------------------------------------------------------------- UI
    def _build_ui(self):
        # dock repository
        dock = QDockWidget(tr("Repository"), self)
        dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable)
        dw = QWidget()
        dl = QVBoxLayout(dw)
        dl.setContentsMargins(4, 4, 4, 4)
        self.repo_filter = QLineEdit(placeholderText=tr("Filtra repository…"))
        self.repo_filter.textChanged.connect(self.load_repos)
        self.repo_list = QListWidget()
        self.repo_list.currentItemChanged.connect(self.on_repo_selected)
        self.repo_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.repo_list.customContextMenuRequested.connect(self.repo_menu)
        add = QToolButton()
        add.setText(tr("＋ Aggiungi"))
        add.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        m = QMenu(add)
        m.addAction(tr("Clona repository…"), self.clone_repo)
        m.addAction(tr("Aggiungi repository locale…"), self.add_local)
        m.addAction(tr("Crea nuovo repository…"), self.create_repo)
        add.setMenu(m)
        dl.addWidget(self.repo_filter)
        dl.addWidget(self.repo_list)
        dl.addWidget(add)
        dock.setWidget(dw)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)

        # toolbar
        tb = QToolBar(tr("Principale"))
        tb.setMovable(False)
        self.addToolBar(tb)
        self.repo_label = QLabel(tr("  Nessun repository  "))
        f = self.repo_label.font()
        f.setBold(True)
        f.setPointSize(f.pointSize() + 1)
        self.repo_label.setFont(f)
        tb.addWidget(self.repo_label)
        tb.addSeparator()
        self.branch_btn = QToolButton()
        self.branch_btn.setText("⎇  —")
        self.branch_btn.clicked.connect(self.open_branches)
        tb.addWidget(self.branch_btn)
        sp = QWidget()
        sp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        tb.addWidget(sp)
        self.web_btn = QToolButton()
        self.web_btn.setText(tr("Apri su Gitea"))
        self.web_btn.clicked.connect(self.open_web)
        tb.addWidget(self.web_btn)
        self.sync_btn = QToolButton()
        self.sync_btn.setText(tr("Fetch"))
        self.sync_btn.clicked.connect(self.do_sync)
        tb.addWidget(self.sync_btn)

        # centrale
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.stack.addWidget(self._welcome_page())
        self.tabs = QTabWidget()
        self.tabs.addTab(self._changes_page(), tr("Modifiche"))
        self.tabs.addTab(self._history_page(), tr("Cronologia"))
        self.tabs.addTab(self._pr_page(), tr("Pull request"))
        self.tabs.addTab(self._issues_page(), tr("Issue"))
        self.tabs.addTab(self._actions_page(), "Actions")
        self.tabs.currentChanged.connect(self.on_tab)
        self.stack.addWidget(self.tabs)

        # status bar (una sola volta: il widget sopravvive al retranslate)
        if getattr(self, "progress", None) is None:
            self.progress = QProgressBar()
            self.progress.setRange(0, 0)
            self.progress.setMaximumWidth(160)
            self.progress.hide()
            self.statusBar().addPermanentWidget(self.progress)

    def _welcome_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        l.addStretch()
        t = QLabel("<h1>Gitea Desktop</h1><p>" + tr(
            "Clona un repository dal tuo server Gitea, "
            "aggiungine uno locale o creane uno nuovo.") + "</p>")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(t)
        for text, fn in ((tr("Clona un repository da Gitea…"), self.clone_repo),
                         (tr("Aggiungi un repository locale…"), self.add_local),
                         (tr("Crea un nuovo repository…"), self.create_repo),
                         (tr("Configura server Gitea…"), self.open_settings)):
            b = QPushButton(text)
            b.setMaximumWidth(320)
            b.clicked.connect(fn)
            l.addWidget(b, alignment=Qt.AlignmentFlag.AlignCenter)
        l.addStretch()
        return w

    def _changes_page(self):
        w = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(4, 4, 4, 4)
        self.state_bar = QFrame()
        self.state_bar.setFrameShape(QFrame.Shape.StyledPanel)
        sb = QHBoxLayout(self.state_bar)
        self.state_lbl = QLabel()
        self.state_lbl.setWordWrap(True)
        b_cont = QPushButton(tr("Continua"))
        b_cont.clicked.connect(self.state_continue)
        b_abort = QPushButton(tr("Interrompi"))
        b_abort.clicked.connect(self.state_abort)
        sb.addWidget(self.state_lbl, 1)
        sb.addWidget(b_cont)
        sb.addWidget(b_abort)
        self.state_bar.hide()
        ll.addWidget(self.state_bar)
        self.all_chk = QCheckBox(tr("0 file modificati"))
        self.all_chk.setTristate(False)
        self.all_chk.clicked.connect(self.toggle_all)
        ll.addWidget(self.all_chk)
        self.files = QListWidget()
        self.files.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.files.currentItemChanged.connect(self.show_file_diff)
        self.files.itemChanged.connect(self.on_item_changed)
        self.files.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.files.customContextMenuRequested.connect(self.file_menu)
        ll.addWidget(self.files, 1)
        self.summary = QLineEdit(placeholderText=tr("Riepilogo (obbligatorio)"))
        self.summary.textChanged.connect(self.update_commit_btn)
        self.desc = QPlainTextEdit()
        self.desc.setPlaceholderText(tr("Descrizione"))
        self.desc.setMaximumHeight(90)
        self.coauth = QLineEdit(
            placeholderText=tr("Co-autori: Nome <email>, separati da virgola"))
        self.amend = QCheckBox(tr("Modifica l'ultimo commit (amend)"))
        self.amend.toggled.connect(self.on_amend)
        self.commit_btn = QPushButton(tr("Commit"))
        self.commit_btn.clicked.connect(self.do_commit)
        self.last_lbl = QLabel()
        self.last_lbl.setWordWrap(True)
        self.undo_btn = QPushButton(tr("Annulla commit"))
        self.undo_btn.setToolTip(tr("Annulla l'ultimo commit (reset --soft)"))
        self.undo_btn.clicked.connect(self.undo_commit)
        lrow = QHBoxLayout()
        lrow.addWidget(self.last_lbl, 1)
        lrow.addWidget(self.undo_btn)
        ll.addWidget(self.summary)
        ll.addWidget(self.desc)
        ll.addWidget(self.coauth)
        ll.addWidget(self.amend)
        ll.addWidget(self.commit_btn)
        ll.addLayout(lrow)
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(4, 4, 4, 4)
        self.ws_chk = QCheckBox(tr("Ignora differenze di spazi"))
        self.ws_chk.toggled.connect(lambda *_: self.show_file_diff(self.files.currentItem(), None))
        self.diff = DiffPane()
        self.img_diff = ImageDiff()
        self.diff_stack = QStackedWidget()
        self.diff_stack.addWidget(self.diff)
        self.diff_stack.addWidget(self.img_diff)
        rl.addWidget(self.ws_chk)
        rl.addWidget(self.diff_stack, 1)
        w.addWidget(left)
        w.addWidget(right)
        w.setSizes([420, 900])
        return w

    def _history_page(self):
        self.history_page = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(4, 4, 4, 4)
        row = QHBoxLayout()
        self.hist_filter = QLineEdit(placeholderText=tr("Cerca nei commit…"))
        self.hist_filter.textChanged.connect(self.filter_history)
        self.hist_all = QCheckBox(tr("Tutti i branch"))
        self.hist_all.toggled.connect(lambda *_: self.load_history())
        row.addWidget(self.hist_filter, 1)
        row.addWidget(self.hist_all)
        ll.addLayout(row)
        self.hist = QTreeWidget()
        self.hist.setHeaderLabels([tr("Grafo"), tr("Messaggio"), tr("Autore"),
                                   tr("Data"), "SHA", tr("Riferimenti")])
        self.hist.setRootIsDecorated(False)
        self.hist.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)
        self.hist.setItemDelegateForColumn(0, GraphDelegate(self.hist))
        self.hist.setColumnWidth(0, 60)
        self.hist.setColumnWidth(1, 340)
        self.hist.currentItemChanged.connect(self.on_commit_sel)
        self.hist.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.hist.customContextMenuRequested.connect(self.commit_menu)
        ll.addWidget(self.hist, 1)
        right = QSplitter(Qt.Orientation.Vertical)
        self.commit_info = QPlainTextEdit()
        self.commit_info.setReadOnly(True)
        self.commit_info.setMaximumHeight(130)
        self.commit_files = QListWidget()
        self.commit_files.currentItemChanged.connect(self.on_commit_file)
        self.hdiff = DiffPane()
        self.himg = ImageDiff()
        self.hstack = QStackedWidget()
        self.hstack.addWidget(self.hdiff)
        self.hstack.addWidget(self.himg)
        top = QWidget()
        tl = QVBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.addWidget(self.commit_info)
        tl.addWidget(self.commit_files, 1)
        right.addWidget(top)
        right.addWidget(self.hstack)
        right.setSizes([220, 500])
        self.history_page.addWidget(left)
        self.history_page.addWidget(right)
        self.history_page.setSizes([620, 700])
        return self.history_page

    def _pr_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        row = QHBoxLayout()
        self.pr_state = QComboBox()
        for t, v in ((tr("Aperte"), "open"), (tr("Chiuse"), "closed"), (tr("Tutte"), "all")):
            self.pr_state.addItem(t, v)
        self.pr_state.currentIndexChanged.connect(lambda *_: self.load_prs())
        row.addWidget(QLabel(tr("Stato:")))
        row.addWidget(self.pr_state)
        row.addStretch()
        for text, fn in ((tr("Aggiorna"), self.load_prs), (tr("Nuova pull request…"), self.new_pr),
                         (tr("Apri nel browser"), self.pr_open), (tr("Checkout locale"), self.pr_checkout),
                         (tr("Unisci (merge)"), self.pr_merge), (tr("Chiudi PR"), self.pr_close)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        l.addLayout(row)
        sp = QSplitter(Qt.Orientation.Vertical)
        self.pr_tree = QTreeWidget()
        self.pr_tree.setHeaderLabels(["#", tr("Titolo"), tr("Autore"), tr("Branch"), tr("Stato"), tr("Creata")])
        self.pr_tree.setRootIsDecorated(False)
        self.pr_tree.setColumnWidth(1, 380)
        self.pr_tree.currentItemChanged.connect(self.pr_selected)
        self.pr_tree.itemDoubleClicked.connect(lambda *_: self.pr_open())
        self.pr_body = QPlainTextEdit()
        self.pr_body.setReadOnly(True)
        sp.addWidget(self.pr_tree)
        sp.addWidget(self.pr_body)
        sp.setSizes([420, 200])
        l.addWidget(sp, 1)
        self.pr_info = QLabel("")
        l.addWidget(self.pr_info)
        return w

    def _issues_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        row = QHBoxLayout()
        self.issue_state = QComboBox()
        for t, v in ((tr("Aperte"), "open"), (tr("Chiuse"), "closed"), (tr("Tutte"), "all")):
            self.issue_state.addItem(t, v)
        self.issue_state.currentIndexChanged.connect(lambda *_: self.load_issues())
        row.addWidget(QLabel(tr("Stato:")))
        row.addWidget(self.issue_state)
        row.addStretch()
        for text, fn in ((tr("Aggiorna"), self.load_issues),
                         (tr("Nuova issue…"), self.new_issue),
                         (tr("Apri nel browser"), self.issue_open),
                         (tr("Commenta…"), self.issue_comment),
                         (tr("Reazione…"), self.issue_react),
                         (tr("Assegna…"), self.issue_assign),
                         (tr("Chiudi/Riapri"), self.issue_toggle)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        l.addLayout(row)
        sp = QSplitter(Qt.Orientation.Vertical)
        self.issue_tree = QTreeWidget()
        self.issue_tree.setHeaderLabels(
            ["#", tr("Titolo"), tr("Autore"), tr("Stato"), tr("Etichette"),
             tr("Assegnati"), tr("Creata")])
        self.issue_tree.setRootIsDecorated(False)
        self.issue_tree.setColumnWidth(1, 380)
        self.issue_tree.currentItemChanged.connect(self.issue_selected)
        self.issue_tree.itemDoubleClicked.connect(lambda *_: self.issue_open())
        self.issue_body = QPlainTextEdit()
        self.issue_body.setReadOnly(True)
        self.issue_comments = []
        sp.addWidget(self.issue_tree)
        sp.addWidget(self.issue_body)
        sp.setSizes([420, 200])
        l.addWidget(sp, 1)
        self.issue_info = QLabel("")
        l.addWidget(self.issue_info)
        return w

    def _actions_page(self):
        w = QWidget()
        l = QVBoxLayout(w)
        row = QHBoxLayout()
        row.addStretch()
        for text, fn in ((tr("Aggiorna"), self.load_actions),
                         (tr("Esegui workflow…"), self.run_workflow),
                         (tr("Apri nel browser"), self.action_open)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        l.addLayout(row)
        self.act_tree = QTreeWidget()
        self.act_tree.setHeaderLabels(
            ["#", tr("Titolo"), tr("Workflow"), tr("Branch"), tr("Evento"),
             tr("Stato"), tr("Aggiornato")])
        self.act_tree.setRootIsDecorated(False)
        self.act_tree.setColumnWidth(1, 320)
        self.act_tree.itemDoubleClicked.connect(lambda *_: self.action_open())
        l.addWidget(self.act_tree, 1)
        self.act_info = QLabel("")
        l.addWidget(self.act_info)
        return w

    def _build_menu(self):
        mb = self.menuBar()

        def act(menu, text, fn, sc=None):
            a = QAction(text, self)
            a.triggered.connect(lambda checked=False: fn())
            if sc:
                a.setShortcut(QKeySequence(sc))
            menu.addAction(a)
            return a
        m = mb.addMenu(tr("&File"))
        act(m, tr("Nuovo repository…"), self.create_repo, "Ctrl+N")
        act(m, tr("Aggiungi repository locale…"), self.add_local, "Ctrl+O")
        act(m, tr("Clona repository…"), self.clone_repo, "Ctrl+Shift+O")
        m.addSeparator()
        act(m, tr("Opzioni…"), self.open_settings, "Ctrl+,")
        m.addSeparator()
        act(m, tr("Esci"), self.close, "Ctrl+Q")
        m = mb.addMenu(tr("&Visualizza"))
        act(m, tr("Modifiche"), lambda: self.tabs.setCurrentIndex(0), "Ctrl+1")
        act(m, tr("Cronologia"), lambda: self.tabs.setCurrentIndex(1), "Ctrl+2")
        act(m, tr("Pull request"), lambda: self.tabs.setCurrentIndex(2), "Ctrl+3")
        act(m, tr("Issue"), lambda: self.tabs.setCurrentIndex(3), "Ctrl+4")
        act(m, "Actions", lambda: self.tabs.setCurrentIndex(4), "Ctrl+5")
        act(m, tr("Aggiorna"), lambda: self.refresh(True), "F5")
        m = mb.addMenu(tr("&Repository"))
        act(m, tr("Fetch"), lambda: self.net_op("fetch"), "Ctrl+Shift+T")
        act(m, tr("Pull"), lambda: self.net_op("pull"), "Ctrl+Shift+P")
        act(m, tr("Push"), lambda: self.net_op("push"), "Ctrl+P")
        act(m, tr("Push dei tag"), lambda: self.net_op("tags"))
        m.addSeparator()
        act(m, tr("Stash…"), self.open_stash)
        act(m, tr("Submodule…"), self.open_submodules)
        act(m, "Git LFS…", self.open_lfs)
        act(m, tr("Tag…"), self.open_tags)
        act(m, tr("Notifiche…"), self.open_notifications)
        act(m, tr("Webhook…"), self.open_webhook)
        act(m, tr("Contributori…"), self.open_contrib)
        act(m, tr("Scarta tutte le modifiche…"), self.discard_all)
        m.addSeparator()
        act(m, tr("Mostra in Esplora risorse"), self.open_explorer, "Ctrl+Shift+F")
        act(m, tr("Apri nel terminale"), self.open_term, "Ctrl+`")
        act(m, tr("Apri nell'editor esterno"), self.open_editor, "Ctrl+Shift+A")
        act(m, tr("Apri su Gitea"), self.open_web)
        m.addSeparator()
        act(m, tr("Impostazioni repository…"), self.repo_settings)
        act(m, tr("Rimuovi dalla lista"), self.remove_current)
        m = mb.addMenu(tr("&Branch"))
        act(m, tr("Elenco branch…"), self.open_branches, "Ctrl+B")
        act(m, tr("Nuovo branch…"), self.new_branch, "Ctrl+Shift+N")
        act(m, tr("Unisci in questo branch…"), self.merge_dialog, "Ctrl+Shift+M")
        act(m, tr("Crea pull request…"), self.new_pr, "Ctrl+R")
        m = mb.addMenu("&Info")
        act(m, tr("Guida"), self.open_help, "F1")
        act(m, tr("Visualizza log"), self.open_log)
        act(m, tr("Controlla aggiornamenti"), self.check_updates)
        m.addSeparator()
        act(m, tr("Informazioni"), self.open_about)
        act(m, "Sponsor", self.open_sponsor)

    # ------------------------------------------------------------ infrastruttura
    def run_async(self, fn, ok=None, err=None, msg=tr("Operazione in corso…"), block=True):
        if block:
            self.busy = True
            self.progress.show()
            self.statusBar().showMessage(msg)
            self.sync_btn.setEnabled(False)

        def done(res):
            if block:
                self._unbusy()
            if ok:
                ok(res)

        def fail(e):
            if block:
                self._unbusy()
            if err:
                err(e)
            else:
                self.error(e)
        self.pool.start(Worker(fn, done, fail))

    def _unbusy(self):
        self.busy = False
        self.progress.hide()
        self.statusBar().clearMessage()
        self.sync_btn.setEnabled(True)

    def error(self, text, title=tr("Errore")):
        log.error("%s", text)
        QMessageBox.critical(self, title, text)

    def need_server(self, silent=False):
        if cfg("server", "") and get_token():
            return True
        if not silent and ask(self, tr("Server Gitea o token non configurati. Aprire le opzioni?")):
            self.open_settings()
        return False

    def changeEvent(self, ev):
        if ev.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            QTimer.singleShot(0, self.refresh)
        super().changeEvent(ev)

    def auto_refresh(self):
        if self.isActiveWindow() and not self.busy:
            self.refresh()

    def auto_fetch(self):
        r = self.repo
        if r and not self.busy and r.remote_name():
            self.run_async(lambda: r.g("fetch", "--all", "--prune", network=True),
                           lambda _: self.update_header(), lambda _: None, block=False)

    # ------------------------------------------------------------ repository
    def load_repos(self):
        flt = self.repo_filter.text().lower() if hasattr(self, "repo_filter") else ""
        self.repo_list.blockSignals(True)
        self.repo_list.clear()
        for p in sorted(cfg("repos", []), key=lambda x: os.path.basename(x).lower()):
            n = os.path.basename(p)
            if flt in n.lower():
                it = QListWidgetItem(n)
                it.setToolTip(p)
                it.setData(UR, p)
                self.repo_list.addItem(it)
                if self.repo and os.path.normpath(self.repo.path) == os.path.normpath(p):
                    self.repo_list.setCurrentItem(it)
        self.repo_list.blockSignals(False)

    def on_repo_selected(self, cur, _):
        if cur:
            self.open_repo(cur.data(UR))

    def repo_menu(self, pos):
        it = self.repo_list.itemAt(pos)
        if not it:
            return
        p = it.data(UR)
        m = QMenu(self)
        m.addAction(tr("Mostra in Esplora risorse"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(p)))
        m.addAction(tr("Copia percorso"), lambda: QApplication.clipboard().setText(p))
        m.addAction(tr("Rimuovi dalla lista"), lambda: self.remove_repo(p))
        m.exec(self.repo_list.mapToGlobal(pos))

    def remove_repo(self, p):
        set_cfg("repos", [x for x in cfg("repos", []) if x != p])
        if self.repo and os.path.normpath(self.repo.path) == os.path.normpath(p):
            self.repo = None
            self.stack.setCurrentIndex(0)
            self.repo_label.setText(tr("  Nessun repository  "))
        self.load_repos()

    def remove_current(self):
        if self.repo:
            self.remove_repo(self.repo.path)

    def add_repo_path(self, path):
        path = os.path.normpath(path)
        lst = cfg("repos", [])
        if path not in lst:
            lst.append(path)
            set_cfg("repos", lst)

    def add_local(self):
        d = QFileDialog.getExistingDirectory(self, tr("Seleziona la cartella del repository"))
        if not d:
            return
        rc, top, err = run_git(["rev-parse", "--show-toplevel"], d, check=False)
        if rc != 0:
            if ask(self, tr("La cartella non è un repository Git. Inizializzarlo?")):
                try:
                    run_git(["init", "-b", cfg("default_branch", "main")], d)
                    top = d
                except GitError as e:
                    self.error(str(e))
                    return
            else:
                return
        self.add_repo_path(top.strip())
        self.open_repo(top.strip())

    def create_repo(self):
        d = NewRepoDialog(self)
        if not d.exec():
            return
        base, name = d.path.text().strip(), d.name.text().strip()
        path = os.path.join(base, name)
        try:
            os.makedirs(path, exist_ok=True)
            run_git(["init", "-b", d.branch.text().strip() or "main"], path)
            made = False
            if d.readme.isChecked():
                with open(os.path.join(path, "README.md"), "w", encoding="utf-8") as f:
                    f.write(f"# {name}\n\n{d.desc.text().strip()}\n")
                made = True
            tpl = GITIGNORES.get(d.ign.currentText(), "")
            if tpl:
                with open(os.path.join(path, ".gitignore"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(tpl)
                made = True
            if made:
                run_git(["add", "-A"], path)
                rc, _, err = run_git(["commit", "-m", "Initial commit"], path, check=False)
                if rc != 0:
                    QMessageBox.warning(self, APP, tr("Repository creato ma commit iniziale non riuscito:") + "\n" + err +
                                        "\n" + tr("Imposta nome ed email in File > Opzioni."))
        except (OSError, GitError) as e:
            self.error(str(e))
            return
        set_cfg("clone_dir", base)
        self.add_repo_path(path)
        self.open_repo(path)

    def clone_repo(self):
        d = CloneDialog(self)
        if not d.exec():
            return
        url, path = d.values()
        if not url or not path:
            QMessageBox.warning(self, APP, tr("Seleziona un repository o inserisci un URL."))
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        set_cfg("clone_dir", os.path.dirname(path))

        def ok(_):
            self.add_repo_path(path)
            self.open_repo(path)
        self.run_async(lambda: run_git(["clone", "--progress", url, path], network=True), ok,
                       msg=tr("Clonazione di {url}…").format(url=url))

    def open_repo(self, path):
        if not os.path.isdir(path):
            if ask(self, tr("Il percorso non esiste più:\n{path}\nRimuoverlo dalla lista?").format(path=path)):
                self.remove_repo(path)
            return
        self.repo = Repo(path)
        log.info("Repository aperto: %s", path)
        set_cfg("last_repo", path)
        self._sig = None
        self.unchecked.clear()
        self.summary.clear()
        self.desc.clear()
        self.coauth.clear()
        self.amend.setChecked(False)
        self.stack.setCurrentIndex(1)
        self.setWindowTitle(f"{self.repo.name} — {APP}")
        self.load_repos()
        self.refresh(True)
        self.on_tab(self.tabs.currentIndex())

    # ------------------------------------------------------------ modifiche
    def refresh(self, force=False):
        r = self.repo
        if not r or (self.busy and not force):
            return
        try:
            entries = r.status()
            st = r.state()
        except GitError as e:
            self.statusBar().showMessage(str(e), 5000)
            return
        sig = (repr(entries), st)
        if not force and sig == self._sig:
            return
        self._sig = sig
        self.entries = entries
        self.fill_changes(st)
        self.update_header()
        if force and self.tabs.currentIndex() == 1:
            self.load_history()

    def fill_changes(self, st):
        prev = self.files.currentItem().data(UR)["path"] if self.files.currentItem() else None
        self.files.blockSignals(True)
        self.files.clear()
        sel = None
        for e in self.entries:
            letter, color, label = status_info(e)
            txt = e["path"] + (f"   ← {e['orig']}" if e.get("orig") else "")
            it = QListWidgetItem(badge(letter, color), txt)
            it.setToolTip(label)
            it.setData(UR, e)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked if e["path"] in self.unchecked else Qt.CheckState.Checked)
            self.files.addItem(it)
            if e["path"] == prev:
                sel = it
        self.files.blockSignals(False)
        if sel:
            self.files.setCurrentItem(sel)
        elif self.files.count():
            self.files.setCurrentRow(0)
        else:
            self.diff_stack.setCurrentWidget(self.diff)
            self.diff.show_diff("")
        # banner stato
        texts = {"merge": tr("Merge in corso. Risolvi i conflitti, poi premi Continua."),
                 "rebase": tr("Rebase in corso. Risolvi i conflitti, poi premi Continua."),
                 "cherry-pick": tr("Cherry-pick in corso. Risolvi i conflitti, poi premi Continua."),
                 "revert": tr("Revert in corso. Risolvi i conflitti, poi premi Continua.")}
        if st:
            self.state_lbl.setText(texts[st])
            self.state_bar.show()
            if st == "merge" and not self.summary.text():
                mm = os.path.join(self.repo.gitdir(), "MERGE_MSG")
                if os.path.exists(mm):
                    with open(mm, encoding="utf-8", errors="replace") as f:
                        self.summary.setText(f.readline().strip())
        else:
            self.state_bar.hide()
        self.update_all_chk()
        self.update_commit_btn()

    def checked_entries(self):
        res = []
        for i in range(self.files.count()):
            it = self.files.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                res.append(it.data(UR))
        return res

    def update_all_chk(self):
        n, c = self.files.count(), len(self.checked_entries())
        self.all_chk.blockSignals(True)
        self.all_chk.setText(tr("{n} file modificati").format(n=n) if n != 1 else "1 file modificato")
        self.all_chk.setChecked(n > 0 and c == n)
        self.all_chk.blockSignals(False)

    def toggle_all(self, checked):
        self.files.blockSignals(True)
        for i in range(self.files.count()):
            it = self.files.item(i)
            it.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            p = it.data(UR)["path"]
            if checked:
                self.unchecked.discard(p)
            else:
                self.unchecked.add(p)
        self.files.blockSignals(False)
        self.update_commit_btn()

    def on_item_changed(self, it):
        p = it.data(UR)["path"]
        if it.checkState() == Qt.CheckState.Unchecked:
            self.unchecked.add(p)
        else:
            self.unchecked.discard(p)
        self.update_all_chk()
        self.update_commit_btn()

    def update_commit_btn(self):
        if not self.repo:
            return
        st = self.repo.state() if self._sig else None
        has = bool(self.checked_entries()) or self.amend.isChecked() or st == "merge"
        block = st in ("rebase", "cherry-pick", "revert")
        self.commit_btn.setEnabled(has and bool(self.summary.text().strip()) and not block)
        br = self.repo.branch()
        self.commit_btn.setText(tr("Modifica ultimo commit su {br}").format(br=br) if self.amend.isChecked() else tr("Commit su {br}").format(br=br))

    def show_file_diff(self, cur, _):
        if not cur or not self.repo:
            return
        e = cur.data(UR)
        r = self.repo
        p = e["path"]
        if is_image(p):
            old = b""
            if r.has_head() and e["x"] + e["y"] != "??":
                rc, old = r.g_raw("show", f"HEAD:{p}")
                if rc != 0:
                    old = b""
            try:
                full = os.path.join(r.path, p)
                new = open(full, "rb").read() if os.path.exists(full) else b""
            except OSError:
                new = b""
            self.img_diff.show_images(old, new)
            self.diff_stack.setCurrentWidget(self.img_diff)
            return
        self.diff_stack.setCurrentWidget(self.diff)
        ws = self.ws_chk.isChecked()
        try:
            self.diff.show_diff(self.entry_diff(r, e, ws))
        except GitError as ex:
            self.diff.show_diff(str(ex))

    @staticmethod
    def entry_diff(r, e, ws):
        p, code = e["path"], e["x"] + e["y"]
        if code == "??":
            try:
                with open(os.path.join(r.path, p), "rb") as f:
                    data = f.read(2_000_000)
            except OSError as ex:
                return tr("Impossibile leggere il file: {ex}").format(ex=ex)
            if b"\0" in data[:8000]:
                return tr("(file binario)")
            lines = data.decode("utf-8", "replace").splitlines()
            return tr("@@ nuovo file: {p} (+{n}) @@\n").format(p=p, n=len(lines)) + "\n".join("+" + l for l in lines)
        base = ["diff", "--no-color", "--no-ext-diff"] + (["-w"] if ws else [])
        paths = [x for x in (e.get("orig"), p) if x]
        if code in CONFLICT_CODES:
            out = r.o(*base, "--", p, check=False)
        elif r.has_head():
            out = r.o(*base, "-M", "HEAD", "--", *paths, check=False)
        else:
            out = r.o(*base, "--cached", "--", *paths, check=False)
        return out or tr("(nessuna differenza testuale)")

    def file_menu(self, pos):
        items = self.files.selectedItems()
        if not items:
            return
        es = [i.data(UR) for i in items]
        m = QMenu(self)
        m.addAction(tr("Scarta modifiche ({n})…").format(n=len(es)), lambda: self.discard(es))
        m.addSeparator()
        if len(es) == 1:
            e = es[0]
            code = e["x"] + e["y"]
            if code != "??" and code not in CONFLICT_CODES and not is_image(e["path"]):
                m.addAction(tr("Stage hunk…"), lambda: self.stage_hunks(e))
                m.addSeparator()
            m.addAction(tr("Ignora file (.gitignore)"), lambda: self.ignore(e["path"]))
            ext = os.path.splitext(e["path"])[1]
            if ext:
                m.addAction(tr("Ignora tutti i file *{ext}").format(ext=ext), lambda: self.ignore("*" + ext))
            if e["x"] + e["y"] in CONFLICT_CODES:
                m.addSeparator()
                m.addAction(tr("Risolvi: usa la nostra versione"), lambda: self.resolve(e, "--ours"))
                m.addAction(tr("Risolvi: usa la loro versione"), lambda: self.resolve(e, "--theirs"))
                m.addAction(tr("Segna come risolto"), lambda: self.resolve(e, None))
            m.addSeparator()
            full = os.path.join(self.repo.path, e["path"])
            m.addAction(tr("Mostra in Esplora risorse"), lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(os.path.dirname(full))))
            m.addAction(tr("Apri con l'applicazione predefinita"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(full)))
            m.addAction(tr("Apri nell'editor esterno"), lambda: self.open_editor(full))
            m.addAction(tr("Copia percorso"), lambda: QApplication.clipboard().setText(full))
        m.exec(self.files.mapToGlobal(pos))

    def stage_hunks(self, e):
        """Apre il dialog di staging per hunk sul file ``e``."""
        if HunkStageDialog(self, self.repo, e["path"]).exec():
            self.refresh(True)

    def resolve(self, e, side):
        try:
            if side:
                self.repo.g("checkout", side, "--", e["path"])
            self.repo.g("add", "--", e["path"])
        except GitError as ex:
            self.error(str(ex))
        self.refresh(True)

    def ignore(self, pattern):
        p = os.path.join(self.repo.path, ".gitignore")
        try:
            txt = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
            with open(p, "a", encoding="utf-8", newline="\n") as f:
                f.write(("" if txt.endswith("\n") or not txt else "\n") + pattern + "\n")
        except OSError as ex:
            self.error(str(ex))
        self.refresh(True)

    def discard(self, es):
        names = "\n".join(e["path"] for e in es[:10]) + ("\n…" if len(es) > 10 else "")
        if not ask(self, tr("Scartare definitivamente le modifiche a questi file?\n\n{names}").format(names=names)):
            return
        r = self.repo
        try:
            for e in es:
                code = e["x"] + e["y"]
                if code == "??":
                    r.g("clean", "-f", "-q", "--", e["path"])
                elif e["x"] in "AC" or e["x"] == "R":
                    r.g("rm", "-f", "-q", "--", e["path"])
                    if e.get("orig"):
                        r.g("restore", "--source=HEAD", "--staged", "--worktree", "--", e["orig"])
                else:
                    r.g("restore", "--source=HEAD", "--staged", "--worktree", "--", e["path"])
        except GitError as ex:
            self.error(str(ex))
        self.refresh(True)

    def discard_all(self):
        if self.repo and self.entries:
            self.discard(self.entries)

    def on_amend(self, on):
        if on and self.repo and self.repo.has_head() and not self.summary.text():
            self.summary.setText(self.repo.o("log", "-1", "--format=%s").strip())
            body = self.repo.o("log", "-1", "--format=%b").strip()
            co = re.findall(r"^Co-authored-by:\s*(.+)$", body, re.M)
            self.coauth.setText(", ".join(co))
            body = re.sub(r"\n*Co-authored-by:[^\n]*", "", body).strip()
            self.desc.setPlainText(body)
        self.update_commit_btn()

    def do_commit(self):
        r = self.repo
        summ, desc = self.summary.text().strip(), self.desc.toPlainText().strip()
        msg = summ + ("\n\n" + desc if desc else "")
        co = [x.strip() for x in self.coauth.text().split(",") if x.strip()]
        if co:
            msg += "\n\n" + "\n".join(f"Co-authored-by: {c}" for c in co)
        paths = []
        for e in self.checked_entries():
            paths.append(e["path"])
            if e.get("orig"):
                paths.append(e["orig"])
        try:
            if r.state() == "merge":
                r.g("add", "-A")
            else:
                r.g("reset", "-q", check=False)
                if paths:
                    r.g("add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul", input="\0".join(paths))
            args = ["commit", "-m", msg] + (["--amend"] if self.amend.isChecked() else [])
            if cfg("sign_commits", False):
                args = ["-c", "commit.gpgsign=true"] + (
                    ["-c", f"user.signingkey={cfg('signing_key')}"]
                    if cfg("signing_key", "") else []) + args
            r.g(*args)
        except GitError as e:
            self.error(str(e) + tr("\n\nSe l'errore riguarda l'identità, imposta nome ed email in File > Opzioni."))
            self.refresh(True)
            return
        self.summary.clear()
        self.desc.clear()
        self.coauth.clear()
        self.amend.setChecked(False)
        self.unchecked.clear()
        self.refresh(True)

    def undo_commit(self):
        r = self.repo
        if not r or not r.has_head():
            return
        msg_s = r.o("log", "-1", "--format=%s").strip()
        msg_b = r.o("log", "-1", "--format=%b").strip()
        try:
            if r.ok("rev-parse", "-q", "--verify", "HEAD~1"):
                r.g("reset", "--soft", "HEAD~1")
            else:
                r.g("update-ref", "-d", "HEAD")
        except GitError as e:
            self.error(str(e))
            return
        self.summary.setText(msg_s)
        co = re.findall(r"^Co-authored-by:\s*(.+)$", msg_b, re.M)
        self.coauth.setText(", ".join(co))
        self.desc.setPlainText(re.sub(r"\n*Co-authored-by:[^\n]*", "", msg_b).strip())
        self.refresh(True)

    def state_continue(self):
        r = self.repo
        st = r.state()
        try:
            r.g("add", "-A")
            if st == "merge":
                r.g("commit", "--no-edit")
            elif st:
                r.g("-c", "core.editor=true", st, "--continue")
        except GitError as e:
            self.error(str(e))
        self.refresh(True)

    def state_abort(self):
        r = self.repo
        st = r.state()
        if st and ask(self, tr("Interrompere l'operazione di {st} in corso?").format(st=st)):
            try:
                r.g(st, "--abort")
            except GitError as e:
                self.error(str(e))
            self.refresh(True)

    # ------------------------------------------------------------ header / sync
    def update_header(self):
        r = self.repo
        if not r:
            return
        br = r.branch()
        self.repo_label.setText(f"  {r.name}  ")
        self.branch_btn.setText(f"⎇  {br}")
        self.update_commit_btn()
        remote = r.remote_name()
        head = r.has_head()
        ab = r.ahead_behind()
        self.sync_btn.setEnabled(not self.busy)
        if not head:
            mode, text = "none", tr("Nessun commit")
            self.sync_btn.setEnabled(False)
        elif not remote:
            mode, text = "publish_repo", tr("Pubblica repository")
        elif ab is None:
            mode, text = "publish_branch", tr("Pubblica branch")
        elif ab[1] > 0:
            mode, text = "pull", tr("Pull {remote}  ↓{n}").format(remote=remote, n=ab[1]) + (f" ↑{ab[0]}" if ab[0] else "")
        elif ab[0] > 0:
            mode, text = "push", tr("Push {remote}  ↑{n}").format(remote=remote, n=ab[0])
        else:
            mode, text = "fetch", tr("Fetch {remote}").format(remote=remote)
        self.sync_mode = mode
        self.sync_btn.setText(text)
        self.web_btn.setEnabled(bool(self.repo_web_url()))
        if head:
            last = r.o("log", "-1", "--format=%s").strip()
            can_undo = ab is None or ab[0] > 0
            self.last_lbl.setText(tr("Ultimo commit: {last}").format(last=last))
            self.undo_btn.setEnabled(can_undo)
        else:
            self.last_lbl.setText("")
            self.undo_btn.setEnabled(False)

    def do_sync(self):
        m = self.sync_mode
        if m == "publish_repo":
            self.publish_repo()
        elif m in ("fetch", "pull", "push", "publish_branch"):
            self.net_op(m)

    def net_op(self, kind):
        r = self.repo
        if not r or self.busy:
            return
        remote = r.remote_name()
        if not remote:
            self.publish_repo()
            return
        br = r.branch()
        strat = cfg("pull", "merge")
        pull_args = {"merge": ["pull", "--no-rebase", "--no-edit"], "rebase": ["pull", "--rebase"],
                     "ff": ["pull", "--ff-only"]}[strat]
        cmds = {
            "fetch": (["fetch", "--all", "--prune"], tr("Fetch…")),
            "pull": (pull_args, tr("Pull…")),
            "push": (["push", "--follow-tags"], tr("Push…")),
            "publish_branch": (["push", "-u", remote, br], tr("Pubblicazione branch…")),
            "tags": (["push", remote, "--tags"], tr("Push dei tag…")),
        }
        args, msg = cmds[kind]

        def fail(e):
            self.refresh(True)
            self.error(e)
        self.run_async(lambda: r.g(*args, network=True), lambda _: self.refresh(True), fail, msg)

    def publish_repo(self):
        r = self.repo
        if not self.need_server():
            return
        try:
            me = api("GET", "/user")["login"]
            orgs = api("GET", "/user/orgs")
        except ApiError as e:
            self.error(str(e))
            return
        d = PublishDialog(self, r.name, me, orgs)
        if not d.exec():
            return
        owner, name = d.owner.currentData(), d.name.text().strip()
        data = {"name": name, "description": d.desc.text().strip(), "private": d.priv.isChecked()}

        def work():
            res = api("POST", "/user/repos" if owner == me else f"/orgs/{owner}/repos", data)
            url = res["clone_url"]
            if r.remote_name():
                r.g("remote", "set-url", r.remote_name(), url)
            else:
                r.g("remote", "add", "origin", url)
            r.g("push", "-u", r.remote_name() or "origin", r.branch(), network=True)
            return res
        self.run_async(work, lambda _: self.refresh(True), msg=tr("Creazione e pubblicazione su Gitea…"))

    # ------------------------------------------------------------ branch
    def open_branches(self):
        if not self.repo:
            return
        d = BranchDialog(self, self.repo)
        if d.exec() and d.result_data:
            self.branch_action(d.result_data)

    def new_branch(self):
        if not self.repo:
            return
        d = NewBranchDialog(self, self.repo)
        if not d.exec():
            return
        name, base, sw = d.values()
        if not name:
            return
        try:
            args = ["checkout", "-b", name] if sw else ["branch", name]
            if base:
                args.append(base)
            self.repo.g(*args)
        except GitError as e:
            self.error(str(e))
        self.refresh(True)

    def branch_action(self, d):
        r = self.repo
        a, name, full, remote = d.get("action"), d.get("name"), d.get("full"), d.get("remote")
        if a == "new":
            return self.new_branch()
        try:
            if a == "checkout":
                self.checkout(name, full, remote)
            elif a == "merge":
                self.do_merge(full)
            elif a == "rebase":
                if ask(self, tr("Fare il rebase di '{cur}' su '{full}'?").format(cur=r.branch(), full=full)):
                    r.g("rebase", full)
            elif a == "rename":
                if remote:
                    QMessageBox.information(self, APP, tr("Non puoi rinominare un branch remoto da qui."))
                    return
                new, ok = QInputDialog.getText(self, tr("Rinomina branch"), tr("Nuovo nome:"), text=name)
                if ok and new.strip():
                    r.g("branch", "-m", name, re.sub(r"\s+", "-", new.strip()))
            elif a == "delete":
                self.delete_branch(name, full, remote)
        except GitError as e:
            self.error(str(e))
        self.refresh(True)

    def checkout(self, name, full, remote):
        r = self.repo
        local, _ = r.branches()
        args = ["checkout", name] if (not remote or name in local) else ["checkout", "-t", full]
        try:
            r.g(*args)
        except GitError as e:
            if "overwritten" in str(e) or "local changes" in str(e).lower():
                if ask(self, tr("Ci sono modifiche locali che impediscono il cambio di branch.\n"
                                "Metterle in stash e continuare?")):
                    r.g("stash", "push", "-u", "-m", tr("Auto-stash prima di passare a {name}").format(name=name))
                    r.g(*args)
                    self.statusBar().showMessage(tr("Modifiche salvate in stash (Repository > Stash)."), 8000)
                return
            raise

    def do_merge(self, full):
        r = self.repo
        try:
            conflicts = r.merge_conflicts(full)
        except GitError:
            conflicts = None
        if conflicts:
            msg = tr("Il merge di '{full}' in '{cur}' produrrà conflitti in "
                     "{n} file:\n\n{files}\n\nContinuare comunque?").format(
                full=full, cur=r.branch(), n=len(conflicts),
                files="\n".join(conflicts[:20]))
            if not ask(self, msg):
                return
        elif not ask(self, tr("Unire '{full}' in '{cur}'?").format(full=full, cur=r.branch())):
            return
        try:
            out = r.o("merge", "--no-edit", full)
            self.statusBar().showMessage(out.strip().splitlines()[-1] if out.strip() else tr("Merge completato"), 8000)
        except GitError as e:
            self.error(tr("Merge non completato (probabili conflitti):\n\n") + str(e))

    def merge_dialog(self):
        if not self.repo:
            return
        local, remote = self.repo.branches()
        cur = self.repo.branch()
        opts = [b for b in local if b != cur] + remote
        b, ok = QInputDialog.getItem(self, tr("Unisci"), tr("Unisci in '{cur}' il branch:").format(cur=cur), opts, 0, False)
        if ok:
            self.do_merge(b)
            self.refresh(True)

    def delete_branch(self, name, full, remote):
        r = self.repo
        if remote:
            rem = full.split("/", 1)[0]
            if ask(self, tr("Eliminare il branch '{name}' dal remoto '{rem}'?").format(name=name, rem=rem)):
                self.run_async(lambda: r.g("push", rem, "--delete", name, network=True),
                               lambda _: self.refresh(True), msg=tr("Eliminazione branch remoto…"))
            return
        if name == r.branch():
            QMessageBox.warning(self, APP, tr("Non puoi eliminare il branch corrente."))
            return
        if not ask(self, tr("Eliminare il branch locale '{name}'?").format(name=name)):
            return
        try:
            r.g("branch", "-d", name)
        except GitError as e:
            if "not fully merged" in str(e) and ask(self, tr("Il branch non è completamente unito. Eliminare comunque?")):
                r.g("branch", "-D", name)
            else:
                raise

    # ------------------------------------------------------------ cronologia
    def on_tab(self, i):
        if not self.repo:
            return
        if i == 1:
            self.load_history()
        elif i == 2:
            self.load_prs()
        elif i == 3:
            self.load_issues()
        elif i == 4:
            self.load_actions()

    @staticmethod
    def _graph_lanes(commits):
        """Assegna a ogni commit una corsia nel grafo dei branch.

        Restituisce il numero massimo di corsie usate e popola
        ``c["graph"]`` con ``(lane, expected, up, down, edges)`` per il
        ``GraphDelegate``.
        """
        lanes = []  # hash che ci si aspetta di trovare per corsia (o None)
        width = 1
        for c in commits:
            h = c["hash"]
            before = list(lanes)
            if h in lanes:
                lane, expected = lanes.index(h), True
            else:
                lane, expected = len(lanes), False
                lanes.append(h)
            edges = []
            for i, p in enumerate(c["parents"]):
                if p in lanes:
                    j = lanes.index(p)
                    if j != lane:
                        edges.append((lane, j))
                    if i == 0:
                        lanes[lane] = p if j == lane else None
                elif i == 0:
                    lanes[lane] = p
                else:
                    lanes.append(p)
                    edges.append((lane, len(lanes) - 1))
            if not c["parents"]:
                lanes[lane] = None
            c["graph"] = (lane, expected,
                          {i for i, v in enumerate(before) if v},
                          {i for i, v in enumerate(lanes) if v}, edges)
            width = max(width, len(lanes))
            while lanes and lanes[-1] is None:
                lanes.pop()
        return width

    def load_history(self):
        r = self.repo
        if not r:
            return
        self.hist.clear()
        commits = r.log(self.hist_all.isChecked())
        width = self._graph_lanes(commits)
        for c in commits:
            it = QTreeWidgetItem(["", c["subject"], c["author"], c["date"],
                                  c["hash"][:8], c["refs"]])
            it.setData(0, UR, c)
            it.setData(0, GR, c["graph"])
            self.hist.addTopLevelItem(it)
        self.hist.setColumnWidth(0, width * GraphDelegate.STEP + 16)
        if self.hist.topLevelItemCount():
            self.hist.setCurrentItem(self.hist.topLevelItem(0))
        self.filter_history(self.hist_filter.text())

    def filter_history(self, t):
        t = t.lower()
        for i in range(self.hist.topLevelItemCount()):
            it = self.hist.topLevelItem(i)
            txt = " ".join(it.text(k) for k in range(self.hist.columnCount())).lower()
            it.setHidden(t not in txt)

    def on_commit_sel(self, cur, _):
        sel = self.hist.selectedItems()
        if len(sel) == 2:
            self.diff_commits(sel)
            return
        self.commit_files.clear()
        self.hstack.setCurrentWidget(self.hdiff)
        self.hdiff.show_diff("")
        self.commit_info.clear()
        if not cur or not self.repo:
            return
        c = cur.data(0, UR)
        r = self.repo
        info = (f"commit {c['hash']}\n" +
                r.o("show", "-s", "--date=format:%d/%m/%Y %H:%M",
                    "--format=" + tr("Autore: %an <%ae>%nData:   %ad%n%n%B"),
                    c["hash"], check=False))
        sig = r.o("log", "-1", "--format=%G?%x1f%GS", c["hash"], check=False).strip()
        code, _, signer = sig.partition("\x1f")
        if code and code != "N":
            labels = {"G": tr("valida"), "B": tr("non valida"),
                      "U": tr("valida (validità sconosciuta)"),
                      "X": tr("scaduta"), "Y": tr("chiave scaduta"),
                      "R": tr("chiave revocata"), "E": tr("non verificabile")}
            info += "\n" + tr("Firma: {s}{signer}").format(
                s=labels.get(code, code),
                signer=f" — {signer}" if signer else "")
        self.commit_info.setPlainText(info)
        all_it = QListWidgetItem(tr("(tutti i file)"))
        all_it.setData(UR, None)
        self.commit_files.addItem(all_it)
        out = r.o("show", "--first-parent", "-m", "--format=", "--name-status", "-M", c["hash"], check=False)
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            e = {"x": parts[0][0], "y": " ", "path": parts[-1], "orig": None}
            letter, color, label = status_info(e)
            it = QListWidgetItem(badge(letter, color), parts[-1])
            it.setToolTip(label)
            it.setData(UR, parts[-1])
            self.commit_files.addItem(it)
        self.commit_files.setCurrentRow(0)

    def diff_commits(self, items):
        """Mostra il diff tra due commit selezionati (Ctrl+clic).

        Il diff va dal commit più vecchio al più recente secondo
        l'ordine del log (le righe più in alto sono le più recenti).
        """
        rows = sorted(self.hist.indexOfTopLevelItem(x) for x in items)
        if rows[0] < 0 or rows[1] < 0:
            return
        newer = self.hist.topLevelItem(rows[0]).data(0, UR)
        older = self.hist.topLevelItem(rows[1]).data(0, UR)
        self.commit_files.clear()
        self.hstack.setCurrentWidget(self.hdiff)
        self.commit_info.setPlainText(
            tr("Diff {a}..{b}").format(a=older["hash"][:8], b=newer["hash"][:8]))
        self.hdiff.show_diff(
            self.repo.o("diff", older["hash"], newer["hash"], check=False)
            or tr("(nessuna differenza testuale)"))

    def on_commit_file(self, cur, _):
        c = self.hist.currentItem()
        if not cur or not c:
            return
        h = c.data(0, UR)["hash"]
        path = cur.data(UR)
        if path and is_image(path):
            rc_n, new = self.repo.g_raw("show", f"{h}:{path}")
            rc_o, old = self.repo.g_raw("show", f"{h}~1:{path}")
            self.himg.show_images(old if rc_o == 0 else b"",
                                  new if rc_n == 0 else b"")
            self.hstack.setCurrentWidget(self.himg)
            return
        self.hstack.setCurrentWidget(self.hdiff)
        args = ["show", "--first-parent", "-m", "--format=", "--no-color", h]
        if path:
            args += ["--", path]
        self.hdiff.show_diff(self.repo.o(*args, check=False))

    def commit_menu(self, pos):
        it = self.hist.itemAt(pos)
        if not it:
            return
        sel = self.hist.selectedItems()
        c = it.data(0, UR)
        h = c["hash"]
        m = QMenu(self)
        if len(sel) == 2:
            m.addAction(tr("Diff tra i due commit"), lambda: self.diff_commits(sel))
            m.addSeparator()
        m.addAction(tr("Copia SHA"), lambda: QApplication.clipboard().setText(h))
        m.addAction(tr("Crea branch da qui…"), lambda: self.commit_branch(h))
        m.addAction(tr("Crea tag…"), lambda: self.commit_tag(h))
        m.addAction(tr("Gestisci tag…"), self.open_tags)
        m.addAction(tr("Checkout (detached)"), lambda: self.simple(["checkout", h]))
        m.addSeparator()
        m.addAction(tr("Revert di questo commit"), lambda: self.simple(
            ["revert", "--no-edit"] + (["-m", "1"] if len(c["parents"]) > 1 else []) + [h]))
        m.addAction(tr("Cherry-pick nel branch corrente"), lambda: self.simple(["cherry-pick", h]))
        rm = m.addMenu(tr("Reset del branch corrente qui"))
        for mode, text in (("soft", tr("Soft (mantiene indice e file)")), ("mixed", tr("Mixed (mantiene i file)")),
                           ("hard", tr("Hard (PERDE le modifiche)"))):
            rm.addAction(text, lambda mode=mode: self.do_reset(mode, h))
        base = self.repo_web_url()
        if base:
            m.addSeparator()
            m.addAction(tr("Apri commit su Gitea"), lambda: QDesktopServices.openUrl(QUrl(f"{base}/commit/{h}")))
        m.exec(self.hist.mapToGlobal(pos))

    def simple(self, args):
        try:
            self.repo.g(*args)
        except GitError as e:
            self.error(str(e))
        self.refresh(True)
        if self.tabs.currentIndex() == 1:
            self.load_history()

    def do_reset(self, mode, h):
        if mode == "hard" and not ask(self, tr("Il reset hard elimina le modifiche non committate. Continuare?")):
            return
        self.simple(["reset", f"--{mode}", h])

    def commit_branch(self, h):
        name, ok = QInputDialog.getText(self, tr("Nuovo branch"), tr("Nome del branch:"))
        if ok and name.strip():
            self.simple(["checkout", "-b", re.sub(r"\s+", "-", name.strip()), h])

    def commit_tag(self, h):
        name, ok = QInputDialog.getText(self, tr("Nuovo tag"), tr("Nome del tag:"))
        if ok and name.strip():
            self.simple(["tag", "-a", name.strip(), "-m", name.strip(), h])

    # ------------------------------------------------------------ pull request
    def slug(self):
        return parse_remote(self.repo.remote_url()) if self.repo else None

    def repo_web_url(self):
        s = self.slug()
        srv = cfg("server", "").rstrip("/")
        if s and srv:
            return f"{srv}/{s[0]}/{s[1]}"
        return ""

    def open_web(self):
        u = self.repo_web_url()
        if u:
            QDesktopServices.openUrl(QUrl(u))

    def load_prs(self):
        self.pr_tree.clear()
        self.pr_body.clear()
        s = self.slug()
        if not self.repo or not s:
            self.pr_info.setText(tr("Il repository non ha un remote Gitea."))
            return
        if not self.need_server(silent=True):
            self.pr_info.setText(tr("Configura server e token in File > Opzioni."))
            return
        o, n = s
        state = self.pr_state.currentData()
        self.pr_info.setText(tr("Caricamento…"))
        self.run_async(lambda: api_paged(f"/repos/{o}/{n}/pulls", {"state": state}), self.fill_prs,
                       lambda e: self.pr_info.setText(tr("Errore: {e}").format(e=e)), block=False)

    def fill_prs(self, prs):
        self.pr_tree.clear()
        for p in prs:
            state = tr("unita") if p.get("merged") else p.get("state", "")
            it = QTreeWidgetItem([str(p["number"]), p["title"], p["user"]["login"],
                                  f"{p['head']['ref']} → {p['base']['ref']}", state,
                                  (p.get("created_at") or "")[:10]])
            it.setData(0, UR, p)
            self.pr_tree.addTopLevelItem(it)
        self.pr_info.setText(tr("{n} pull request").format(n=len(prs)))

    def pr_selected(self, cur, _):
        self.pr_body.setPlainText((cur.data(0, UR).get("body") or tr("(nessuna descrizione)")) if cur else "")

    def cur_pr(self):
        it = self.pr_tree.currentItem()
        if not it:
            QMessageBox.information(self, APP, tr("Seleziona una pull request."))
            return None
        return it.data(0, UR)

    def pr_open(self):
        p = self.cur_pr()
        if p:
            QDesktopServices.openUrl(QUrl(p["html_url"]))

    def pr_checkout(self):
        p = self.cur_pr()
        if not p:
            return
        r, n = self.repo, p["number"]
        rem = r.remote_name()

        def work():
            r.g("fetch", rem, f"+pull/{n}/head:pr-{n}", network=True)
            r.g("checkout", f"pr-{n}")
        self.run_async(work, lambda _: self.refresh(True), msg=tr("Checkout PR #{n}…").format(n=n))

    def pr_merge(self):
        p = self.cur_pr()
        s = self.slug()
        if not p or not s:
            return
        styles = ["merge", "rebase", "rebase-merge", "squash"]
        st, ok = QInputDialog.getItem(self, tr("Unisci PR"), tr("Metodo per la PR #{n}:").format(n=p['number']), styles, 0, False)
        if not ok:
            return
        self.run_async(lambda: api("POST", f"/repos/{s[0]}/{s[1]}/pulls/{p['number']}/merge", {"Do": st}),
                       lambda _: (self.load_prs(), self.net_op("fetch")), msg=tr("Merge della PR…"))

    def pr_close(self):
        p = self.cur_pr()
        s = self.slug()
        if p and s and ask(self, tr("Chiudere la PR #{n}?").format(n=p['number'])):
            self.run_async(lambda: api("PATCH", f"/repos/{s[0]}/{s[1]}/pulls/{p['number']}", {"state": "closed"}),
                           lambda _: self.load_prs(), msg=tr("Chiusura PR…"))

    def new_pr(self):
        r = self.repo
        s = self.slug()
        if not r or not s:
            QMessageBox.information(self, APP, tr("Serve un repository con remote Gitea."))
            return
        if not self.need_server():
            return
        head = r.branch()
        if r.ahead_behind() is None:
            QMessageBox.information(self, APP, tr("Pubblica prima il branch corrente (pulsante Pubblica branch)."))
            return
        local, _ = r.branches()
        bases = [b for b in local if b != head] or local
        default = "main" if "main" in bases else ("master" if "master" in bases else (bases[0] if bases else ""))
        d = PRDialog(self, head, bases, default, r.o("log", "-1", "--format=%s", check=False).strip() or head)
        if not d.exec():
            return
        data = {"head": head, "base": d.base.currentText(), "title": d.title.text().strip(),
                "body": d.body.toPlainText()}

        def ok(p):
            self.tabs.setCurrentIndex(2)
            self.load_prs()
            if p and p.get("html_url") and ask(self, tr("PR #{n} creata. Aprirla nel browser?").format(n=p['number'])):
                QDesktopServices.openUrl(QUrl(p["html_url"]))
        self.run_async(lambda: api("POST", f"/repos/{s[0]}/{s[1]}/pulls", data), ok, msg="Creazione pull request…")

    # ------------------------------------------------------------ issue
    def load_issues(self):
        self.issue_tree.clear()
        self.issue_body.clear()
        s = self.slug()
        if not self.repo or not s:
            self.issue_info.setText(tr("Il repository non ha un remote Gitea."))
            return
        if not self.need_server(silent=True):
            self.issue_info.setText(tr("Configura server e token in File > Opzioni."))
            return
        o, n = s
        state = self.issue_state.currentData()
        self.issue_info.setText(tr("Caricamento…"))
        self.run_async(lambda: api_paged(f"/repos/{o}/{n}/issues",
                                         {"state": state, "type": "issues"}),
                       self.fill_issues,
                       lambda e: self.issue_info.setText(tr("Errore: {e}").format(e=e)),
                       block=False)

    def fill_issues(self, issues):
        self.issue_tree.clear()
        for i in issues:
            labels = ", ".join(l["name"] for l in i.get("labels") or [])
            ass = ", ".join(a["login"] for a in i.get("assignees") or [])
            it = QTreeWidgetItem([str(i["number"]), i["title"], i["user"]["login"],
                                  i.get("state", ""), labels, ass,
                                  (i.get("created_at") or "")[:10]])
            it.setData(0, UR, i)
            self.issue_tree.addTopLevelItem(it)
        self.issue_info.setText(tr("{n} issue").format(n=len(issues)))

    @staticmethod
    def _reactions_text(reactions):
        """Riassume le reazioni come ``emoji ×n``."""
        counts = {}
        for r in reactions:
            k = r.get("content", "")
            counts[k] = counts.get(k, 0) + 1
        return "   ".join(f"{REACTIONS.get(k, k)} ×{n}"
                          for k, n in counts.items())

    @staticmethod
    def _fetch_reactions(s, num, comment_id=None):
        """GET reazioni di un'issue o di un suo commento (mai raise)."""
        path = (f"/repos/{s[0]}/{s[1]}/issues/comments/{comment_id}/reactions"
                if comment_id else
                f"/repos/{s[0]}/{s[1]}/issues/{num}/reactions")
        try:
            return api("GET", path) or []
        except ApiError:
            return []

    def issue_selected(self, cur, _):
        if not cur:
            self.issue_body.setPlainText("")
            self.issue_comments = []
            return
        i = cur.data(0, UR)
        s = self.slug()
        self.issue_body.setPlainText(i.get("body") or tr("(nessuna descrizione)"))
        if not s:
            return
        num = i["number"]

        def work():
            """Scarica commenti e relative reazioni (thread worker)."""
            comments = api_paged(
                f"/repos/{s[0]}/{s[1]}/issues/{num}/comments")
            for c in comments:
                c["_reactions"] = self._fetch_reactions(s, num, c["id"])
            return comments, self._fetch_reactions(s, num)

        def merge(res):
            comments, issue_reactions = res
            # ignora se nel frattempo è cambiata la selezione
            sel = self.issue_tree.currentItem()
            if not sel or sel.data(0, UR).get("number") != num:
                return
            self.issue_comments = comments
            txt = self.issue_body.toPlainText()
            if issue_reactions:
                txt += ("\n\n" + tr("Reazioni: {r}")
                        .format(r=self._reactions_text(issue_reactions)))
            for idx, c in enumerate(comments, 1):
                when = (c.get("created_at") or "")[:10]
                txt += (f"\n\n──── #{idx} {c['user']['login']} · {when} ────\n"
                        + (c.get("body") or ""))
                if c.get("_reactions"):
                    txt += ("\n" + tr("Reazioni: {r}")
                            .format(r=self._reactions_text(c["_reactions"])))
            self.issue_body.setPlainText(txt)

        self.run_async(work, merge, block=False)

    def cur_issue(self):
        it = self.issue_tree.currentItem()
        if not it:
            QMessageBox.information(self, APP, tr("Seleziona una issue."))
            return None
        return it.data(0, UR)

    def issue_open(self):
        i = self.cur_issue()
        if i:
            QDesktopServices.openUrl(QUrl(i["html_url"]))

    def issue_comment(self):
        i = self.cur_issue()
        s = self.slug()
        if not i or not s:
            return

        def open_dlg(users):
            """Apre il dialog commento con i collaboratori per @menzioni."""
            logins = [u["login"] for u in users or []]
            d = CommentDialog(self, logins)
            if not d.exec() or not d.body.toPlainText().strip():
                return
            body = d.body.toPlainText()
            self.run_async(
                lambda: api("POST",
                            f"/repos/{s[0]}/{s[1]}/issues/{i['number']}/comments",
                            {"body": body}),
                lambda _: self.issue_selected(self.issue_tree.currentItem(), None),
                msg=tr("Invio commento…"))

        self.run_async(
            lambda: api_paged(f"/repos/{s[0]}/{s[1]}/collaborators"),
            open_dlg, lambda e: open_dlg([]), block=False)

    def issue_react(self):
        i = self.cur_issue()
        s = self.slug()
        if not i or not s:
            return
        # bersagli possibili: l'issue stessa o uno dei suoi commenti
        targets = [(tr("Issue #{n}").format(n=i["number"]), None)]
        for idx, c in enumerate(getattr(self, "issue_comments", []) or [], 1):
            first = (c.get("body") or "").splitlines()
            preview = first[0][:60] if first else ""
            targets.append(
                (tr("Commento {n} — {p}").format(n=idx, p=preview), c["id"]))
        labels = [t[0] for t in targets]
        choice, ok = QInputDialog.getItem(
            self, tr("Aggiungi reazione"), tr("Su:"), labels, 0, False)
        if not ok:
            return
        emoji = [f"{e} {k}" for k, e in REACTIONS.items()]
        pick, ok = QInputDialog.getItem(
            self, tr("Aggiungi reazione"), tr("Reazione:"), emoji, 0, False)
        if not ok:
            return
        content = pick.rsplit(" ", 1)[-1]
        cid = targets[labels.index(choice)][1]
        path = (f"/repos/{s[0]}/{s[1]}/issues/comments/{cid}/reactions"
                if cid else f"/repos/{s[0]}/{s[1]}/issues/{i['number']}/reactions")
        self.run_async(
            lambda: api("POST", path, {"content": content}),
            lambda _: self.issue_selected(self.issue_tree.currentItem(), None),
            msg=tr("Invio reazione…"))

    def issue_assign(self):
        i = self.cur_issue()
        s = self.slug()
        if not i or not s:
            return
        cur = ", ".join(a["login"] for a in i.get("assignees") or [])
        users, ok = QInputDialog.getText(
            self, tr("Assegna issue"),
            tr("Login degli assegnatari (virgola, vuoto = nessuno):"),
            text=cur)
        if not ok:
            return
        assignees = [u.strip() for u in users.split(",") if u.strip()]
        self.run_async(
            lambda: api("PATCH", f"/repos/{s[0]}/{s[1]}/issues/{i['number']}",
                        {"assignees": assignees}),
            lambda _: self.load_issues(), msg=tr("Aggiornamento issue…"))

    def issue_toggle(self):
        i = self.cur_issue()
        s = self.slug()
        if not i or not s:
            return
        new = "closed" if i.get("state") == "open" else "open"
        self.run_async(
            lambda: api("PATCH", f"/repos/{s[0]}/{s[1]}/issues/{i['number']}",
                        {"state": new}),
            lambda _: self.load_issues(), msg=tr("Aggiornamento issue…"))

    def new_issue(self):
        s = self.slug()
        if not self.repo or not s or not self.need_server():
            return
        d = IssueDialog(self)
        if not d.exec() or not d.title.text().strip():
            return
        data = {"title": d.title.text().strip(), "body": d.body.toPlainText()}
        self.run_async(lambda: api("POST", f"/repos/{s[0]}/{s[1]}/issues", data),
                       lambda _: self.load_issues(), msg=tr("Creazione issue…"))

    # ------------------------------------------------------------ actions (CI/CD)
    def load_actions(self):
        self.act_tree.clear()
        s = self.slug()
        if not self.repo or not s:
            self.act_info.setText(tr("Il repository non ha un remote Gitea."))
            return
        if not self.need_server(silent=True):
            self.act_info.setText(tr("Configura server e token in File > Opzioni."))
            return
        o, n = s
        self.act_info.setText(tr("Caricamento…"))

        def work():
            res = api("GET", f"/repos/{o}/{n}/actions/tasks",
                      params={"limit": 50})
            if isinstance(res, dict):
                for k in ("workflow_runs", "data", "runs", "tasks"):
                    if isinstance(res.get(k), list):
                        return res[k]
                return []
            return res or []

        self.run_async(work, self.fill_actions,
                       lambda e: self.act_info.setText(
                           tr("Actions non disponibili: {e}").format(e=e)),
                       block=False)

    def fill_actions(self, runs):
        self.act_tree.clear()
        for r in runs:
            status = r.get("status") or r.get("conclusion") or ""
            it = QTreeWidgetItem([
                str(r.get("run_number") or r.get("id") or ""),
                r.get("display_title") or r.get("name") or "",
                str(r.get("workflow_id") or r.get("workflow_name") or ""),
                r.get("head_branch") or "",
                r.get("event") or "",
                status,
                (r.get("updated_at") or r.get("created_at") or "")[:16]
                .replace("T", " ")])
            it.setData(0, UR, r)
            self.act_tree.addTopLevelItem(it)
        self.act_info.setText(tr("{n} run").format(n=len(runs)))

    def action_open(self):
        it = self.act_tree.currentItem()
        url = it.data(0, UR).get("html_url") if it else ""
        if url:
            QDesktopServices.openUrl(QUrl(url))
        else:
            base = self.repo_web_url()
            if base:
                QDesktopServices.openUrl(QUrl(base + "/actions"))

    def run_workflow(self):
        s = self.slug()
        if not self.repo or not s or not self.need_server():
            return

        def pick(wfs):
            """Sceglie il workflow e il ref, poi invia il dispatch."""
            if not wfs:
                QMessageBox.information(
                    self, APP,
                    tr("Nessun workflow trovato (o Actions non abilitate)."))
                return
            names = [w.get("path") or w.get("name") or "" for w in wfs]
            wf, ok = QInputDialog.getItem(
                self, tr("Esegui workflow"), tr("Workflow:"), names, 0, False)
            if not ok or not wf:
                return
            ref, ok = QInputDialog.getText(
                self, tr("Esegui workflow"), tr("Branch/ref:"),
                text=self.repo.branch())
            if not ok or not ref.strip():
                return
            self.run_async(
                lambda: api("POST",
                            f"/repos/{s[0]}/{s[1]}/actions/workflows/{wf}/dispatches",
                            {"ref": ref.strip()}),
                lambda _: self.load_actions(), msg=tr("Avvio workflow…"))

        self.run_async(
            lambda: api_paged(f"/repos/{s[0]}/{s[1]}/actions/workflows"),
            pick, block=False)

    # ------------------------------------------------------------ varie
    def open_settings(self):
        if SettingsDialog(self).exec() and self.repo:
            self.refresh(True)

    def open_about(self):
        """Open the About dialog."""
        AboutDialog(self, lang_mgr)

    def open_sponsor(self):
        """Open the Sponsor dialog."""
        SponsorDialog(self, lang_mgr)

    def open_help(self):
        """Open the Help dialog (F1)."""
        HelpDialog(self, lang_mgr)

    def open_log(self):
        """Open the application log viewer."""
        LogViewerDialog(self, lang_mgr).exec()

    def retranslate(self):
        """Ricostruisce l'interfaccia nella lingua corrente (senza riavvio).

        Ricrea barra dei menu, dock repository, toolbar e widget centrale;
        lo stato del repository aperto viene ripristinato.
        """
        self.menuBar().clear()
        self._build_menu()
        for d in self.findChildren(QDockWidget):
            self.removeDockWidget(d)
            d.deleteLater()
        for tb in self.findChildren(QToolBar):
            self.removeToolBar(tb)
            tb.deleteLater()
        cw = self.centralWidget()
        if cw is not None:
            self.takeCentralWidget()
            cw.deleteLater()
        self._build_ui()
        self.load_repos()
        if self.repo:
            self.stack.setCurrentIndex(1)
            self.refresh(True)
            self.update_header()

    def check_updates(self):
        """Check for a newer release (Info menu).

        Queries both GitHub and the configured Gitea server (same repo
        slug) on the thread pool; the result or error is shown with a
        message box by ``update.py``.
        """
        self.statusBar().showMessage(tr("Controllo aggiornamenti…"))
        self.run_async(
            lambda: update.fetch_latest(server=cfg("server", ""),
                                        token=get_token(),
                                        insecure=cfg("insecure", False)),
            lambda rel: update.show_result(self, rel, lang_mgr),
            lambda e: update.show_error(self, e, lang_mgr),
            block=False)

    def open_stash(self):
        if self.repo:
            StashDialog(self, self.repo).exec()
            self.refresh(True)

    def open_submodules(self):
        if self.repo:
            SubmodulesDialog(self, self.repo).exec()
            self.refresh(True)

    def open_lfs(self):
        if self.repo:
            LfsDialog(self, self.repo).exec()
            self.refresh(True)

    def open_tags(self):
        if self.repo:
            TagDialog(self).exec()
            self.refresh(True)

    def open_contrib(self):
        if self.repo:
            ContributorsDialog(self, self.repo).exec()

    def open_notifications(self):
        if self.need_server():
            NotificationsDialog(self).exec()

    def open_webhook(self):
        WebhookDialog(self).exec()

    def repo_settings(self):
        if self.repo and RepoSettingsDialog(self, self.repo).exec():
            self.refresh(True)

    def open_explorer(self):
        if self.repo:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.repo.path))

    def open_term(self):
        if self.repo:
            open_terminal(self.repo.path)

    def open_editor(self, target=None):
        if not self.repo:
            return
        cmd = cfg("editor", "code") or "code"
        try:
            subprocess.Popen(f'{cmd} "{target or self.repo.path}"', shell=True, cwd=self.repo.path)
        except OSError as e:
            self.error(str(e))


def main():
    global bridge
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    bridge = Bridge()
    apply_theme(app)
    _assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    for _name in ("gitea.ico", "gitea.png"):
        _icon = os.path.join(_assets, _name)
        if os.path.exists(_icon):
            app.setWindowIcon(QIcon(_icon))
            break
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Tuxxle.GiteaDesktop")
    from version import __version__
    log.info("Avvio %s v%s", APP, __version__)
    w = MainWindow()
    w.show()
    if not cfg("server", ""):
        QTimer.singleShot(300, lambda: w.need_server())
    sys.exit(app.exec())


if __name__ == "__main__":
    main()