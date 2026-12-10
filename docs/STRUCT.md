# Struttura del progetto Gitea Desktop

Descrizione dell'organizzazione del codice e delle directory del repository.

```text
GiteaDesktop/
├── main.py                 # Applicazione: GUI PySide6, client Git e API Gitea
├── about.py                # Dialog «Informazioni»
├── help.py                 # Dialog «Guida» (F1)
├── sponsor.py              # Dialog «Sponsor» con QR Monero (qrcode + wand, senza PIL)
├── logger.py               # Logging con rotazione (logs/gitea_desktop.log)
├── view_log.py             # Visualizzatore del file di log
├── update.py               # Controllo aggiornamenti dalle GitHub releases
├── version.py              # Versione dell'applicazione (Semantic Versioning 2.0.0)
│
├── lang/                   # Sistema di localizzazione
│   ├── __init__.py
│   ├── language_manager.py # Gestore lingua: LanguageManager.t(), set_language()
│   └── translations.py     # Dizionari delle traduzioni (it, en)
│
├── assets/                 # Risorse grafiche
│   ├── gitea.png           # Icona sorgente (PNG)
│   ├── gitea.ico           # Icona multi-size generata via Wand (256/48/32/16)
│   └── gitea.svg
│
├── docs/                   # Documentazione
│   ├── STRUCT.md           # Questo file
│   └── screenshot.png      # Screenshot nel README
│
├── tests/                  # Test (pytest, componenti non-GUI)
│   ├── conftest.py         # Piattaforma Qt offscreen + sys.path
│   ├── test_core.py        # Helper: hunks, immagini, remote, versioni, lang
│   └── test_repo.py        # Wrapper Repo su repository temporanei
│
├── logs/                   # File generati a runtime
│   └── gitea_desktop.log   # Log applicativo (rotazione automatica)
│
├── INST/                   # Installazione e compilazione
│   ├── compile.py          # Compilazione standalone con Nuitka (+ --sign, --installer)
│   ├── installer.nsi       # Installer NSIS da dist\main.dist\ → Setup.exe
│   ├── sign.py             # Firma Authenticode dell'eseguibile (signtool)
│   ├── sign.md             # Istruzioni per la firma dell'eseguibile
│   ├── clean_pycache.py    # Pulizia delle cartelle __pycache__
│   └── requirements-build.txt  # Dipendenze di build
│
├── .github/                # Metadata GitHub
│   ├── CODEOWNERS          # Proprietario del codice (@Nsfr750)
│   └── FUNDING.yml         # Pulsante «Sponsor» (GitHub Sponsors, PayPal, sito)
│
├── requirements.txt        # Dipendenze runtime e di sviluppo
├── README.md               # Documentazione principale
├── CHANGELOG.md            # Storico delle versioni
├── TO_DO.md                # Attività pianificate
├── SECURITY.md             # Politica di sicurezza
└── LICENSE                 # Licenza GPLv3
```

## Moduli principali

### Nucleo applicativo

| File | Ruolo |
| ------ | ------ |
| `main.py` | Entry point unico. Contiene la GUI (PySide6), il wrapper Git (`Repo`, `run_git`, `run_git_raw`), il client API Gitea (`api`, `api_paged`), le cinque schede (Modifiche, Cronologia, Pull request, Issue, Actions), lo staging per hunk, l'anteprima immagini, il grafo dei branch, i co-autori, i submodule, il login OAuth2, le notifiche, il grafico contributori, il server webhook, la gestione tag, la ricerca nei diff (`DiffPane`) e il controllo conflitti pre-merge (`merge-tree`). |
| `version.py` | `__version__` e metadati (`__author__`, `__copyright__`, …) secondo Semantic Versioning 2.0.0. |
| `update.py` | Confronta `__version__` con l'ultima release su GitHub (`Nsfr750/GiteaDesktop`) e mostra il risultato; chiamato dal menu Info. |

### Interfaccia

| File | Ruolo |
| ------ | ------ |
| `about.py` | `AboutDialog`: nome, versione e copyright; pulsante Chiudi rosso in basso a destra. |
| `help.py` | `HelpDialog`: guida d'uso in `QTextBrowser` (contenuto HTML nelle chiavi `help_text`/`help_title` di `translations.py`). |
| `sponsor.py` | `SponsorDialog`: link PayPal e QR Monero generati con `qrcode` + `wand` (mai PIL). |
| `view_log.py` | `LogViewerDialog`: ultime 2000 righe del log con pulsante Aggiorna. |

### Infrastruttura

| File | Ruolo |
| ------ | ------ |
| `logger.py` | `RotatingFileHandler` su `logs/gitea_desktop.log` (max 1 MB, 3 backup); console solo da WARNING. |
| `lang/language_manager.py` | `LanguageManager.t(key, **kwargs)`: la chiave è il testo sorgente in italiano, con fallback alla chiave stessa e supporto a `str.format`. |
| `lang/translations.py` | Dizionario `TRANSLATIONS` per `it` ed `en` (nessun file JSON per le stringhe). |
| `INST/compile.py` | Build dell'eseguibile con Nuitka in `dist/` (onefile/standalone, Linux via Docker); rigenera `gitea.ico` dal PNG via Wand; flag `--copyright` obbligatorio. |
| `INST/clean_pycache.py` | Rimozione ricorsiva di `__pycache__` e `.pyc`. |

## Directory

- **`lang/`** — pacchetto di localizzazione; aggiungere una lingua significa aggiungere un dizionario a `TRANSLATIONS`.
- **`assets/`** — icone dell'applicazione; `gitea.ico` è rigenerato dalla build.
- **`docs/`** — documentazione in Markdown e screenshot.
- **`tests/`** — test pytest dei componenti non-GUI; esecuzione con `pytest` dalla radice.
- **`INST/`** — strumenti di build: `compile.py` produce l'eseguibile standalone con Nuitka (`dist/GiteaDesktop.exe`).
- **`logs/`** — file generati a runtime (log applicativo). Non versionare i contenuti.

## File generati a runtime

I seguenti file sono creati dall'applicazione e non vanno modificati a mano:

- `dist/` — output della compilazione Nuitka.
- `__pycache__/` — bytecode Python (rimosso da `INST/clean_pycache.py`).
- `logs/gitea_desktop.log` — log applicativo.
- Preferenze utente — salvate via `QSettings` nel registro/profilo utente (non nel repository); il token API è nel Credential Manager tramite `keyring` quando disponibile.
