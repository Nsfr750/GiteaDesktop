"""
Update checker for Gitea Desktop.

Queries the GitHub Releases API for ``Nsfr750/GiteaDesktop`` and — when a
Gitea server is configured — its ``/api/v1/repos/…/releases`` endpoint
for the same repository slug. The newest version tag found wins. The
network call runs off the GUI thread via ``MainWindow.run_async``;
``show_result``/``show_error`` render the outcome with ``QMessageBox``.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import json
import re
import ssl
import urllib.error
import urllib.request

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMessageBox, QWidget

from lang.language_manager import LanguageManager
from version import __version__

GITHUB_REPO = "Nsfr750/GiteaDesktop"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{GITHUB_REPO}/releases"
GITEA_REPO = "Nsfr750/GiteaDesktop"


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


def _fetch_json(url: str, token: str = "", insecure: bool = False,
                timeout: int = 15) -> object:
    """GET ``url`` as JSON with optional token auth and SSL skip."""
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", "GiteaDesktop")
    if token:
        req.add_header("Authorization", f"token {token}")
    ctx = ssl._create_unverified_context() if insecure else None
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return json.loads(r.read())


def _rel_dict(data: dict, fallback_url: str, source: str) -> dict:
    return {
        "version": data.get("tag_name") or data.get("name") or "",
        "url": data.get("html_url") or fallback_url,
        "body": data.get("body") or "",
        "source": source,
    }


def _github_latest(timeout: int) -> dict:
    """Latest release from the GitHub Releases API.

    ``releases/latest`` answers 404 when the repo has no release yet:
    in that case the releases list is checked before giving up.
    """
    try:
        data = _fetch_json(RELEASES_API, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        data = _fetch_json(
            f"https://api.github.com/repos/{GITHUB_REPO}/releases?per_page=1",
            timeout=timeout)
        data = data[0] if isinstance(data, list) and data else {}
    if not data:
        return {}
    return _rel_dict(data, RELEASES_PAGE, "GitHub")


def _gitea_latest(server: str, token: str, insecure: bool,
                  timeout: int) -> dict:
    """Latest release from the configured Gitea server.

    Uses ``releases/latest``; on 404 (repo missing, endpoint absent on
    old Gitea, or no releases) falls back to ``releases?limit=1``, and
    a further 404 simply means "no release on this source".
    """
    base = server.rstrip("/") + f"/api/v1/repos/{GITEA_REPO}"
    try:
        data = _fetch_json(base + "/releases/latest", token, insecure,
                           timeout)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        try:
            data = _fetch_json(base + "/releases?limit=1", token,
                               insecure, timeout)
        except urllib.error.HTTPError as e2:
            if e2.code != 404:
                raise
            data = []
        data = data[0] if isinstance(data, list) and data else {}
    if not data:
        return {}
    page = server.rstrip("/") + f"/{GITEA_REPO}/releases"
    return _rel_dict(data, page, urllib.parse.urlparse(server).netloc)


def fetch_latest(timeout: int = 15, server: str = "", token: str = "",
                 insecure: bool = False) -> dict:
    """Fetch the newest release across GitHub and the Gitea server.

    Args:
        timeout: request timeout in seconds
        server: configured Gitea base URL (empty = GitHub only)
        token: access token for the Gitea server (private repos)
        insecure: skip SSL verification (self-signed certs)

    Returns:
        Dict with ``version``, ``url``, ``body`` and ``source`` keys —
        empty dict when no release is found anywhere.

    Raises:
        Exception: only when every reachable source fails.
    """
    rels, errs = [], []
    try:
        rels.append(_github_latest(timeout))
    except Exception as e:  # noqa: BLE001 — si riprova con Gitea
        errs.append(e)
    if server:
        try:
            r = _gitea_latest(server, token, insecure, timeout)
            if r:
                rels.append(r)
        except Exception as e:  # noqa: BLE001
            errs.append(e)
    rels = [r for r in rels if r.get("version")]
    if not rels:
        if errs:
            raise errs[0]
        return {}
    return max(rels, key=lambda r: parse_version(r["version"]))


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
    source = rel.get("source") or ""
    if is_newer(rel["version"]):
        answer = QMessageBox.question(
            parent, title,
            lang.t("update_available", version=rel["version"],
                   current=__version__, source=source))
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
