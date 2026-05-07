# Dotfiles Manager

> **One tool to track, symlink, sync, and restore your dotfiles across every machine.**  
> Built with Python. No YAML config files. No bloat. Just works.

[![CI](https://github.com/letsconfuse/dotfiles-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/letsconfuse/dotfiles-manager/actions)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

```
 ██████╗  ██████╗ ████████╗███████╗██╗██╗     ███████╗███████╗
 ██╔══██╗██╔═══██╗╚══██╔══╝██╔════╝██║██║     ██╔════╝██╔════╝
 ██║  ██║██║   ██║   ██║   █████╗  ██║██║     █████╗  ███████╗
 ██║  ██║██║   ██║   ██║   ██╔══╝  ██║██║     ██╔══╝  ╚════██║
 ██████╔╝╚██████╔╝   ██║   ██║     ██║███████╗███████╗███████║
 ╚═════╝  ╚═════╝    ╚═╝   ╚═╝     ╚═╝╚══════╝╚══════╝╚══════╝
```

---

## Why?

Setting up a new machine is painful. Existing dotfile managers (GNU Stow, Chezmoi, Yadm) are either too simple or require learning a new tool. This one is:

- **Python-native** — readable, hackable, no DSL to learn
- **Symlink-based** — your files live in `~/.dotfiles`, symlinks point from `~/`
- **Git-backed** — one command to push to GitHub, one command to restore on a new machine
- **Conflict-safe** — detects conflicts before overwriting anything, auto-backs up originals
- **Zero config** — works out of the box, no YAML required

---

## Install

### One-line (recommended)

```bash
curl -fsSL https://raw.githubusercontent.com/letsconfuse/dotfiles-manager/main/install.sh | bash
```

### Manual

```bash
git clone https://github.com/letsconfuse/dotfiles-manager ~/.local/dotfiles-manager
pip install --user -e ~/.local/dotfiles-manager
```

> Requires Python 3.8+ and Git.

---

## Quick Start

```bash
# 1. Initialize your dotfiles repo (links to your GitHub)
dotfiles init --remote https://github.com/YOUR_USERNAME/dotfiles.git

# 2. Scan your HOME for common dotfiles
dotfiles detect

# 3. Add dotfiles — moves them into ~/.dotfiles and symlinks back
dotfiles add .bashrc
dotfiles add .vimrc
dotfiles add .config/nvim

# 4. Check status
dotfiles status

# 5. Push to GitHub
dotfiles sync -m "initial dotfiles"
```

**On a new machine:**
```bash
# Pull your dotfiles and link everything in one shot
git clone https://github.com/YOUR_USERNAME/dotfiles.git ~/.dotfiles
dotfiles link --all
```

---

## Commands

| Command | Description |
|---|---|
| `dotfiles init` | Create `~/.dotfiles` repo and optionally set a GitHub remote |
| `dotfiles detect` | Scan HOME for 30+ common dotfiles and show what was found |
| `dotfiles add <file>` | Move a dotfile into the repo, create a symlink back |
| `dotfiles link <file>` | Create a symlink for a repo file in HOME |
| `dotfiles link --all` | Link all files currently in the repo |
| `dotfiles link --force` | Overwrite existing files (backs up originals first) |
| `dotfiles unlink <file>` | Remove a symlink, keep the repo file |
| `dotfiles status` | Show all tracked dotfiles and their state |
| `dotfiles sync` | `git add -A && git commit && git push` |
| `dotfiles sync -m "msg"` | Sync with a custom commit message |
| `dotfiles pull` | Pull latest from GitHub |
| `dotfiles backups` | List all auto-backed-up files |

---

## How It Works

```
~/.bashrc  ──symlink──►  ~/.dotfiles/.bashrc  ──git──►  github.com/you/dotfiles
~/.vimrc   ──symlink──►  ~/.dotfiles/.vimrc
~/.config/ ──symlink──►  ~/.dotfiles/.config/
```

When you `dotfiles add .bashrc`:
1. `.bashrc` is **moved** from `~/` to `~/.dotfiles/`
2. A **symlink** is created: `~/.bashrc → ~/.dotfiles/.bashrc`
3. Nothing changes for any app — they all still read `~/.bashrc`

When you `dotfiles sync`:
1. All changes in `~/.dotfiles/` are committed to git
2. Pushed to your GitHub remote

On a new machine, `dotfiles link --all` creates all symlinks in one shot.

---

## Conflict Detection

If a dotfile already exists in `~/` and is not a symlink managed by this tool, `dotfiles link` will warn you:

```
⚠ .vimrc  Conflict detected
  ~/.vimrc already exists. Use --force to overwrite (original will be backed up).
```

With `--force`, the original is moved to `~/.dotfiles/backups/` with a timestamp before linking.

---

## Detected Dotfiles

`dotfiles detect` scans for 30+ common dotfiles including:

`.bashrc` `.zshrc` `.vimrc` `.config/nvim` `.config/alacritty` `.config/kitty`  
`.config/i3` `.config/sway` `.config/hypr` `.config/waybar` `.tmux.conf`  
`.gitconfig` `.gitignore_global` `.ssh/config` `.aliases` `.exports` and more.

---

## Custom Repo Path

By default the repo lives at `~/.dotfiles`. Override with `--repo`:

```bash
dotfiles --repo ~/my-configs status
```

---

## Development

```bash
git clone https://github.com/letsconfuse/dotfiles-manager
cd dotfiles-manager
pip install -e .
pip install pytest

# Run tests
pytest tests/ -v
```

---

## Roadmap

- [ ] `dotfiles diff` — show uncommitted changes
- [ ] Profile support (work vs personal dotfiles)
- [ ] Encrypted secrets support (`.env` files via `gpg`)
- [ ] Shell completion (bash + zsh)
- [ ] `dotfiles restore <backup>` — restore a backed-up file

PRs welcome. Open an issue for anything on the roadmap.

---

## License

MIT — see [LICENSE](LICENSE).

---

*Built by [letsconfuse](https://github.com/letsconfuse) — QA automation engineer, Python dev, sim racer.*
