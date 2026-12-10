"""Dialog «Guida» di Gitea Desktop.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

from lang.language_manager import LanguageManager

_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


class HelpDialog(QDialog):
    """Finestra di aiuto con le istruzioni d'uso dell'applicazione."""

    def __init__(self, parent: QWidget, lang: LanguageManager) -> None:
        """Build and show the help dialog.

        Args:
            parent: parent widget
            lang: language manager for translations
        """
        super().__init__(parent)
        self.setWindowTitle(lang.t("help_title"))
        self.resize(700, 620)
        lay = QVBoxLayout(self)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(lang.t("help_text"))
        lay.addWidget(browser, 1)

        row = QHBoxLayout()
        row.addStretch()
        b_close = QPushButton(lang.t("close"))
        b_close.setStyleSheet(_CLOSE_STYLE)
        b_close.clicked.connect(self.accept)
        row.addWidget(b_close)
        lay.addLayout(row)

        self.exec()
