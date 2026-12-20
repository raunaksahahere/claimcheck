"""Command line: claimcheck check --source note.txt --summary summary.txt [--json]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .pipeline import check
from .tui import format_report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="claimcheck")
    ap.add_argument("--version", action="version", version=f"claimcheck {__version__}")
    sub = ap.add_subparsers(dest="cmd")
    m = sub.add_parser("menu", help="interactive numbered menu (default when run in a terminal)")
    m.add_argument("--semantic", action=argparse.BooleanOptionalAction, default=False)
    c = sub.add_parser("check", help="verify a summary against its source note")
    c.add_argument("--source", required=True, help="path to source note (or - for stdin)")
    c.add_argument("--summary", required=True, help="path to generated summary")
    c.add_argument("--semantic", action=argparse.BooleanOptionalAction, default=False,
                   help="also run the optional NLI layer (pip install -e '.[semantic]'); default off")
    c.add_argument("--json", action="store_true", help="print the full JSON report")
    s = sub.add_parser("serve", help="run the web UI")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    a = ap.parse_args(argv)

    if a.cmd is None and sys.stdin.isatty() and sys.stdout.isatty():
        a.cmd, a.semantic = "menu", False
    if a.cmd is None:
        ap.print_help()
        return 0
    if a.cmd == "menu":
        from .tui import run_menu
        return run_menu(semantic=a.semantic)

    if a.cmd == "serve":
        try:
            import uvicorn
        except ImportError:
            print('The web interface needs: pip install "claimcheck[web]"', file=sys.stderr)
            return 2
        uvicorn.run("claimcheck.api:app", host=a.host, port=a.port)
        return 0

    rd = lambda p: sys.stdin.read() if p == "-" else Path(p).read_text()
    rep = check(rd(a.source), rd(a.summary), semantic=a.semantic)
    if a.json:
        print(json.dumps(rep, indent=2))
    else:
        print(format_report(rep))
    return 1 if rep["summary"]["risk"] in ("high", "medium") else 0


if __name__ == "__main__":
    raise SystemExit(main())
