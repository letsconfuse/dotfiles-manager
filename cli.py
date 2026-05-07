#!/usr/bin/env python3
"""
cli.py — command-line interface for dotfiles-manager
Uses rich for pretty output. No extra dependencies beyond rich.
"""
import argparse
import sys
from pathlib import Path

try:
    from rich.console import Console
    from rich.table import Table
    from rich import box
    from rich.panel import Panel
    from rich.text import Text
except ImportError:
    print("Error: 'rich' is required. Run: pip install rich")
    sys.exit(1)

from .manager import DotfilesManager

console = Console()

BANNER = """[bold cyan]
 ██████╗  ██████╗ ████████╗███████╗██╗██╗     ███████╗███████╗
 ██╔══██╗██╔═══██╗╚══██╔══╝██╔════╝██║██║     ██╔════╝██╔════╝
 ██║  ██║██║   ██║   ██║   █████╗  ██║██║     █████╗  ███████╗
 ██║  ██║██║   ██║   ██║   ██╔══╝  ██║██║     ██╔══╝  ╚════██║
 ██████╔╝╚██████╔╝   ██║   ██║     ██║███████╗███████╗███████║
 ╚═════╝  ╚═════╝    ╚═╝   ╚═╝     ╚═╝╚══════╝╚══════╝╚══════╝
[/bold cyan][dim]  Smart Dotfiles Manager — by letsconfuse[/dim]
"""

STATUS_ICONS = {
    "linked":       ("[green]✔[/green]", "green",  "Linked"),
    "conflict":     ("[yellow]⚠[/yellow]", "yellow", "Conflict"),
    "missing_link": ("[red]✘[/red]",    "red",    "Missing link"),
    "broken_link":  ("[red]⚡[/red]",   "red",    "Broken link"),
}


def cmd_init(args, mgr: DotfilesManager):
    console.print(BANNER)
    result = mgr.init(git_remote=args.remote)
    if result["created"]:
        console.print(f"[green]✔[/green] Created repo at [bold]{result['path']}[/bold]")
    else:
        console.print(f"[cyan]→[/cyan] Repo already exists at [bold]{result['path']}[/bold]")
    if result["git_init"]:
        console.print("[green]✔[/green] Initialized git repo")
    if result["remote_set"]:
        console.print(f"[green]✔[/green] Remote set to [bold]{args.remote}[/bold]")
    console.print("\n[dim]Next: run [bold]dotfiles detect[/bold] to find your dotfiles.[/dim]")


def cmd_detect(args, mgr: DotfilesManager):
    result = mgr.detect()
    table = Table(box=box.SIMPLE_HEAD, show_header=True, header_style="bold")
    table.add_column("Dotfile", style="cyan")
    table.add_column("Status", justify="center")

    for f in result["found"]:
        table.add_row(f, "[green]found[/green]")
    for f in result["missing"]:
        table.add_row(f, "[dim]not present[/dim]")

    console.print(Panel(table, title="[bold]Detected dotfiles[/bold]", border_style="cyan"))
    console.print(f"\n[green]{len(result['found'])} found[/green]  "
                  f"[dim]{len(result['missing'])} not present[/dim]")
    console.print("\n[dim]Add a dotfile with: [bold]dotfiles add .bashrc[/bold][/dim]")


def cmd_add(args, mgr: DotfilesManager):
    dotfile = args.dotfile.lstrip("/")
    # Allow full path like /home/user/.bashrc
    if dotfile.startswith(str(Path.home())):
        dotfile = dotfile[len(str(Path.home())):].lstrip("/")

    result = mgr.add(dotfile)
    _print_single_result(result)


def cmd_link(args, mgr: DotfilesManager):
    if args.all:
        results = mgr.link_all(force=args.force)
        _print_bulk_results(results)
    else:
        if not args.dotfile:
            console.print("[red]Error:[/red] Provide a dotfile or use --all")
            sys.exit(1)
        result = mgr.link(args.dotfile, force=args.force)
        _print_single_result(result)


def cmd_unlink(args, mgr: DotfilesManager):
    result = mgr.unlink(args.dotfile)
    _print_single_result(result)


def cmd_status(args, mgr: DotfilesManager):
    rows = mgr.status()
    if not rows:
        console.print("[yellow]No dotfiles found in repo.[/yellow]")
        console.print("[dim]Run [bold]dotfiles add .bashrc[/bold] to get started.[/dim]")
        return

    table = Table(box=box.SIMPLE_HEAD, show_header=True, header_style="bold")
    table.add_column("Dotfile", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Home path", style="dim")

    for row in rows:
        icon, color, label = STATUS_ICONS.get(
            row["state"], ("?", "white", row["state"])
        )
        table.add_row(row["dotfile"], f"{icon} [{color}]{label}[/{color}]", row["home"])

    counts = {}
    for row in rows:
        counts[row["state"]] = counts.get(row["state"], 0) + 1

    console.print(Panel(table, title="[bold]Dotfiles status[/bold]", border_style="cyan"))
    summary = "  ".join(
        f"[green]{counts.get('linked',0)} linked[/green]",
    )
    if counts.get("conflict"):
        summary += f"  [yellow]{counts['conflict']} conflicts[/yellow]"
    if counts.get("missing_link"):
        summary += f"  [red]{counts['missing_link']} missing[/red]"
    console.print(summary)


def cmd_sync(args, mgr: DotfilesManager):
    console.print("[cyan]→[/cyan] Syncing to GitHub...")
    result = mgr.sync(message=args.message)
    for step, state in result.items():
        icon = "[green]✔[/green]" if state == "ok" else "[red]✘[/red]"
        console.print(f"  {icon} git {step}")


def cmd_pull(args, mgr: DotfilesManager):
    console.print("[cyan]→[/cyan] Pulling from remote...")
    rc = mgr.pull()
    if rc == 0:
        console.print("[green]✔[/green] Pull successful")
        console.print("[dim]Run [bold]dotfiles link --all[/bold] to apply any new dotfiles.[/dim]")
    else:
        console.print("[red]✘[/red] Pull failed. Check your remote and network.")


def cmd_backups(args, mgr: DotfilesManager):
    backups = mgr.list_backups()
    if not backups:
        console.print("[dim]No backups found.[/dim]")
        return
    console.print(f"[bold]Backups[/bold] in [cyan]{mgr.backup_dir}[/cyan]:\n")
    for b in backups:
        console.print(f"  [dim]{b}[/dim]")


# ─── Result printers ───────────────────────────────────────────────────────────

STATUS_MESSAGES = {
    "added":         ("[green]✔[/green]", "Added and symlinked"),
    "linked":        ("[green]✔[/green]", "Symlink created"),
    "already_linked":("[cyan]→[/cyan]",  "Already linked — nothing to do"),
    "unlinked":      ("[green]✔[/green]", "Symlink removed"),
    "not_found":     ("[red]✘[/red]",    "File not found"),
    "not_in_repo":   ("[red]✘[/red]",    "Not in repo"),
    "not_a_symlink": ("[yellow]⚠[/yellow]", "Not a symlink"),
    "conflict":      ("[yellow]⚠[/yellow]", "Conflict detected"),
}

def _print_single_result(result: dict):
    status = result.get("status", "unknown")
    icon, label = STATUS_MESSAGES.get(status, ("?", status))
    console.print(f"  {icon} [bold]{result['dotfile']}[/bold]  [dim]{label}[/dim]")
    if result.get("error"):
        console.print(f"     [dim red]{result['error']}[/dim red]")

def _print_bulk_results(results: list):
    for r in results:
        _print_single_result(r)
    ok = sum(1 for r in results if r["status"] in ("linked", "already_linked"))
    fail = len(results) - ok
    console.print(f"\n[green]{ok} linked[/green]" + (f"  [yellow]{fail} issues[/yellow]" if fail else ""))


# ─── Argument parser ───────────────────────────────────────────────────────────

def build_parser():
    parser = argparse.ArgumentParser(
        prog="dotfiles",
        description="Smart Dotfiles Manager — track, link, sync your dotfiles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--repo", help="Path to dotfiles repo (default: ~/.dotfiles)")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    # init
    p = sub.add_parser("init", help="Initialize the dotfiles repo")
    p.add_argument("--remote", help="GitHub remote URL to set as origin")

    # detect
    sub.add_parser("detect", help="Scan HOME for common dotfiles")

    # add
    p = sub.add_parser("add", help="Move a dotfile into the repo and symlink it")
    p.add_argument("dotfile", help="Dotfile to add, e.g. .bashrc or .config/nvim")

    # link
    p = sub.add_parser("link", help="Create symlinks for repo dotfiles in HOME")
    p.add_argument("dotfile", nargs="?", help="Specific dotfile to link")
    p.add_argument("--all", action="store_true", help="Link all dotfiles in the repo")
    p.add_argument("--force", action="store_true", help="Overwrite existing files (backs up originals)")

    # unlink
    p = sub.add_parser("unlink", help="Remove a symlink (keeps repo file)")
    p.add_argument("dotfile", help="Dotfile to unlink")

    # status
    sub.add_parser("status", help="Show status of all tracked dotfiles")

    # sync
    p = sub.add_parser("sync", help="Commit and push repo to GitHub")
    p.add_argument("-m", "--message", help="Commit message")

    # pull
    sub.add_parser("pull", help="Pull latest dotfiles from GitHub")

    # backups
    sub.add_parser("backups", help="List backed-up files")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        console.print(BANNER)
        parser.print_help()
        return

    repo = Path(args.repo) if getattr(args, "repo", None) else None
    mgr = DotfilesManager(repo_dir=repo)

    dispatch = {
        "init":    cmd_init,
        "detect":  cmd_detect,
        "add":     cmd_add,
        "link":    cmd_link,
        "unlink":  cmd_unlink,
        "status":  cmd_status,
        "sync":    cmd_sync,
        "pull":    cmd_pull,
        "backups": cmd_backups,
    }

    handler = dispatch.get(args.command)
    if handler:
        handler(args, mgr)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
