"""Sistema di logging centralizzato di Gitea Desktop.

Scrive i log in ``logs/gitea_desktop.log`` con rotazione automatica
(max 1 MB per file, 3 backup) e li riporta su console solo da WARNING in su.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_FILE = LOG_DIR / "gitea_desktop.log"

_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_configured = False


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configura e restituisce il logger dell'applicazione.

    Idempotente: le chiamate successive restituiscono il logger già
    configurato senza aggiungere handler duplicati.

    Args:
        level: livello minimo registrato su file

    Returns:
        Il logger ``gitea_desktop``.
    """
    global _configured
    logger = logging.getLogger("gitea_desktop")
    if _configured:
        return logger
    LOG_DIR.mkdir(exist_ok=True)
    logger.setLevel(level)
    fmt = logging.Formatter(_FORMAT, datefmt="%Y-%m-%d %H:%M:%S")

    fh = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3,
                             encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler()
    sh.setLevel(logging.WARNING)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    logger.propagate = False
    _configured = True
    return logger


def get_logger() -> logging.Logger:
    """Restituisce il logger dell'applicazione, configurandolo se necessario."""
    return setup_logging()
