# TO-DO

## In corso

Nessun compito in corso.

## Pianificato

- [ ] Suite di test pytest in `tests/` (livello Git/API, senza GUI)
- [ ] `logger.py` con rotazione in `logs/` e `view_log.py` per consultarli
- [ ] `help.py`: dialog «Guida» nel menu Info
- [ ] Cambio lingua senza riavvio (retranslate dei widget)
- [ ] Screenshot dell'applicazione nel README
- [ ] Gestione delle issue Gitea dalla scheda dedicata
- [ ] Supporto a submodule e Git LFS
- [ ] Signature dei commit (GPG/SSH)

## Fatto

- [x] Menu «Info» con dialog Informazioni (`about.py`) e Sponsor (`sponsor.py`)
- [x] Internazionalizzazione (`lang/`): italiano e inglese dalle Opzioni
- [x] Solo tema scuro (palette Fusion)
- [x] Icona dell'app (`assets/gitea.png`, `assets/gitea.ico`) e
      AppUserModelID `Tuxxle.GiteaDesktop`
- [x] Build Nuitka in `INST/compile.py` (+ `clean_pycache.py`,
      `requirements-build.txt`)
- [x] `version.py` con versione SemVer 2.0.0
- [x] `README.md`, `CHANGELOG.md`, `SECURITY.md`, `TO_DO.md`, LICENSE (GPLv3)
- [x] `requirements.txt` (PySide6, keyring, qrcode, Wand)
- [x] Clonazione dall'elenco repo Gitea o da URL
- [x] Creazione repository locale guidata (README, .gitignore, branch)
- [x] Pubblicazione su Gitea via API (utente o organizzazione)
- [x] Scheda Modifiche: diff, staging selettivo, amend, undo, conflitti
- [x] Gestione branch completa (checkout, crea, merge, rebase, rinomina, elimina)
- [x] Cronologia con diff per commit e azioni (tag, revert, cherry-pick, reset)
- [x] Pull request: elenco, creazione, checkout, merge, chiusura
- [x] Gestione stash con anteprima diff
- [x] Sync intelligente (fetch/pull/push/pubblica) con conteggio ahead-behind
- [x] Token nel Credential Manager via `keyring` (fallback QSettings)
