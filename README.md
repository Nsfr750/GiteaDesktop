# 🗂️ Gitea Desktop

A GitHub Desktop–style Git client for self-hosted **Gitea** servers. Single-file PySide6 application that covers the everyday Git workflow — clone, commit, branch, merge, stash — plus native Gitea integration for repositories and pull requests.

**Current Version:**
[![GitHub release](https://img.shields.io/badge/release-v1.1.0-green)](https://github.com/Nsfr750/GiteaDesktop)
[![Python Versions](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12%20|%203.13-blue)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-PySide6-blue)](https://pypi.org/project/PySide6/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Donate](https://img.shields.io/badge/Donate-PayPal-green.svg)](https://paypal.me/3dmega)

> **Note:** the UI is available in **Italian** and **English** — switch in *File → Opzioni → Lingua* (applied immediately). Dark theme only.

![Gitea Desktop — Changes tab](docs/screenshot.png)

## ✨ Features

### 📦 Repository Management

- **Clone from Gitea** — browse and filter all your server repositories and clone with one click, or paste any Git URL (HTTP/SSH)
- **Add local repository** — register an existing folder (optionally `git init` if it isn't a repo yet)
- **Create new repository** — with README, `.gitignore` templates (Python, Node, Visual Studio, Java) and custom initial branch
- **Publish to Gitea** — create the remote repo via API on your user or an organization, set `origin` and push in one step
- Repository sidebar with filter, context menu (show in Explorer, copy path, remove)

### 📝 Changes & Commit

- File list with colored status badges (modified, added, deleted, renamed, conflicted)
- Side-by-side diff viewer with syntax highlighting and "ignore whitespace" toggle
- Selective staging via per-file checkboxes **and per-hunk staging** — pick individual diff hunks to stage (`git apply --cached`)
- **Image diff preview** — before/after view for changed images
- Commit with summary + description, **co-authors** (`Co-authored-by:` trailers), **amend** last commit, **undo** last commit (soft reset)
- Discard changes per file or globally, add files/extensions to `.gitignore` from context menu
- Guided conflict resolution: use *ours*, use *theirs*, or mark as resolved

### 🌿 Branches

- Branch manager dialog with local/remote sections and filter
- Checkout (with auto-stash when local changes block the switch), create, merge, rebase, rename, delete — local and remote
- Merge/rebase/cherry-pick/revert in-progress banner with **Continue** / **Abort**

### 📜 History

- Commit log for current branch or all branches, with search filter
- **Branch graph** in the first column — colored lanes, nodes and merge edges
- Per-commit file list and diff preview, merge-aware (`--first-parent -m`), with image preview
- **Diff between two commits** — Ctrl+click to select two commits (or the context menu)
- Context menu: copy SHA, create branch/tag, detached checkout, revert, cherry-pick, reset (soft/mixed/hard), open commit on Gitea
- Commit signature status (GPG/SSH) in the commit details

### 🔀 Pull Requests (Gitea API)

- List open/closed/all PRs with author, branches and creation date
- Create a PR from the current branch
- Checkout a PR locally (`pull/N/head` → `pr-N` branch)
- Merge with `merge`, `rebase`, `rebase-merge` or `squash`; close PRs
- Open any PR or the repo in the browser

### 🐛 Issues (Gitea API)

- List open/closed/all issues with labels, author, assignees and creation date
- Create issues, open in browser, **comment** (with collaborator @mentions), **assign**, close/reopen
- **Emoji reactions** on issues and comments (👍 👎 😄 🎉 😕 ❤️ 🚀 👀)

### ⚙️ Actions (CI/CD)

- List workflow runs (title, workflow, branch, event, status)
- Manual `workflow_dispatch` run with ref picker, open runs in the browser

### 🔔 Notifications & Webhooks

- **Notifications** (`Repository → Notifications…`): list unread/read, open in browser, mark one or all as read
- **Webhook listener** (`Repository → Webhook…`): local HTTP server that refreshes the app on push events; optional HMAC secret (`X-Gitea-Signature`); register the webhook on the repo via API

### 🏷️ Tags & Contributors

- **Tag manager** (`Repository → Tags…` or the History context menu): list, create annotated/lightweight tags, delete locally and remotely, push one or all
- **Contributors chart** (`Repository → Contributors…`): horizontal bar chart of commits per author (`git shortlog -sne --all`)

### 🔎 Search & merge safety

- **Full-text diff search** — Ctrl+F in any diff panel (Changes, History, Stash, hunk staging) highlights all matches with next/previous navigation
- **Pre-merge conflict check** — `git merge-tree --write-tree` dry-run (git ≥ 2.38) lists conflicting files before you merge

### 📂 Submodules & LFS

- Submodule manager (`Repository → Submodules…`): status list, add, recursive update, sync, open folder, deinitialize
- Git LFS manager (`Repository → Git LFS…`): tracked patterns, LFS file list, init, track, pull, env info

### 🗃️ Stash

- Create, apply, pop and drop stash entries with live diff preview

### 🔄 Sync

- Smart sync button: **Fetch / Pull ↓ / Push ↑ / Publish branch / Publish repo** based on ahead-behind status
- Pull strategy configurable: merge, rebase or fast-forward only
- Push tags support
- Auto-refresh every 4 seconds, auto-fetch every 5 minutes

### ⚙️ Settings

- Gitea server URL + access token, with **Test connection** and quick link to the token page
- **OAuth login** — authorization-code flow against `/login/oauth` with a localhost redirect (register an OAuth app in Gitea with redirect `http://127.0.0.1:8765/callback`)
- Token stored in the system keyring (Windows Credential Manager) when `keyring` is installed
- Option to ignore SSL errors (self-signed certificates)
- Global Git author name/email, default branch, external editor command
- **Commit signing** — GPG/SSH via `commit.gpgsign`, optional signing key
- Dark theme; UI language selectable between Italian and English, applied without restart
- Rotating application log (`logs/gitea_desktop.log`) with built-in viewer (`Info → View log`)
- Help dialog (`F1`) with usage instructions
- **Update check** — compares the installed version with the latest GitHub release (`Info → Check for updates`)
- **Info menu** with About and Sponsor dialogs

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| -------- | ------ |
| `Ctrl+N` | New repository |
| `Ctrl+O` | Add local repository |
| `Ctrl+Shift+O` | Clone repository |
| `Ctrl+,` | Options |
| `Ctrl+Q` | Quit |
| `Ctrl+1` … `Ctrl+5` | Changes / History / Pull requests / Issues / Actions tabs |
| `F5` | Refresh |
| `Ctrl+Shift+T` | Fetch |
| `Ctrl+Shift+P` | Pull |
| `Ctrl+P` | Push |
| `Ctrl+B` | Branch list |
| `Ctrl+Shift+N` | New branch |
| `Ctrl+Shift+M` | Merge into current branch |
| `Ctrl+R` | Create pull request |
| `Ctrl+F` | Search in diff |
| `Ctrl+Shift+F` | Show in Explorer |
| ``Ctrl+` `` | Open terminal |
| `Ctrl+Shift+A` | Open in external editor |
| `F1` | Help |

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Git** installed and available in `PATH`
- A **Gitea** server (self-hosted or public instance) — optional for purely local work

### Installation

```bash
python -m pip install -r requirements.txt
```

### Run

```bash
python main.py
```

### First Run

1. Open **File → Opzioni** (`Ctrl+,`)
2. Enter your Gitea server URL (e.g. `https://gitea.example.com`)
3. Paste an access token — create one in Gitea under *Settings → Applications → Generate Token* with `repository` and `organization` read/write scopes
4. Click **Verifica connessione**, then **Salva**

## 📁 Project Structure

- `main.py` — application (Git layer, Gitea API client, workers, dialogs, main window)
- `about.py` / `sponsor.py` / `help.py` — Info menu dialogs (About, Sponsor with Monero QR, Help)
- `update.py` — update checker against GitHub releases
- `logger.py` / `view_log.py` — rotating log (`logs/`) and its viewer
- `version.py` — version information (Semantic Versioning)
- `lang/` — language system (`language_manager.py`, `translations.py`)
- `assets/` — application icons (`gitea.png`, `gitea.ico`)
- `docs/` — documentation (`STRUCT.md`, `screenshot.png`)
- `tests/` — pytest suite (non-GUI components)
- `INST/` — build scripts (`compile.py` Nuitka build, `clean_pycache.py`)

## 🔧 Building from Source

To create a standalone executable with **Nuitka**:

```bash
pip install -r INST/requirements-build.txt
python INST/compile.py              # folder build → dist/GiteaDesktop/ + zip (recommended)
python INST/compile.py --onefile    # single exe — AV heuristics may flag it
python INST/compile.py --linux      # Linux binary via Docker
python INST/compile.py --sign       # build + Authenticode signature
python INST/compile.py --installer  # build + NSIS setup (dist/…-Setup.exe)
```

The default build produces `dist/GiteaDesktop/` (standalone folder) and
`dist/GiteaDesktop-<version>-win64.zip`. The folder build is preferred:
single-file executables embed a self-extracting bootstrap that antivirus
heuristics often flag (e.g. `Generic.PyInject`). On Windows the build
uses MSVC when available — its output is flagged less than MinGW — and
signing the binaries (`--sign`) reduces the false-positive rate further.

### Signing the executable

`INST/sign.py` signs `dist/GiteaDesktop.exe` with `signtool` (Windows SDK),
SHA-256 + RFC3161 timestamp. The default certificate is
`X:\Certificati\tuxxle.pfx`; the password comes from the `SIGN_PASSWORD`
environment variable or is asked interactively:

```bash
python INST/sign.py                    # sign with the default PFX
python INST/sign.py --verify-only      # verify an existing signature
python INST/sign.py --thumbprint AB12… # use a cert from the Windows store
```

## 📜 License

This project is licensed under the **GPLv3** License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 🐛 Support

For support, please open an issue on GitHub or contact me: [Nsfr750](mailto:nsfr750@yandex.com)

Security reports: [info@tuxxle.org](mailto:info@tuxxle.org)

## 💰 Donate

If you find this project useful, consider supporting its development:

- **PayPal**: [https://paypal.me/3dmega](https://paypal.me/3dmega)
- **Monero**: `47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3LvFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF`

## 🔗 Links

- [GitHub](https://github.com/Nsfr750)
- [Tuxxle.org](https://www.tuxxle.org)

---

© Copyright 2024-2026 Nsfr750 - All rights reserved.
