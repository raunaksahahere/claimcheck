"""Interactive numbered menu: the default interface when you run `claimcheck` in a terminal.

Stdlib only. `run_menu(inp, out)` takes injectable input/output functions so it can be tested."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Callable

from . import __version__
from .pipeline import check

_ICON = {"supported": "OK ", "unsupported": "?? ", "contradicted": "XX ", "unchecked": "-- "}
_COLOR = {"supported": "32", "unsupported": "33", "contradicted": "31", "unchecked": "90"}

BANNER = f"""claimcheck {__version__}: check an LLM clinical summary against its source note
Research prototype. Not a medical device, not clinically validated. A human must review every output.
Do not paste identifiable patient data."""

HELP = """Verdicts
  OK  supported     nothing in the source conflicts with the claim
  ??  unsupported   the source does not say this
  XX  contradicted  the source says something different
Issue types: MEDICATION DOSE NUMERIC TEMPORAL NEGATION UNSUPPORTED_FACT, and SEMANTIC (optional NLI model).
OMITTED lines are safety-critical items in the source (discharge medications, allergies, follow-up) that the
summary never mentions.
Semantic check (option 3) needs the optional extra: pip install "claimcheck[semantic]". If it is missing you get
rules-only results and a notice. It is slower and uses a general-domain model, so it can also be wrong.
Limits: rule-based, ~200-drug lexicon, never validated on real notes, cannot catch every meaning-level error."""

MENU = """
  1) Check a summary against a source note
  2) Try the built-in example
  3) Toggle semantic check (currently {sem})
  4) Save the last report to a file
  5) Help: how to read results, limitations
  6) Start the optional web interface
  0) Quit"""


def format_report(rep: dict, color: bool = False) -> str:
    paint = (lambda t, c: f"\033[{c}m{t}\033[0m") if color else (lambda t, c: t)
    lines = []
    for cl in rep["claims"]:
        lines.append(paint(f"{_ICON[cl['verdict']]}{cl['text']}", _COLOR[cl["verdict"]]))
        for i in cl["issues"]:
            lines.append(f"      [{i['severity']}] {i['type']} ({i['kind']}): {i['detail']}")
    for o in rep["omissions"]:
        lines.append(paint(f"!! OMITTED [{o['severity']}] {o['detail']}", "31"))
    s = rep["summary"]
    lines.append(f"\n{s['claims']} claims: {s['supported']} supported, {s['unsupported']} unsupported, "
                 f"{s['contradicted']} contradicted; {s['omissions']} omissions; risk={s['risk']}")
    if rep["semantic"]["notice"]:
        lines.append("NOTICE: " + rep["semantic"]["notice"])
    elif rep["semantic"]["active"]:
        lines.append(f"Semantic layer on ({rep['semantic']['model']}).")
    return "\n".join(lines)


def _read_text(inp: Callable[[str], str], out: Callable[[str], None], what: str) -> str | None:
    """Ask for text via a file path or pasted lines. Returns None if the user cancels."""
    out(f"\n{what}:\n  1) read from a file\n  2) paste text (finish with a line containing only END)\n  0) cancel")
    while True:
        c = inp("> ").strip()
        if c == "0":
            return None
        if c == "1":
            p = inp("File path: ").strip().strip("\"'")
            try:
                t = Path(p).expanduser().read_text(encoding="utf-8", errors="replace")
            except OSError as e:
                out(f"Could not read that file ({e.strerror}). Try again, or 0 to cancel.")
                continue
            if t.strip():
                return t
            out("That file is empty.")
        elif c == "2":
            buf = []
            while True:
                try:
                    ln = inp("")
                except EOFError:
                    break
                if ln.strip() == "END":
                    break
                buf.append(ln)
            if "\n".join(buf).strip():
                return "\n".join(buf)
            out("Nothing was entered.")
        else:
            out("Please type 1, 2 or 0.")


def run_menu(inp: Callable[[str], str] = input, out: Callable[[str], None] = print, semantic: bool = False,
             color: bool | None = None) -> int:
    from .api_example import EXAMPLE
    color = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None if color is None else color
    if color and sys.platform == "win32":
        os.system("")  # enables ANSI colours in the Windows console
    out(BANNER)
    last: dict | None = None

    def run(source: str, summary: str):
        nonlocal last
        last = check(source, summary, semantic=semantic)
        out("\n" + format_report(last, color))

    while True:
        out(MENU.format(sem="ON" if semantic else "off"))
        try:
            c = inp("Choose an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            out("")
            return 0
        if c in ("0", "q", "quit", "exit"):
            return 0
        if c == "1":
            src = _read_text(inp, out, "Source note (the original clinical note)")
            if src is None:
                continue
            summ = _read_text(inp, out, "Summary to verify")
            if summ is None:
                continue
            if len(src) > 60_000 or len(summ) > 60_000:
                out("Input is longer than 60,000 characters; please shorten it.")
                continue
            run(src, summ)
        elif c == "2":
            run(EXAMPLE["source"], EXAMPLE["summary"])
        elif c == "3":
            semantic = not semantic
            out("Semantic check is now " + ("ON (needs the optional extra; falls back to rules-only if missing)."
                                            if semantic else "off."))
        elif c == "4":
            if last is None:
                out("Nothing to save yet. Run option 1 or 2 first.")
                continue
            p = inp("Save as (default claimcheck-report.json): ").strip() or "claimcheck-report.json"
            try:
                Path(p).expanduser().write_text(json.dumps(last, indent=2), encoding="utf-8")
                out(f"Saved to {p}")
            except OSError as e:
                out(f"Could not save ({e.strerror}).")
        elif c == "5":
            out("\n" + HELP)
        elif c == "6":
            try:
                import uvicorn
            except ImportError:
                out("The web interface is not part of the installed app. It is an optional extra of the Python "
                    'package: pip install "claimcheck[web]"')
                continue
            out("Serving at http://127.0.0.1:8000 (Ctrl+C to stop)")
            try:
                uvicorn.run("claimcheck.api:app", host="127.0.0.1", port=8000)
            except KeyboardInterrupt:
                pass
        else:
            out("Please choose one of the numbers shown.")
