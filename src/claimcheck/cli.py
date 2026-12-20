"""Command line: claimcheck check --source note.txt --summary summary.txt [--json]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .pipeline import check

_ICON = {"supported": "OK ", "unsupported": "?? ", "contradicted": "XX ", "unchecked": "-- "}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="claimcheck")
    sub = ap.add_subparsers(dest="cmd", required=True)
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

    if a.cmd == "serve":
        import uvicorn
        uvicorn.run("claimcheck.api:app", host=a.host, port=a.port)
        return 0

    rd = lambda p: sys.stdin.read() if p == "-" else Path(p).read_text()
    rep = check(rd(a.source), rd(a.summary), semantic=a.semantic)
    if rep["semantic"]["notice"]:
        print("NOTICE:", rep["semantic"]["notice"], file=sys.stderr)
    if a.json:
        print(json.dumps(rep, indent=2))
    else:
        for cl in rep["claims"]:
            print(f"{_ICON[cl['verdict']]}{cl['text']}")
            for i in cl["issues"]:
                print(f"      [{i['severity']}] {i['type']} ({i['kind']}): {i['detail']}")
        for o in rep["omissions"]:
            print(f"!! OMITTED [{o['severity']}] {o['detail']}")
        s = rep["summary"]
        print(f"\n{s['claims']} claims: {s['supported']} supported, {s['unsupported']} unsupported, "
              f"{s['contradicted']} contradicted; {s['omissions']} omissions; risk={s['risk']}")
    return 1 if rep["summary"]["risk"] in ("high", "medium") else 0


if __name__ == "__main__":
    raise SystemExit(main())
