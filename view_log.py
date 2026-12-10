"""Visualizzatore del file di log di Gitea Desktop.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from lang.language_manager import LanguageManager
from logger import LOG_FILE

_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


class LogViewerDialog(QDialog):
    """Mostra il contenuto di ``logs/gitea_desktop.log`` con aggiornamento."""

    def __init__(self, parent: QWidget, lang: LanguageManager) -> None:
        """Build the log viewer dialog.

        Args:
            parent: parent widget
            lang: language manager for translations
        """
        super().__init__(parent)
        self._lang = lang
        self.setWindowTitle(lang.t("log_title"))
        self.resize(760, 480)
        lay = QVBoxLayout(self)

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        lay.addWidget(self.text, 1)

        row = QHBoxLayout()
        b_reload = QPushButton(lang.t("reload"))
        b_reload.clicked.connect(self.reload)
        row.addWidget(b_reload)
        row.addStretch()
        b_close = QPushButton(lang.t("close"))
        b_close.setStyleSheet(_CLOSE_STYLE)
        b_close.clicked.connect(self.accept)
        row.addWidget(b_close)
        lay.addLayout(row)

        self.reload()

    def reload(self) -> None:
        """Ricarica il contenuto del log (ultime 2000 righe)."""
        try:
            lines = LOG_FILE.read_text(
                encoding="utf-8", errors="replace").splitlines()[-2000:]
            self.text.setPlainText(
                "\n".join(lines) if lines else self._lang.t("log_empty"))
        except OSError:
            self.text.setPlainText(
                self._lang.t("log_not_found").format(path=LOG_FILE))
        self.text.moveCursor(QTextCursor.MoveOperation.End)
