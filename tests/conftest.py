"""Configurazione pytest per Gitea Desktop.

Imposta la piattaforma Qt offscreen e aggiunge la radice del progetto
a ``sys.path`` in modo che i test possano importare ``main`` e gli
altri moduli.
"""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
