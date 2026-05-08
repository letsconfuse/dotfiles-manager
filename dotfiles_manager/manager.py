"""
manager.py — core logic for dotfiles-manager
Handles: detect, link, unlink, backup, restore, status, conflicts
"""
import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import (
    BACKUP_DIR_NAME,
    CONFIG_FILE,
    DEFAULT_DOTFILES,
    DEFAULT_REPO_DIR,
    HOME,
)


class DotfilesManager:
    def __init__(self, repo_dir: Optional[Path] = None):
        self.repo_dir = Path(repo_dir) if repo_dir else DEFAULT_REPO_DIR
        self.backup_dir = self.repo_dir / BACKUP_DIR_NAME
        self.cfg = self._load_config()

    # ─── Config ────────────────────────────────────────────────────────────────

    def _load_config(self) -> dict:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE) as f:
                return json.load(f)
        return {"repo_dir": str(self.repo_dir), "tracked": []}

    def _save_config(self):
        self.cfg["repo_dir"] = str(self.repo_dir)
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.cfg, f, indent=2)

    # ─── Init ──────────────────────────────────────────────────────────────────

    def init(self, git_remote: Optional[str] = None) -> dict:
        """Initialize the dotfiles repo directory."""
        result = {"created": False, "git_init": False, "remote_set": False, "path": str(self.repo_dir)}

        if not self.repo_dir.exists():
            self.repo_dir.mkdir(parents=True)
            result["created"] = True

        self.backup_dir.mkdir(exist_ok=True)

        # Git init
        git_dir = self.repo_dir / ".git"
        if not git_dir.exists():
            os.system(f"git -C {self.repo_dir} init -q")
            result["git_init"] = True

        # Add remote
        if git_remote:
            os.system(f"git -C {self.repo_dir} remote add origin {git_remote} 2>/dev/null || "
                      f"git -C {self.repo_dir} remote set-url origin {git_remote}")
            result["remote_set"] = True

        # Write a .gitignore inside the repo
        gitignore = self.repo_dir / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text(f"{BACKUP_DIR_NAME}/\n*.swp\n*.swo\n")

        self._save_config()
        return result

    # ─── Detect ────────────────────────────────────────────────────────────────

    def detect(self) -> dict:
        """Scan HOME for common dotfiles and return found vs missing."""
        found, missing = [], []
        for rel in DEFAULT_DOTFILES:
            p = HOME / rel
            if p.exists() or p.is_symlink():
                found.append(rel)
            else:
                missing.append(rel)
        return {"found": found, "missing": missing}

    # ─── Add / Track ───────────────────────────────────────────────────────────

    def add(self, dotfile: str) -> dict:
        """
        Move a dotfile into the repo and create a symlink back to HOME.
        dotfile: relative path from HOME, e.g. '.bashrc' or '.config/nvim'
        """
        src = HOME / dotfile
        dest = self.repo_dir / dotfile

        result = {
            "dotfile": dotfile,
            "src": str(src),
            "dest": str(dest),
            "status": None,
            "error": None,
        }

        if not src.exists() and not src.is_symlink():
            result["status"] = "not_found"
            result["error"] = f"{src} does not exist"
            return result

        if src.is_symlink() and src.resolve() == dest.resolve():
            result["status"] = "already_linked"
            return result

        # Conflict: dest already exists in repo but src is not a symlink
        if dest.exists() and not src.is_symlink():
            result["status"] = "conflict"
            result["error"] = f"Repo already has {dest}. Use 'link' to symlink, or 'status' to inspect."
            return result

        # Make parent dirs in repo
        dest.parent.mkdir(parents=True, exist_ok=True)

        # Move into repo
        shutil.move(str(src), str(dest))

        # Symlink back
        src.symlink_to(dest)

        # Track it
        if dotfile not in self.cfg["tracked"]:
            self.cfg["tracked"].append(dotfile)
            self._save_config()

        result["status"] = "added"
        return result

    # ─── Link ──────────────────────────────────────────────────────────────────

    def link(self, dotfile: str, force: bool = False) -> dict:
        """Create a symlink in HOME pointing to the repo version."""
        dest = self.repo_dir / dotfile
        src = HOME / dotfile

        result = {"dotfile": dotfile, "status": None, "error": None}

        if not dest.exists():
            result["status"] = "not_in_repo"
            result["error"] = f"{dest} not found in repo. Use 'add' first."
            return result

        if src.is_symlink() and src.resolve() == dest.resolve():
            result["status"] = "already_linked"
            return result

        if src.exists() and not force:
            result["status"] = "conflict"
            result["error"] = f"{src} already exists. Use --force to overwrite (original will be backed up)."
            return result

        if src.exists() or src.is_symlink():
            if src.is_symlink():
                src.unlink()
            elif src.is_dir():
                self._backup(src)
            else:
                self._backup(src)

        src.parent.mkdir(parents=True, exist_ok=True)
        src.symlink_to(dest)

        if dotfile not in self.cfg["tracked"]:
            self.cfg["tracked"].append(dotfile)
            self._save_config()

        result["status"] = "linked"
        return result

    def link_all(self, force: bool = False) -> list:
        """Link every file currently tracked in the repo."""
        results = []
        for rel in self._repo_dotfiles():
            results.append(self.link(rel, force=force))
        return results

    # ─── Unlink ────────────────────────────────────────────────────────────────

    def unlink(self, dotfile: str) -> dict:
        """Remove the symlink in HOME, leaving the repo file intact."""
        src = HOME / dotfile
        result = {"dotfile": dotfile, "status": None, "error": None}

        if not src.is_symlink():
            result["status"] = "not_a_symlink"
            result["error"] = f"{src} is not a symlink managed by dotfiles-manager."
            return result

        src.unlink()
        if dotfile in self.cfg["tracked"]:
            self.cfg["tracked"].remove(dotfile)
            self._save_config()

        result["status"] = "unlinked"
        return result

    # ─── Status ────────────────────────────────────────────────────────────────

    def status(self) -> list:
        """Return status of all dotfiles in the repo."""
        rows = []
        for rel in self._repo_dotfiles():
            src = HOME / rel
            dest = self.repo_dir / rel
            if src.is_symlink() and src.resolve() == dest.resolve():
                state = "linked"
            elif src.is_symlink():
                state = "broken_link"
            elif src.exists():
                state = "conflict"
            else:
                state = "missing_link"
            rows.append({"dotfile": rel, "state": state, "home": str(src), "repo": str(dest)})
        return rows

    # ─── Backup ────────────────────────────────────────────────────────────────

    def _backup(self, path: Path):
        """Move a file/dir into the backups folder with a timestamp."""
        self.backup_dir.mkdir(exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = path.name + f".{ts}.bak"
        dest = self.backup_dir / name
        shutil.move(str(path), str(dest))
        return dest

    def list_backups(self) -> list:
        if not self.backup_dir.exists():
            return []
        return sorted([str(p) for p in self.backup_dir.iterdir()])

    # ─── Sync (git) ────────────────────────────────────────────────────────────

    def sync(self, message: Optional[str] = None) -> dict:
        """git add -A, commit, push."""
        msg = message or f"sync: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        cmds = [
            f"git -C {self.repo_dir} add -A",
            f"git -C {self.repo_dir} commit -m \"{msg}\"",
            f"git -C {self.repo_dir} push",
        ]
        results = {}
        for cmd in cmds:
            rc = os.system(cmd)
            results[cmd.split()[2]] = "ok" if rc == 0 else "failed"
        return results

    def pull(self) -> int:
        return os.system(f"git -C {self.repo_dir} pull")

    # ─── Helpers ───────────────────────────────────────────────────────────────

    def _repo_dotfiles(self) -> list:
        """Walk the repo dir and find all dotfiles (skip .git and backups)."""
        found = []
        skip = {".git", BACKUP_DIR_NAME, ".gitignore"}
        for p in self.repo_dir.rglob("*"):
            if p.is_file() or p.is_symlink():
                parts = p.relative_to(self.repo_dir).parts
                if parts[0] in skip:
                    continue
                found.append(str(p.relative_to(self.repo_dir)))
        return sorted(set(found))
