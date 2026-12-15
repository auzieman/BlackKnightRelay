"""Offline Relay utilities. Profiles can enable only registered extensions."""
import argparse
import json
import sqlite3
from pathlib import Path


def run(config, args):
    modules = config["extensions"]
    if not isinstance(modules, dict) or set(modules) - {"budget", "handoff"}:
        raise ValueError("Invalid extension registry")
    if args.command not in modules:
        raise ValueError("Extension disabled by profile")
    if args.command == "budget":
        from extensions.budget import check
        return check(modules["budget"], args.estimate, args.spent)
    from extensions.handoff import exchange
    state = Path(".relay")
    state.mkdir(mode=0o700, exist_ok=True)
    note = json.loads(args.add.read_text()) if args.add else None
    return exchange(state / "notes.sqlite", config["project"], args.ticket, note)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    budget = commands.add_parser("budget")
    budget.add_argument("--estimate", type=int, required=True)
    budget.add_argument("--spent", type=int, required=True)
    handoff = commands.add_parser("handoff")
    handoff.add_argument("ticket")
    handoff.add_argument("--add", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(run(json.loads(args.profile.read_text()), args), indent=2))
    except (ValueError, OSError, KeyError, TypeError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
