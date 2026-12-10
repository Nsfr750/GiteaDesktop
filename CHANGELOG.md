<!-- markdownlint-disable MD024 — i nomi di sezione (Aggiunto, Modificato, …) si ripetono per ogni versione per convenzione Keep a Changelog -->
# Changelog

Tutte le modifiche rilevanti a questo progetto saranno documentate in questo file.

Il formato è basato su [Keep a Changelog](https://keepachangelog.com/it/1.1.0/),
e il progetto aderisce al [Semantic Versioning 2.0.0](https://semver.org/lang/it/).

## [1.1.0] - 2026-12-10

### Aggiunto

- Dialog «Notifiche Gitea» (`Repository → Notifiche…`): elenco delle
  notifiche con stato letto/non letto (grassetto), apertura nel browser,
  marcatura singola (`PATCH /notifications/threads/{id}`) o globale
  (`PUT /notifications`) come letta.
- Dialog «Contributi per autore» (`Repository → Contributori…`):
  grafico a barre orizzontali dei commit per autore basato su
  `git shortlog -sne --all` (widget custom `ContribChart`).
- Webhook Gitea (`Repository → Webhook…`): server HTTP locale
  (`ThreadingHTTPServer`) che provoca un refresh automatico alla
  ricezione di un evento push; verifica opzionale della firma HMAC
  `X-Gitea-Signature`; registrazione del webhook sul repository via API
  (`POST /repos/{o}/{r}/hooks`).
- Gestione tag (`Repository → Tag…` e «Gestisci tag…» nel menu
  contestuale della Cronologia): elenco con commit e messaggio,
  creazione annotata o leggera, eliminazione locale e remota, push
  singolo o di tutti i tag.
- Ricerca full-text nei diff con `Ctrl+F` (`DiffPane`): evidenziazione
  di tutte le occorrenze, conteggio e navigazione
  precedente/successiva; attiva in Modifiche, Cronologia, Stash e
  staging per hunk.
- Controllo conflitti preventivo prima del merge: dry-run con
  `git merge-tree --write-tree` (git ≥ 2.38) che elenca i file in
  conflitto nella conferma (`Repo.merge_conflicts`).

### Modificato

- `INST/compile.py`: la build predefinita è ora la distribuzione a
  cartella (`--standalone`) con zip `GiteaDesktop-<ver>-win64.zip`,
  perché il bootstrap del single-file (`--onefile`, ancora disponibile)
  viene segnalato dalle euristiche antivirus (es. `Generic.PyInject`);
  su Windows la build preferisce il toolchain MSVC (`--msvc=latest`,
  falsi positivi inferiori rispetto a MinGW) e usa `--deployment`.
- `update.py`: il controllo aggiornamenti interroga anche il server
  Gitea configurato (`/api/v1/repos/Nsfr750/GiteaDesktop/releases`)
  oltre a GitHub; la versione più recente trovata vince e il messaggio
  indica la fonte.

### Aggiunto

- Prima release: client Git desktop in stile GitHub Desktop per server
  Gitea self-hosted, in un unico file `main.py` (PySide6).
- Gestione repository: clonazione dall'elenco dei repo del server (con
  filtro) o da URL, aggiunta di repository locali, creazione guidata con
  README, `.gitignore` e branch iniziale personalizzabile.
- Pubblicazione su Gitea via API (`/user/repos`, `/orgs/{org}/repos`) con
  scelta del proprietario e visibilità privata/pubblica.
- Scheda «Modifiche»: badge di stato colorati, diff con evidenziazione,
  opzione ignora-spazi, staging selettivo, commit, amend, annulla commit,
  scarta modifiche, aggiungi a `.gitignore` e risoluzione conflitti
  (nostra/loro versione, segna come risolto).
- Gestione branch: checkout (con auto-stash se ci sono modifiche locali),
  creazione, merge, rebase, rinomina ed eliminazione — locali e remoti.
- Scheda «Cronologia»: log del branch corrente o di tutti i branch,
  ricerca, diff per commit e azioni su commit (branch, tag, checkout
  detached, revert, cherry-pick, reset soft/mixed/hard, apri su Gitea).
- Scheda «Pull request» (API Gitea): elenco aperte/chiuse/tutte,
  creazione, checkout locale (`pull/N/head`), merge
  (merge/rebase/rebase-merge/squash) e chiusura.
- Scheda «Issue» (API Gitea): elenco aperte/chiuse/tutte con etichette,
  creazione, apertura nel browser e chiusura/riapertura.
- Staging per hunk: dal menu contestuale del file è possibile mettere
  in stage solo i blocchi di diff selezionati (`git apply --cached`).
- Anteprima affiancata delle immagini modificate (prima/dopo) sia nella
  scheda Modifiche sia nella Cronologia.
- Grafo dei branch nella colonna iniziale della Cronologia con corsie
  colorate, nodi e archi di merge.
- Co-autori: campo dedicato nel box commit che aggiunge i trailer
  `Co-authored-by:` (ripristinati anche da amend e annulla commit).
- Gestione dei submodule (`Repository → Submodule…`): elenco con stato,
  aggiunta, aggiornamento ricorsivo, sync, apertura cartella e
  deinizializzazione.
- Login OAuth2 dalle Opzioni: flusso authorization code con redirect su
  `http://127.0.0.1:8765/callback` e scambio del token via API Gitea.
- Controllo aggiornamenti (`update.py`, voce «Controlla aggiornamenti»
  nel menu Info): confronta la release più recente su GitHub con la
  versione installata e propone di aprire la pagina delle release.
- Issue: commenti (visualizzazione e invio) e assegnatari
  (colonna dedicata, dialog di assegnazione).
- Gestione Git LFS (`Repository → Git LFS…`): pattern tracciati, file LFS,
  inizializzazione, track, pull e informazioni sull'ambiente.
- Firma dei commit (GPG/SSH) dalle Opzioni con chiave opzionale; stato
  della firma mostrato nei dettagli del commit in Cronologia.
- `logger.py`: log applicativo con rotazione in `logs/gitea_desktop.log`;
  `view_log.py` con visualizzatore (Info → Visualizza log).
- `help.py`: dialog «Guida» (F1) con le istruzioni d'uso.
- Cambio lingua senza riavvio: l'interfaccia viene ricostruita nella
  lingua selezionata.
- Suite di test pytest in `tests/` (componenti non-GUI: helper, Repo,
  grafo dei branch, gestore lingua, versioni).
- Screenshot dell'applicazione in `docs/screenshot.png` e nel README;
  struttura del progetto in `docs/STRUCT.md`.
- `INST/sign.py`: firma Authenticode dell'eseguibile con `signtool`
  (SHA-256 + timestamp RFC3161, certificato predefinito
  `X:\Certificati\tuxxle.pfx`, password da `SIGN_PASSWORD` o interattiva);
  opzione `--sign` in `INST/compile.py` per firmare dopo la build.
- Issue: reazioni emoji su issue e commenti (👍 👎 😄 🎉 😕 ❤️ 🚀 👀) e
  @menzioni dei collaboratori nel dialog dei commenti.
- Diff tra due commit arbitrari: selezione con Ctrl+clic nella
  Cronologia (o voce «Diff tra i due commit» del menu contestuale).
- Scheda «Actions» (CI/CD): elenco dei workflow run (titolo, workflow,
  branch, evento, stato), esecuzione manuale via `workflow_dispatch` e
  apertura nel browser.
- Gestione stash con anteprima diff: crea, applica, pop, elimina.
- Banner di stato per merge/rebase/cherry-pick/revert in corso con
  Continua/Interrompi.
- Pulsante di sync intelligente: Fetch / Pull ↓ / Push ↑ / Pubblica
  branch / Pubblica repository in base ad ahead-behind; push dei tag.
- Aggiornamento automatico ogni 4 s e auto-fetch ogni 5 minuti.
- Opzioni (`File → Opzioni`): URL server, token (salvato nel Credential
  Manager via `keyring`), ignora SSL self-signed, identità Git, branch
  predefinito, strategia pull, editor esterno.
- Menu «Info» con dialog «Informazioni» (`about.py`) e «Sponsor»
  (`sponsor.py`, QR Monero generato con qrcode + wand, senza PIL).
- Internazionalizzazione (`lang/`): italiano e inglese selezionabili
  dalle Opzioni; solo tema scuro (palette Fusion).
- `version.py` con la versione dell'applicazione (Semantic Versioning 2.0.0).
- Icona dell'applicazione in `assets/` (`gitea.png`, `gitea.ico` multi-size)
  con AppUserModelID `Tuxxle.GiteaDesktop` su Windows.
- `INST/compile.py`: build dell'eseguibile con Nuitka (onefile/standalone,
  Linux via Docker) e `INST/clean_pycache.py`.
- Documentazione: `README.md`, `CHANGELOG.md`, `SECURITY.md`, `TO_DO.md`,
  `requirements.txt`, `requirements-build.txt`, licenza GPLv3.
