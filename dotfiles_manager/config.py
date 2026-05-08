import os
from pathlib import Path

# Core Paths
HOME = Path.home()
DEFAULT_REPO_DIR = HOME / ".dotfiles"
BACKUP_DIR_NAME = "backups"
CONFIG_FILE = HOME / ".dotfiles-manager.json"

# Default list of dotfiles to scan for with 'detect'
DEFAULT_DOTFILES = [
    ".bashrc",
    ".zshrc",
    ".bash_profile",
    ".profile",
    ".vimrc",
    ".tmux.conf",
    ".gitconfig",
    ".gitignore_global",
    ".ssh/config",
    ".config/nvim",
    ".config/alacritty",
    ".config/kitty",
    ".config/i3",
    ".config/sway",
    ".config/hypr",
    ".config/waybar",
    ".config/tmux",
    ".config/zsh",
    ".aliases",
    ".exports",
    ".functions",
    ".p10k.zsh",
    ".hushlogin"
]
