"""
Update checker for Gitea Desktop.

Queries the GitHub Releases API for ``Nsfr750/GiteaDesktop`` and
compares the latest tag with ``version.__version__`` (Semantic
Versioning 2.0.0). The network call runs off the GUI thread via
``MainWindow.run_async``; ``show_result``/``show_error`` render the
outcome with ``QMessageBox``.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import json
import re
import urllib.request

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QWidget

from lang.language_manager import LanguageManager
from version import __version__

GITHUB_REPO = "Nsfr750/GiteaDesktop"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{GITHUB_REPO}/releases"


def parse_version(tag: str) -> tuple[int, ...]:
    """Convert a version tag into a comparable tuple of ints.

    Args:
        tag: version string such as ``v1.2.3`` or ``1.2.3-beta``

    Returns:
        Tuple of ints, e.g. ``(1, 2, 3)``; ``(0,)`` if nothing parses.
    """
    parts = tuple(int(x) for x in re.findall(r"\d+", tag or "")[:3])
    return parts or (0,)


def is_newer(remote: str, local: str = __version__) -> bool:
    """Return True if ``remote`` is a newer version than ``local``.

    Args:
        remote: remote version tag
        local: local version string (defaults to ``__version__``)
    """
    return parse_version(remote) > parse_version(local)


def fetch_latest(timeout: int = 15) -> dict:
    """Fetch the latest release metadata from the GitHub API.

    Args:
        timeout: request timeout in seconds

    Returns:
        Dict with ``version`` (tag), ``url`` and ``body`` keys, or an
        empty dict when the repo has no releases.
    """
    req = urllib.request.Request(RELEASES_API)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "GiteaDesktop")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return {
        "version": data.get("tag_name") or data.get("name") or "",
        "url": data.get("html_url") or RELEASES_PAGE,
        "body": data.get("body") or "",
    }


def show_result(parent: QWidget, rel: dict, lang: LanguageManager) -> None:
    """Show the outcome of an update check.

    Offers to open the release page when a newer version exists.

    Args:
        parent: parent widget for the message box
        rel: dict returned by :func:`fetch_latest` (empty = no releases)
        lang: language manager for translations
    """
    title = lang.t("update_title")
    if not rel or not rel.get("version"):
        QMessageBox.information(parent, title, lang.t("update_no_release"))
        return
    if is_newer(rel["version"]):
        answer = QMessageBox.question(
            parent, title,
            lang.t("update_available", version=rel["version"],
                   current=__version__))
        if answer == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(rel["url"]))
    else:
        QMessageBox.information(
            parent, title, lang.t("update_latest", version=__version__))


def show_error(parent: QWidget, err: object, lang: LanguageManager) -> None:
    """Show a failed update check.

    Args:
        parent: parent widget for the message box
        err: exception raised by :func:`fetch_latest`
        lang: language manager for translations
    """
    QMessageBox.warning(parent, lang.t("update_title"),
                        lang.t("update_error", error=err))
