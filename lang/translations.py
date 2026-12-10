"""
Translation strings for Gitea Desktop.

The Italian source strings used in ``main.py`` double as keys: a key
missing from a language dictionary is displayed as-is (i.e. in
Italian). Named keys (``about_text``, ``menu_about`` …) are used by
``about.py`` and ``sponsor.py`` and are defined for every language.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

TRANSLATIONS = {
    "it": {
        # Named keys for standalone modules
        "menu_about": "Informazioni",
        "menu_sponsor": "Sponsor",
        "close": "Chiudi",
        "about_text": (
            "Gitea Desktop\n\n"
            "Client Git desktop in stile GitHub Desktop\n"
            "per server Gitea self-hosted.\n\n"
            "Versione: {version}\n"
            "Autore: Nsfr750 (Tuxxle)\n"
            "Licenza: GPLv3\n\n"
            "© Copyright 2024-2026 Nsfr750 - All rights reserved."
        ),
        "sponsor_text": (
            "Se trovi utile questo progetto,\n"
            "puoi sostenerne lo sviluppo:\n\n"
            "PayPal: https://paypal.me/3dmega\n\n"
            "Monero:\n47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3L"
            "vFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
        ),
        "log_title": "Log dell'applicazione",
        "log_empty": "(log vuoto)",
        "log_not_found": "Nessun file di log trovato in:\n{path}",
        "reload": "Aggiorna",
        "help_title": "Guida di Gitea Desktop",
        "help_text": (
            "<h2>Come usare Gitea Desktop</h2>"
            "<h3>1. Configurazione iniziale</h3>"
            "<p>In <i>File → Opzioni</i> inserisci l'URL del tuo server Gitea e "
            "un token di accesso (creato in Gitea: <i>Impostazioni → Applicazioni "
            "→ Genera token</i>), oppure usa <b>Accedi con OAuth</b> con un'app "
            "OAuth registrata (redirect <code>http://127.0.0.1:8765/callback</code>). "
            "Qui trovi anche identità Git, strategia di pull, editor esterno, "
            "firma dei commit e lingua.</p>"
            "<h3>2. Repository</h3>"
            "<ul><li><b>Clona</b> dall'elenco dei tuoi repository o incollando un URL.</li>"
            "<li><b>Aggiungi</b> una cartella locale esistente.</li>"
            "<li><b>Crea</b> un nuovo repository con README, .gitignore e branch.</li>"
            "<li><b>Pubblica</b> su Gitea dal pulsante di sync o dal menu Repository.</li></ul>"
            "<h3>3. Scheda Modifiche</h3>"
            "<ul><li>Spunta i file da mettere in stage; dal menu contestuale puoi "
            "<b>mettere in stage singoli hunk</b>, scartare, ignorare o risolvere conflitti.</li>"
            "<li>Le immagini mostrano l'anteprima prima/dopo.</li>"
            "<li>Commit con riepilogo, descrizione e <b>co-autori</b> "
            "(trailer <code>Co-authored-by:</code>); supporto ad amend e annulla commit.</li></ul>"
            "<h3>4. Scheda Cronologia</h3>"
            "<ul><li>Grafo dei branch a corsie colorate, ricerca, diff per commit "
            "con anteprima immagini e stato della firma.</li>"
            "<li>Menu contestuale: branch, tag, checkout, revert, cherry-pick, "
            "reset, apri su Gitea.</li></ul>"
            "<h3>5. Pull request e Issue</h3>"
            "<ul><li>PR: elenco, creazione, checkout locale, merge "
            "(merge/rebase/rebase-merge/squash), chiusura.</li>"
            "<li>Issue: elenco con etichette e assegnatari, creazione, "
            "commenti (con @menzioni dei collaboratori e reazioni emoji), "
            "assegnazione, chiusura/riapertura.</li>"
            "<li>Actions: run dei workflow CI/CD, esecuzione manuale "
            "(workflow_dispatch) e apertura nel browser.</li></ul>"
            "<h3>6. Repository → Strumenti</h3>"
            "<ul><li><b>Stash</b>: crea, applica, pop, elimina con anteprima.</li>"
            "<li><b>Submodule</b>: elenco, aggiunta, aggiornamento, sync, deinit.</li>"
            "<li><b>Git LFS</b>: inizializza, traccia pattern, pull, ambiente.</li>"
            "<li><b>Tag</b>: elenco, crea, elimina, push (singolo o tutti).</li>"
            "<li><b>Notifiche</b>: elenco Gitea, marcatura come lette, apri nel browser.</li>"
            "<li><b>Webhook</b>: server locale che aggiorna l'app a ogni push; "
            "<b>Contributori</b>: grafico dei commit per autore.</li>"
            "<li><b>Ctrl+F</b> nei diff: ricerca full-text con evidenziazione; "
            "controllo conflitti prima di ogni merge (git ≥ 2.38).</li></ul>"
            "<h3>7. Scorciatoie</h3>"
            "<p><code>Ctrl+1…5</code> schede · <code>F5</code> aggiorna · "
            "<code>Ctrl+P</code> push · <code>Ctrl+Shift+P</code> pull · "
            "<code>Ctrl+F</code> cerca nel diff · "
            "<code>Ctrl+B</code> branch · <code>Ctrl+R</code> nuova PR · "
            "<code>Ctrl+`</code> terminale · <code>F1</code> questa guida.</p>"
            "<h3>8. Menu Info</h3>"
            "<p>Guida, log dell'applicazione, controllo aggiornamenti da GitHub, "
            "Informazioni e Sponsor.</p>"
        ),
        "update_title": "Aggiornamenti",
        "update_no_release": "Nessuna release trovata su GitHub né sul server Gitea.",
        "update_available": (
            "È disponibile la versione {version} su {source} "
            "(installata: {current}).\nAprire la pagina delle release?"
        ),
        "update_latest": "Gitea Desktop è aggiornato (versione {version}).",
        "update_error": "Impossibile verificare gli aggiornamenti: {error}",
    },
    "en": {
        # Named keys for standalone modules
        "menu_about": "About",
        "menu_sponsor": "Sponsor",
        "close": "Close",
        "about_text": (
            "Gitea Desktop\n\n"
            "A GitHub Desktop–style Git client\n"
            "for self-hosted Gitea servers.\n\n"
            "Version: {version}\n"
            "Author: Nsfr750 (Tuxxle)\n"
            "License: GPLv3\n\n"
            "© Copyright 2024-2026 Nsfr750 - All rights reserved."
        ),
        "sponsor_text": (
            "If you find this project useful,\n"
            "you can support its development:\n\n"
            "PayPal: https://paypal.me/3dmega\n\n"
            "Monero:\n47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3L"
            "vFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
        ),
        "log_title": "Application log",
        "log_empty": "(empty log)",
        "log_not_found": "No log file found at:\n{path}",
        "reload": "Reload",
        "help_title": "Gitea Desktop Help",
        "help_text": (
            "<h2>Using Gitea Desktop</h2>"
            "<h3>1. Initial setup</h3>"
            "<p>In <i>File → Options</i> enter your Gitea server URL and an "
            "access token (create it in Gitea: <i>Settings → Applications → "
            "Generate token</i>), or use <b>Sign in with OAuth</b> with a "
            "registered OAuth app (redirect "
            "<code>http://127.0.0.1:8765/callback</code>). Here you also find "
            "Git identity, pull strategy, external editor, commit signing and "
            "language.</p>"
            "<h3>2. Repositories</h3>"
            "<ul><li><b>Clone</b> from your repository list or by pasting a URL.</li>"
            "<li><b>Add</b> an existing local folder.</li>"
            "<li><b>Create</b> a new repository with README, .gitignore and branch.</li>"
            "<li><b>Publish</b> to Gitea from the sync button or the Repository "
            "menu.</li></ul>"
            "<h3>3. Changes tab</h3>"
            "<ul><li>Tick files to stage; the context menu lets you <b>stage "
            "individual hunks</b>, discard, ignore or resolve conflicts.</li>"
            "<li>Images show a before/after preview.</li>"
            "<li>Commit with summary, description and <b>co-authors</b> "
            "(<code>Co-authored-by:</code> trailers); amend and undo supported.</li></ul>"
            "<h3>4. History tab</h3>"
            "<ul><li>Colored-lane branch graph, search, per-commit diff with "
            "image preview and signature status.</li>"
            "<li>Context menu: branch, tag, checkout, revert, cherry-pick, "
            "reset, open on Gitea.</li></ul>"
            "<h3>5. Pull requests and Issues</h3>"
            "<ul><li>PRs: list, create, local checkout, merge "
            "(merge/rebase/rebase-merge/squash), close.</li>"
            "<li>Issues: list with labels and assignees, create, comment "
            "(with collaborator @mentions and emoji reactions), assign, "
            "close/reopen.</li>"
            "<li>Actions: CI/CD workflow runs, manual dispatch "
            "(workflow_dispatch) and open in browser.</li></ul>"
            "<h3>6. Repository → Tools</h3>"
            "<ul><li><b>Stash</b>: create, apply, pop, drop with preview.</li>"
            "<li><b>Submodules</b>: list, add, update, sync, deinit.</li>"
            "<li><b>Git LFS</b>: init, track patterns, pull, env.</li>"
            "<li><b>Tags</b>: list, create, delete, push (single or all).</li>"
            "<li><b>Notifications</b>: Gitea list, mark as read, open in browser.</li>"
            "<li><b>Webhook</b>: local server refreshing the app on every push; "
            "<b>Contributors</b>: commits-per-author chart.</li>"
            "<li><b>Ctrl+F</b> in diffs: full-text search with highlighting; "
            "pre-merge conflict check (git ≥ 2.38).</li></ul>"
            "<h3>7. Shortcuts</h3>"
            "<p><code>Ctrl+1…5</code> tabs · <code>F5</code> refresh · "
            "<code>Ctrl+P</code> push · <code>Ctrl+Shift+P</code> pull · "
            "<code>Ctrl+F</code> search in diff · "
            "<code>Ctrl+B</code> branches · <code>Ctrl+R</code> new PR · "
            "<code>Ctrl+`</code> terminal · <code>F1</code> this help.</p>"
            "<h3>8. Info menu</h3>"
            "<p>Help, application log, update check from GitHub, About and "
            "Sponsor.</p>"
        ),
        "update_title": "Updates",
        "update_no_release": "No release found on GitHub or the Gitea server.",
        "update_available": (
            "Version {version} is available on {source} "
            "(installed: {current}).\nOpen the releases page?"
        ),
        "update_latest": "Gitea Desktop is up to date (version {version}).",
        "update_error": "Unable to check for updates: {error}",
        # --- Errors / generic -------------------------------------------
        "Git non trovato. Installa Git for Windows e riavvia l'app.":
            "Git not found. Install Git for Windows and restart the app.",
        "Server Gitea non configurato (File > Opzioni).":
            "Gitea server not configured (File > Options).",
        "Conferma": "Confirm",
        "Errore": "Error",
        "Errore: {e}": "Error: {e}",
        "Operazione in corso…": "Operation in progress…",
        "Caricamento…": "Loading…",
        # --- File status labels -----------------------------------------
        "Conflitto": "Conflict",
        "Nuovo": "New",
        "Eliminato": "Deleted",
        "Rinominato": "Renamed",
        "Aggiunto": "Added",
        "Modificato": "Modified",
        # --- Options dialog ---------------------------------------------
        "Opzioni": "Options",
        "Ignora errori certificato SSL (certificati self-signed)":
            "Ignore SSL certificate errors (self-signed certificates)",
        "Merge": "Merge",
        "Rebase": "Rebase",
        "Solo fast-forward": "Fast-forward only",
        "URL server Gitea:": "Gitea server URL:",
        "Token di accesso:": "Access token:",
        "Nome autore Git:": "Git author name:",
        "Email autore Git:": "Git author email:",
        "Branch predefinito:": "Default branch:",
        "Strategia pull:": "Pull strategy:",
        "Editor esterno:": "External editor:",
        "Lingua:": "Language:",
        "Crea un token in Gitea: <i>Impostazioni → Applicazioni → Genera token</i> "
        "(permessi: repository e organization in lettura/scrittura).":
            "Create a token in Gitea: <i>Settings → Applications → Generate token</i> "
            "(read/write repository and organization scopes).",
        "Verifica connessione": "Test connection",
        "Apri pagina token": "Open token page",
        "Salva": "Save",
        "Annulla": "Cancel",
        "Connessione…": "Connecting…",
        "✔ Connesso come {login} ({email})": "✔ Connected as {login} ({email})",
        "✘ {e}": "✘ {e}",
        "Riavvia l'applicazione per applicare la nuova lingua.":
            "Restart the application to apply the new language.",
        # --- Clone dialog -------------------------------------------------
        "Clona repository": "Clone repository",
        "Filtra i repository del server…": "Filter server repositories…",
        "Caricamento repository da Gitea…": "Loading repositories from Gitea…",
        "https://server/utente/repo.git oppure git@server:utente/repo.git":
            "https://server/user/repo.git or git@server:user/repo.git",
        "Sfoglia…": "Browse…",
        "Percorso locale:": "Local path:",
        "Clona": "Clone",
        "{n} repository disponibili": "{n} repositories available",
        "Server non configurato: usa la scheda URL o configura File > Opzioni.":
            "Server not configured: use the URL tab or configure File > Options.",
        "Cartella di destinazione": "Destination folder",
        "Cartella": "Folder",
        # --- New repo dialog ----------------------------------------------
        "Crea nuovo repository locale": "Create new local repository",
        "Inizializza con un README": "Initialize with a README",
        ".gitignore:": ".gitignore:",
        "Branch iniziale:": "Initial branch:",
        "Nome:": "Name:",
        "Descrizione:": "Description:",
        "Descrizione": "Description",
        "Percorso:": "Path:",
        "Crea": "Create",
        "Nessuno": "None",
        "Inserisci un nome.": "Enter a name.",
        # --- Publish dialog -------------------------------------------------
        "Pubblica repository su Gitea": "Publish repository to Gitea",
        "Mantieni privato": "Keep private",
        "Proprietario:": "Owner:",
        "Pubblica": "Publish",
        # --- Branch dialogs -------------------------------------------------
        "Branch": "Branch",
        "Filtra branch…": "Filter branches…",
        "Cambia branch": "Switch branch",
        "Nuovo…": "New…",
        "Unisci nel corrente": "Merge into current",
        "Rinomina…": "Rename…",
        "Elimina": "Delete",
        "Branch locali": "Local branches",
        "Branch remoti": "Remote branches",
        "Seleziona un branch dall'elenco.": "Select a branch from the list.",
        "Crea nuovo branch": "Create new branch",
        "Posizione corrente (HEAD)": "Current position (HEAD)",
        "Passa al nuovo branch": "Switch to the new branch",
        "Basato su:": "Based on:",
        "Rinomina branch": "Rename branch",
        "Nuovo nome:": "New name:",
        # --- Pull request dialog --------------------------------------------
        "Nuova pull request": "New pull request",
        "Da (head):": "From (head):",
        "Verso (base):": "Into (base):",
        "Titolo:": "Title:",
        "Crea pull request": "Create pull request",
        # --- Stash dialog ---------------------------------------------------
        "Stash": "Stash",
        "Nuovo stash…": "New stash…",
        "Nuovo stash": "New stash",
        "Applica": "Apply",
        "Pop": "Pop",
        "Chiudi": "Close",
        "Messaggio (opzionale):": "Message (optional):",
        "Stash da Gitea Desktop": "Stash from Gitea Desktop",
        # --- Repo settings dialog ---------------------------------------------
        "Impostazioni repository — {name}": "Repository settings — {name}",
        "URL remote (origin):": "Remote URL (origin):",
        "Nome autore (solo qui):": "Author name (here only):",
        "Email autore (solo qui):": "Author email (here only):",
        "Generale": "General",
        # --- Main window / welcome -------------------------------------------
        "Repository": "Repository",
        "Filtra repository…": "Filter repositories…",
        "＋ Aggiungi": "＋ Add",
        "Clona repository…": "Clone repository…",
        "Aggiungi repository locale…": "Add local repository…",
        "Crea nuovo repository…": "Create new repository…",
        "Principale": "Main",
        "  Nessun repository  ": "  No repository  ",
        "Apri su Gitea": "Open on Gitea",
        "Fetch": "Fetch",
        "Clona un repository dal tuo server Gitea, "
        "aggiungine uno locale o creane uno nuovo.":
            "Clone a repository from your Gitea server, "
            "add a local one or create a new one.",
        "Clona un repository da Gitea…": "Clone a repository from Gitea…",
        "Aggiungi un repository locale…": "Add a local repository…",
        "Crea un nuovo repository…": "Create a new repository…",
        "Configura server Gitea…": "Configure Gitea server…",
        "Modifiche": "Changes",
        "Cronologia": "History",
        "Pull request": "Pull requests",
        # --- Changes tab ------------------------------------------------------
        "Continua": "Continue",
        "Interrompi": "Abort",
        "0 file modificati": "0 changed files",
        "{n} file modificati": "{n} changed files",
        "1 file modificato": "1 changed file",
        "Riepilogo (obbligatorio)": "Summary (required)",
        "Modifica l'ultimo commit (amend)": "Amend last commit",
        "Commit": "Commit",
        "Annulla commit": "Undo commit",
        "Annulla l'ultimo commit (reset --soft)": "Undo the last commit (reset --soft)",
        "Ignora differenze di spazi": "Ignore whitespace differences",
        "Merge in corso. Risolvi i conflitti, poi premi Continua.":
            "Merge in progress. Resolve conflicts, then press Continue.",
        "Rebase in corso. Risolvi i conflitti, poi premi Continua.":
            "Rebase in progress. Resolve conflicts, then press Continue.",
        "Cherry-pick in corso. Risolvi i conflitti, poi premi Continua.":
            "Cherry-pick in progress. Resolve conflicts, then press Continue.",
        "Revert in corso. Risolvi i conflitti, poi premi Continua.":
            "Revert in progress. Resolve conflicts, then press Continue.",
        "Modifica ultimo commit su {br}": "Amend last commit on {br}",
        "Commit su {br}": "Commit on {br}",
        "Impossibile leggere il file: {ex}": "Cannot read file: {ex}",
        "(file binario)": "(binary file)",
        "@@ nuovo file: {p} (+{n}) @@\n": "@@ new file: {p} (+{n}) @@\n",
        "(nessuna differenza testuale)": "(no textual differences)",
        "Scarta modifiche ({n})…": "Discard changes ({n})…",
        "Ignora file (.gitignore)": "Ignore file (.gitignore)",
        "Ignora tutti i file *{ext}": "Ignore all *{ext} files",
        "Risolvi: usa la nostra versione": "Resolve: use our version",
        "Risolvi: usa la loro versione": "Resolve: use their version",
        "Segna come risolto": "Mark as resolved",
        "Mostra in Esplora risorse": "Show in Explorer",
        "Apri con l'applicazione predefinita": "Open with default application",
        "Apri nell'editor esterno": "Open in external editor",
        "Copia percorso": "Copy path",
        "Scartare definitivamente le modifiche a questi file?\n\n{names}":
            "Permanently discard changes to these files?\n\n{names}",
        "\n\nSe l'errore riguarda l'identità, imposta nome ed email in File > Opzioni.":
            "\n\nIf the error is about identity, set name and email in File > Options.",
        "Interrompere l'operazione di {st} in corso?": "Abort the ongoing {st} operation?",
        # --- Header / sync ----------------------------------------------------
        "Nessun commit": "No commits",
        "Pubblica repository": "Publish repository",
        "Pubblica branch": "Publish branch",
        "Pull {remote}  ↓{n}": "Pull {remote}  ↓{n}",
        "Push {remote}  ↑{n}": "Push {remote}  ↑{n}",
        "Fetch {remote}": "Fetch {remote}",
        "Ultimo commit: {last}": "Last commit: {last}",
        "Fetch…": "Fetch…",
        "Pull…": "Pull…",
        "Push…": "Push…",
        "Pubblicazione branch…": "Publishing branch…",
        "Push dei tag…": "Pushing tags…",
        "Creazione e pubblicazione su Gitea…": "Creating and publishing on Gitea…",
        "Server Gitea o token non configurati. Aprire le opzioni?":
            "Gitea server or token not configured. Open options?",
        # --- Repository actions -------------------------------------------------
        "Seleziona la cartella del repository": "Select the repository folder",
        "La cartella non è un repository Git. Inizializzarlo?":
            "The folder is not a Git repository. Initialize it?",
        "Repository creato ma commit iniziale non riuscito:":
            "Repository created but initial commit failed:",
        "Imposta nome ed email in File > Opzioni.":
            "Set name and email in File > Options.",
        "Seleziona un repository o inserisci un URL.":
            "Select a repository or enter a URL.",
        "Clonazione di {url}…": "Cloning {url}…",
        "Il percorso non esiste più:\n{path}\nRimuoverlo dalla lista?":
            "The path no longer exists:\n{path}\nRemove it from the list?",
        "Rimuovi dalla lista": "Remove from list",
        # --- Branch actions -----------------------------------------------------
        "Ci sono modifiche locali che impediscono il cambio di branch.\n"
        "Metterle in stash e continuare?":
            "Local changes prevent switching branches.\n"
            "Stash them and continue?",
        "Auto-stash prima di passare a {name}": "Auto-stash before switching to {name}",
        "Modifiche salvate in stash (Repository > Stash).":
            "Changes saved to stash (Repository > Stash).",
        "Fare il rebase di '{cur}' su '{full}'?": "Rebase '{cur}' onto '{full}'?",
        "Non puoi rinominare un branch remoto da qui.":
            "You cannot rename a remote branch from here.",
        "Eliminare il branch '{name}' dal remoto '{rem}'?":
            "Delete branch '{name}' from remote '{rem}'?",
        "Eliminazione branch remoto…": "Deleting remote branch…",
        "Non puoi eliminare il branch corrente.": "You cannot delete the current branch.",
        "Eliminare il branch locale '{name}'?": "Delete local branch '{name}'?",
        "Il branch non è completamente unito. Eliminare comunque?":
            "The branch is not fully merged. Delete anyway?",
        "Unire '{full}' in '{cur}'?": "Merge '{full}' into '{cur}'?",
        "Merge completato": "Merge completed",
        "Merge non completato (probabili conflitti):\n\n":
            "Merge not completed (likely conflicts):\n\n",
        "Unisci": "Merge",
        "Unisci in '{cur}' il branch:": "Merge into '{cur}' the branch:",
        # --- History tab ----------------------------------------------------------
        "Cerca nei commit…": "Search commits…",
        "Tutti i branch": "All branches",
        "Messaggio": "Message",
        "Autore": "Author",
        "Data": "Date",
        "Riferimenti": "Refs",
        "(tutti i file)": "(all files)",
        "Autore: %an <%ae>%nData:   %ad%n%n%B":
            "Author: %an <%ae>%nDate:   %ad%n%n%B",
        "Copia SHA": "Copy SHA",
        "Crea branch da qui…": "Create branch here…",
        "Crea tag…": "Create tag…",
        "Checkout (detached)": "Checkout (detached)",
        "Revert di questo commit": "Revert this commit",
        "Cherry-pick nel branch corrente": "Cherry-pick to current branch",
        "Reset del branch corrente qui": "Reset current branch here",
        "Soft (mantiene indice e file)": "Soft (keeps index and files)",
        "Mixed (mantiene i file)": "Mixed (keeps files)",
        "Hard (PERDE le modifiche)": "Hard (DISCARDS changes)",
        "Apri commit su Gitea": "Open commit on Gitea",
        "Il reset hard elimina le modifiche non committate. Continuare?":
            "Hard reset discards uncommitted changes. Continue?",
        "Nuovo branch": "New branch",
        "Nome del branch:": "Branch name:",
        "Nuovo tag": "New tag",
        "Nome del tag:": "Tag name:",
        # --- Pull request tab -------------------------------------------------------
        "Aperte": "Open",
        "Chiuse": "Closed",
        "Tutte": "All",
        "Stato:": "State:",
        "Aggiorna": "Refresh",
        "Nuova pull request…": "New pull request…",
        "Apri nel browser": "Open in browser",
        "Checkout locale": "Local checkout",
        "Unisci (merge)": "Merge",
        "Chiudi PR": "Close PR",
        "Titolo": "Title",
        "Stato": "State",
        "Creata": "Created",
        "Il repository non ha un remote Gitea.": "The repository has no Gitea remote.",
        "Configura server e token in File > Opzioni.":
            "Configure server and token in File > Options.",
        "unita": "merged",
        "{n} pull request": "{n} pull requests",
        "(nessuna descrizione)": "(no description)",
        "Seleziona una pull request.": "Select a pull request.",
        "Checkout PR #{n}…": "Checking out PR #{n}…",
        "Unisci PR": "Merge PR",
        "Metodo per la PR #{n}:": "Method for PR #{n}:",
        "Merge della PR…": "Merging PR…",
        "Chiudere la PR #{n}?": "Close PR #{n}?",
        "Chiusura PR…": "Closing PR…",
        "Serve un repository con remote Gitea.":
            "A repository with a Gitea remote is required.",
        "Pubblica prima il branch corrente (pulsante Pubblica branch).":
            "Publish the current branch first (Publish branch button).",
        "PR #{n} creata. Aprirla nel browser?": "PR #{n} created. Open it in the browser?",
        "Creazione pull request…": "Creating pull request…",
        # --- Menus ------------------------------------------------------------------
        "&File": "&File",
        "&Visualizza": "&View",
        "&Repository": "&Repository",
        "&Branch": "&Branch",
        "Nuovo repository…": "New repository…",
        "Opzioni…": "Options…",
        "Esci": "Exit",
        "Pull": "Pull",
        "Push": "Push",
        "Push dei tag": "Push tags",
        "Stash…": "Stash…",
        "Scarta tutte le modifiche…": "Discard all changes…",
        "Apri nel terminale": "Open in terminal",
        "Impostazioni repository…": "Repository settings…",
        "Elenco branch…": "Branch list…",
        "Nuovo branch…": "New branch…",
        "Unisci in questo branch…": "Merge into this branch…",
        "Crea pull request…": "Create pull request…",
        "Informazioni": "About",
        "Controlla aggiornamenti": "Check for updates",
        "Controllo aggiornamenti…": "Checking for updates…",
        "Guida": "Help",
        "Visualizza log": "View log",
        "Assegnati": "Assignees",
        "Commenta…": "Comment…",
        "Assegna…": "Assign…",
        "Nuovo commento": "New comment",
        "Testo del commento:": "Comment text:",
        "Invio commento…": "Sending comment…",
        "Assegna issue": "Assign issue",
        "Login degli assegnatari (virgola, vuoto = nessuno):":
            "Assignee logins (comma separated, empty = none):",
        "Firma i commit (GPG/SSH)": "Sign commits (GPG/SSH)",
        "ID chiave GPG o percorso chiave SSH (vuoto = predefinita)":
            "GPG key ID or SSH key path (empty = default)",
        "Chiave di firma:": "Signing key:",
        "Firma: {s}{signer}": "Signature: {s}{signer}",
        "valida": "valid",
        "non valida": "invalid",
        "valida (validità sconosciuta)": "valid (unknown validity)",
        "scaduta": "expired",
        "chiave scaduta": "key expired",
        "chiave revocata": "key revoked",
        "non verificabile": "cannot verify",
        "Git LFS non è installato. Installalo e riavvia l'app.":
            "Git LFS is not installed. Install it and restart the app.",
        "Pattern tracciati (.gitattributes):": "Tracked patterns (.gitattributes):",
        "File LFS:": "LFS files:",
        "Inizializza LFS": "Initialize LFS",
        "Traccia pattern…": "Track pattern…",
        "Pull LFS": "LFS pull",
        "Ambiente": "Environment",
        "(nessun pattern)": "(no patterns)",
        "(nessun file LFS)": "(no LFS files)",
        "Traccia pattern": "Track pattern",
        "Pattern da tracciare (es. *.psd):": "Pattern to track (e.g. *.psd):",
        "Ambiente Git LFS": "Git LFS environment",
        # --- Issue reactions/comments, commit diff, Actions --------------------
        "Nuovo commento": "New comment",
        "Testo del commento…": "Comment text…",
        "Inserisci menzione": "Insert mention",
        "Invia": "Send",
        "Reazione…": "Reaction…",
        "Aggiungi reazione": "Add reaction",
        "Su:": "On:",
        "Reazione:": "Reaction:",
        "Issue #{n}": "Issue #{n}",
        "Commento {n} — {p}": "Comment {n} — {p}",
        "Reazioni: {r}": "Reactions: {r}",
        "Invio reazione…": "Sending reaction…",
        "Diff tra i due commit": "Diff between the two commits",
        "Diff {a}..{b}": "Diff {a}..{b}",
        "Aggiornato": "Updated",
        "Workflow": "Workflow",
        "Evento": "Event",
        "Esegui workflow…": "Run workflow…",
        "Esegui workflow": "Run workflow",
        "Workflow:": "Workflow:",
        "Branch/ref:": "Branch/ref:",
        "Avvio workflow…": "Starting workflow…",
        "{n} run": "{n} runs",
        "Actions non disponibili: {e}": "Actions not available: {e}",
        "Nessun workflow trovato (o Actions non abilitate).":
            "No workflow found (or Actions not enabled).",
        # --- Hunks / images / graph / issues / submodules / OAuth ------------
        "Stage hunk — {path}": "Stage hunks — {path}",
        "{n} hunk da mettere in stage": "{n} hunks to stage",
        "Hunk {n}": "Hunk {n}",
        "Seleziona tutti": "Select all",
        "Deseleziona tutti": "Deselect all",
        "Stage hunk selezionati": "Stage selected hunks",
        "Seleziona almeno un hunk.": "Select at least one hunk.",
        "Stage hunk…": "Stage hunks…",
        "Prima": "Before",
        "Dopo": "After",
        "(nessuna immagine)": "(no image)",
        "(formato non supportato)": "(unsupported format)",
        "Grafo": "Graph",
        "Issue": "Issues",
        "Etichette": "Labels",
        "Nuova issue": "New issue",
        "Nuova issue…": "New issue…",
        "Crea issue": "Create issue",
        "Chiudi/Riapri": "Close/Reopen",
        "Seleziona una issue.": "Select an issue.",
        "{n} issue": "{n} issues",
        "Aggiornamento issue…": "Updating issue…",
        "Creazione issue…": "Creating issue…",
        "Submodule": "Submodules",
        "Submodule…": "Submodules…",
        "Aggiorna tutti": "Update all",
        "Aggiungi…": "Add…",
        "Sincronizza": "Sync",
        "Apri cartella": "Open folder",
        "Deinizializza": "Deinitialize",
        "(nessun submodule)": "(no submodules)",
        "Aggiungi submodule": "Add submodule",
        "URL del repository:": "Repository URL:",
        "Percorso locale (vuoto = nome del repo):":
            "Local path (empty = repo name):",
        "Deinizializzare il submodule '{p}'?":
            "Deinitialize submodule '{p}'?",
        "Co-autori: Nome <email>, separati da virgola":
            "Co-authors: Name <email>, comma separated",
        "Accedi con OAuth": "Sign in with OAuth",
        "OAuth client ID:": "OAuth client ID:",
        "Client ID dell'app OAuth (opzionale)":
            "OAuth app client ID (optional)",
        "Attesa login nel browser…": "Waiting for browser login…",
        "Porta 8765 occupata: {e}": "Port 8765 in use: {e}",
        "Timeout login OAuth": "OAuth login timed out",
        "✔ Token OAuth ottenuto": "✔ OAuth token obtained",
        ("Configura URL server e OAuth client ID per il login OAuth.\n"
         "Registra un'app OAuth in Gitea con redirect "
         "http://127.0.0.1:8765/callback"):
            ("Configure the server URL and OAuth client ID for OAuth login.\n"
             "Register an OAuth app in Gitea with redirect "
             "http://127.0.0.1:8765/callback"),
        # Diff search bar
        "Cerca nel diff…": "Search in diff…",
        "Trova:": "Find:",
        "Precedente": "Previous",
        "Successivo": "Next",
        # Notifications
        "Notifiche Gitea": "Gitea notifications",
        "Notifiche…": "Notifications…",
        "Tipo": "Type",
        "Aggiornata": "Updated",
        "Segna come letta": "Mark as read",
        "Segna tutte come lette": "Mark all as read",
        "{n} notifiche, {u} non lette": "{n} notifications, {u} unread",
        # Contributors
        "Contributori…": "Contributors…",
        "Contributi per autore": "Contributions per author",
        "(nessun dato)": "(no data)",
        "{a} autori, {n} commit totali": "{a} authors, {n} total commits",
        # Tags
        "Tag…": "Tags…",
        "Gestione tag": "Tag management",
        "Gestisci tag…": "Manage tags…",
        "Tag": "Tag",
        "Nuovo tag…": "New tag…",
        "Messaggio (vuoto = tag leggero):": "Message (empty = lightweight tag):",
        "Eliminare il tag locale '{name}'?": "Delete local tag '{name}'?",
        "Eliminare anche il tag '{name}' dal remoto '{rem}'?":
            "Also delete tag '{name}' from remote '{rem}'?",
        "Eliminazione tag remoto…": "Deleting remote tag…",
        "Push tag": "Push tag",
        "Push del tag…": "Pushing tag…",
        "Push di tutti i tag": "Push all tags",
        # Webhook
        "Webhook…": "Webhook…",
        "Webhook Gitea": "Gitea webhook",
        "Porta:": "Port:",
        "Segreto (opz.):": "Secret (opt.):",
        ("Configura in Gitea (repo → Impostazioni → Webhook → Gitea) "
         "l'URL:"):
            ("Configure this URL in Gitea "
             "(repo → Settings → Webhooks → Gitea):"),
        "Stato: {s}": "Status: {s}",
        "in ascolto": "listening",
        "fermo": "stopped",
        "Avvia": "Start",
        "Ferma": "Stop",
        "Eventi ricevuti:": "Received events:",
        "Crea webhook sul repo…": "Create webhook on repo…",
        "Registra il webhook su Gitea via API": "Register the webhook on Gitea via API",
        "Webhook creato su Gitea.": "Webhook created on Gitea.",
        "Porta {p} non disponibile: {e}": "Port {p} unavailable: {e}",
        "Rifiutato: firma non valida": "Rejected: invalid signature",
        "{t} push su {r} {ref}": "{t} push on {r} {ref}",
        # Merge dry-run
        ("Il merge di '{full}' in '{cur}' produrrà conflitti in "
         "{n} file:\n\n{files}\n\nContinuare comunque?"):
            ("Merging '{full}' into '{cur}' will produce conflicts in "
             "{n} files:\n\n{files}\n\nContinue anyway?"),
    },
}
