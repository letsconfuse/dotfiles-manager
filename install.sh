#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  dotfiles-manager — one-command installer
#  Usage: curl -fsSL https://raw.githubusercontent.com/letsconfuse/dotfiles-manager/main/install.sh | bash
# ─────────────────────────────────────────────────────────────
set -e

REPO="https://github.com/letsconfuse/dotfiles-manager"
INSTALL_DIR="$HOME/.local/dotfiles-manager"

RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

log()  { echo -e "${CYAN}→${NC} $1"; }
ok()   { echo -e "${GREEN}✔${NC} $1"; }
err()  { echo -e "${RED}✘${NC} $1"; exit 1; }

echo -e "${BOLD}"
echo " ██████╗  ██████╗ ████████╗███████╗██╗██╗     ███████╗███████╗"
echo " ██╔══██╗██╔═══██╗╚══██╔══╝██╔════╝██║██║     ██╔════╝██╔════╝"
echo " ██║  ██║██║   ██║   ██║   █████╗  ██║██║     █████╗  ███████╗"
echo " ██║  ██║██║   ██║   ██║   ██╔══╝  ██║██║     ██╔══╝  ╚════██║"
echo " ██████╔╝╚██████╔╝   ██║   ██║     ██║███████╗███████╗███████║"
echo " ╚═════╝  ╚═════╝    ╚═╝   ╚═╝     ╚═╝╚══════╝╚══════╝╚══════╝"
echo -e "${NC}  Smart Dotfiles Manager — by letsconfuse\n"

# ── Check dependencies ──────────────────────────────────────────────────────────
command -v python3 >/dev/null 2>&1 || err "python3 is required but not installed."
command -v git     >/dev/null 2>&1 || err "git is required but not installed."

PY_VERSION=$(python3 -c "import sys; print(sys.version_info.minor)")
[[ "$PY_VERSION" -lt 8 ]] && err "Python 3.8+ required (found 3.$PY_VERSION)"

# ── Clone or update ─────────────────────────────────────────────────────────────
if [ -d "$INSTALL_DIR/.git" ]; then
    log "Updating existing installation..."
    git -C "$INSTALL_DIR" pull -q
    ok "Updated"
else
    log "Cloning dotfiles-manager..."
    git clone -q "$REPO" "$INSTALL_DIR"
    ok "Cloned to $INSTALL_DIR"
fi

# ── Install Python package ───────────────────────────────────────────────────────
log "Installing Python package..."
pip3 install -q --user -e "$INSTALL_DIR"
ok "Package installed"

# ── Ensure ~/.local/bin is in PATH ───────────────────────────────────────────────
SHELL_RC=""
case "$SHELL" in
    */zsh)  SHELL_RC="$HOME/.zshrc" ;;
    */bash) SHELL_RC="$HOME/.bashrc" ;;
esac

LOCAL_BIN="$HOME/.local/bin"
if [[ ":$PATH:" != *":$LOCAL_BIN:"* ]]; then
    if [ -n "$SHELL_RC" ]; then
        echo '' >> "$SHELL_RC"
        echo '# dotfiles-manager' >> "$SHELL_RC"
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$SHELL_RC"
        ok "Added ~/.local/bin to PATH in $SHELL_RC"
        log "Run: source $SHELL_RC (or open a new terminal)"
    else
        log "Add this to your shell config: export PATH=\"\$HOME/.local/bin:\$PATH\""
    fi
fi

echo ""
echo -e "${BOLD}${GREEN}All done!${NC} Get started:\n"
echo "  dotfiles init --remote https://github.com/YOUR_USERNAME/dotfiles.git"
echo "  dotfiles detect"
echo "  dotfiles add .bashrc"
echo "  dotfiles status"
echo ""
