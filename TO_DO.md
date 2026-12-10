# TO-DO

## In corso

Nessun compito in corso.

## Pianificato

- [ ] Reazioni e mention nei commenti delle issue
- [ ] Diff tra due commit arbitrari (Ctrl+clic)
- [ ] Integrazione CI/CD (Actions) nel tab dedicato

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
- [x] Scheda «Issue»: elenco, creazione, chiusura/riapertura, apri nel browser
- [x] Staging per hunk dal menu contestuale del file (`git apply --cached`)
- [x] Anteprima immagini nei diff (prima/dopo) in Modifiche e Cronologia
- [x] Grafo dei branch nella Cronologia con corsie colorate
- [x] Co-autori con trailer `Co-authored-by:` nel box commit
- [x] Gestione submodule (`Repository → Submodule…`)
- [x] Login OAuth2 dalle Opzioni (authorization code, redirect localhost)
- [x] Controllo aggiornamenti da GitHub releases (`update.py`, menu Info)
- [x] Suite di test pytest in `tests/` (helper, Repo, grafo, lang, update)
- [x] `logger.py` con rotazione in `logs/` e `view_log.py` (Info → Visualizza log)
- [x] `help.py`: dialog «Guida» nel menu Info (F1)
- [x] Cambio lingua senza riavvio (rebuild dell'interfaccia)
- [x] Screenshot dell'applicazione nel README (`docs/screenshot.png`)
- [x] Issue Gitea: commenti e assegnatari
- [x] Supporto a Git LFS (`Repository → Git LFS…`)
- [x] Signature dei commit (GPG/SSH) dalle Opzioni
