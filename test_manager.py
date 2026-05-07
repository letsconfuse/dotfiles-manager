"""
tests/test_manager.py — unit tests for DotfilesManager
Run with: pytest tests/ -v
"""
import json
import os
from pathlib import Path

import pytest

from dotfiles_manager.manager import DotfilesManager


@pytest.fixture
def tmp_env(tmp_path):
    """Set up a fake HOME and repo dir for testing."""
    home = tmp_path / "home"
    home.mkdir()
    repo = tmp_path / "dotfiles_repo"

    # Patch HOME in manager module
    import dotfiles_manager.manager as m
    import dotfiles_manager.config as c
    original_home = m.HOME
    original_cfg = m.CONFIG_FILE
    m.HOME = home
    c.HOME = home
    m.CONFIG_FILE = tmp_path / ".dotfiles-manager.json"

    yield {"home": home, "repo": repo, "tmp": tmp_path}

    m.HOME = original_home
    m.CONFIG_FILE = original_cfg
    c.HOME = original_home


@pytest.fixture
def mgr(tmp_env):
    m = DotfilesManager(repo_dir=tmp_env["repo"])
    m.init()
    return m, tmp_env


class TestInit:
    def test_creates_repo_dir(self, tmp_env):
        mgr = DotfilesManager(repo_dir=tmp_env["repo"])
        result = mgr.init()
        assert tmp_env["repo"].exists()
        assert result["created"] is True

    def test_init_idempotent(self, tmp_env):
        mgr = DotfilesManager(repo_dir=tmp_env["repo"])
        mgr.init()
        result = mgr.init()
        assert result["created"] is False

    def test_creates_gitignore(self, tmp_env):
        mgr = DotfilesManager(repo_dir=tmp_env["repo"])
        mgr.init()
        gi = tmp_env["repo"] / ".gitignore"
        assert gi.exists()
        assert "backups" in gi.read_text()

    def test_creates_backup_dir(self, tmp_env):
        mgr = DotfilesManager(repo_dir=tmp_env["repo"])
        mgr.init()
        assert (tmp_env["repo"] / "backups").exists()


class TestAdd:
    def test_add_file(self, mgr):
        m, env = mgr
        bashrc = env["home"] / ".bashrc"
        bashrc.write_text("export PS1='$ '")

        result = m.add(".bashrc")
        assert result["status"] == "added"
        # File moved to repo
        assert (env["repo"] / ".bashrc").exists()
        # Symlink created in HOME
        assert (env["home"] / ".bashrc").is_symlink()

    def test_add_nonexistent(self, mgr):
        m, env = mgr
        result = m.add(".nonexistent")
        assert result["status"] == "not_found"

    def test_add_already_linked(self, mgr):
        m, env = mgr
        bashrc = env["home"] / ".bashrc"
        bashrc.write_text("export PS1='$ '")
        m.add(".bashrc")

        result = m.add(".bashrc")
        assert result["status"] == "already_linked"

    def test_add_nested_config(self, mgr):
        m, env = mgr
        cfg = env["home"] / ".config" / "nvim"
        cfg.mkdir(parents=True)
        (cfg / "init.vim").write_text("set number")

        result = m.add(".config/nvim")
        assert result["status"] == "added"
        assert (env["repo"] / ".config" / "nvim").exists()

    def test_add_tracks_dotfile(self, mgr):
        m, env = mgr
        bashrc = env["home"] / ".bashrc"
        bashrc.write_text("# config")
        m.add(".bashrc")
        assert ".bashrc" in m.cfg["tracked"]


class TestLink:
    def test_link_creates_symlink(self, mgr):
        m, env = mgr
        # Manually put a file in repo
        repo_file = env["repo"] / ".vimrc"
        repo_file.write_text("set number")

        result = m.link(".vimrc")
        assert result["status"] == "linked"
        link = env["home"] / ".vimrc"
        assert link.is_symlink()
        assert link.resolve() == repo_file.resolve()

    def test_link_conflict_without_force(self, mgr):
        m, env = mgr
        repo_file = env["repo"] / ".vimrc"
        repo_file.write_text("set number")
        existing = env["home"] / ".vimrc"
        existing.write_text("old config")

        result = m.link(".vimrc")
        assert result["status"] == "conflict"

    def test_link_force_backs_up(self, mgr):
        m, env = mgr
        repo_file = env["repo"] / ".vimrc"
        repo_file.write_text("set number")
        existing = env["home"] / ".vimrc"
        existing.write_text("old config")

        result = m.link(".vimrc", force=True)
        assert result["status"] == "linked"
        backups = list((env["repo"] / "backups").iterdir())
        assert len(backups) == 1
        assert "old config" in backups[0].read_text()

    def test_link_not_in_repo(self, mgr):
        m, env = mgr
        result = m.link(".nonexistent")
        assert result["status"] == "not_in_repo"


class TestUnlink:
    def test_unlink_removes_symlink(self, mgr):
        m, env = mgr
        bashrc = env["home"] / ".bashrc"
        bashrc.write_text("# test")
        m.add(".bashrc")

        result = m.unlink(".bashrc")
        assert result["status"] == "unlinked"
        assert not (env["home"] / ".bashrc").exists()
        assert (env["repo"] / ".bashrc").exists()

    def test_unlink_not_a_symlink(self, mgr):
        m, env = mgr
        f = env["home"] / ".bashrc"
        f.write_text("not a symlink")
        result = m.unlink(".bashrc")
        assert result["status"] == "not_a_symlink"


class TestStatus:
    def test_status_linked(self, mgr):
        m, env = mgr
        bashrc = env["home"] / ".bashrc"
        bashrc.write_text("# test")
        m.add(".bashrc")

        rows = m.status()
        assert any(r["dotfile"] == ".bashrc" and r["state"] == "linked" for r in rows)

    def test_status_missing_link(self, mgr):
        m, env = mgr
        # File in repo but no symlink in home
        repo_file = env["repo"] / ".tmux.conf"
        repo_file.write_text("set -g mouse on")

        rows = m.status()
        assert any(r["dotfile"] == ".tmux.conf" and r["state"] == "missing_link" for r in rows)
