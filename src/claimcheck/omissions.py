"""Safety-critical source items the summary never mentions."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict

from .entities import extract

_HEADER = re.compile(r"^\s*([A-Za-z][A-Za-z /&-]{1,40}):\s*(.*)$")


def sections(text: str) -> dict[str, str]:
    out: dict[str, list[str]] = {}
    cur = None
    for line in text.splitlines():
        m = _HEADER.match(line)
        if m:
            cur = m.group(1).strip().lower()
            out.setdefault(cur, []).append(m.group(2))
        elif not line.strip():
            cur = None
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


@dataclass
class Omission:
    type: str
    category: str        # medication | allergy | follow-up
    item: str
    severity: str
    detail: str


def find_omissions(source: str, summary: str) -> list[dict]:
    sec = sections(source)
    summ_lower = summary.lower()
    summ_meds = {m.name for m in extract(summary).meds}
    out: list[Omission] = []

    med_keys = [k for k in sec if re.search(r"discharge med|medications on discharge|home med|^medications?$|^meds$", k)]
    if med_keys:
        src_meds = [m for k in med_keys for m in extract(sec[k]).meds]
        src_meds = [m for m in src_meds if not m.negated and m.status != "stopped"]
    else:
        src_meds = [m for m in extract(source).meds if not m.negated and m.status != "stopped" and m.dose]
    seen = set()
    for m in src_meds:
        if m.name in seen:
            continue
        seen.add(m.name)
        if m.name not in summ_meds and m.name not in summ_lower:
            dose = f" {m.dose[0]:g} {m.dose[1] or ''}".rstrip() if m.dose else ""
            out.append(Omission("OMISSION", "medication", m.name, "major",
                                f"Discharge medication {m.name}{dose} is not in the summary."))

    nkda_claimed = re.search(r"\bno known (?:drug )?allerg|\bnkda\b|\bno allerg", summary, re.I)
    for k in [k for k in sec if "allerg" in k and not nkda_claimed]:  # NKDA claim is flagged as a contradiction instead
        for item in re.split(r"[,;]", sec[k]):
            item = re.sub(r"\(.*?\)", "", item).strip().lower()
            if not item or re.search(r"\bno known\b|\bnkda\b|\bnka\b|\bnone\b|\bno allerg", item):
                continue
            meds = extract(item).meds
            key = meds[0].name if meds else item.split()[0]
            if key not in summ_lower and key not in summ_meds:
                out.append(Omission("OMISSION", "allergy", key, "critical",
                                    f"Allergy to {key} is in the source but not the summary."))

    fu = [k for k in sec if "follow" in k]
    if fu and "follow" not in summ_lower:
        out.append(Omission("OMISSION", "follow-up", sec[fu[0]].strip()[:80] or fu[0], "minor",
                            "Follow-up plan is in the source but not the summary."))
    return [asdict(o) for o in out]
