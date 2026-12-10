# TO-DO

## In corso

Nessun compito in corso.

## Pianificato

- [ ] Blame/annotate per file nella Cronologia
- [ ] Cherry-pick interattivo multi-commit
- [ ] Elenco release Gitea (scarica asset, crea release)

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
- [x] Firma Authenticode dell'eseguibile (`INST/sign.py`, `--sign` in compile.py)
- [x] Reazioni emoji e @menzioni nei commenti delle issue
- [x] Diff tra due commit arbitrari (Ctrl+clic in Cronologia)
- [x] Scheda Actions (CI/CD): run, workflow_dispatch, apri nel browser
- [x] `docs/STRUCT.md` con la struttura del progetto
- [x] `INST/sign.md` con le istruzioni per la firma dell'eseguibile
- [x] Notifiche Gitea (`Repository → Notifiche…`): elenco e marcatura lette
- [x] Grafico dei contributi per autore (`Repository → Contributori…`)
- [x] Webhook Gitea per refresh automatico (`Repository → Webhook…`,
      verifica firma HMAC, registrazione via API)
- [x] Gestione tag (`Repository → Tag…` + menu Cronologia): elenco, crea,
      elimina locale/remoto, push
- [x] Ricerca full-text nei diff (Ctrl+F) in tutti i pannelli diff
- [x] Controllo conflitti prima del merge (`git merge-tree --write-tree`,
      git ≥ 2.38)
