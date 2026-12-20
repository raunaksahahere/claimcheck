"""End-to-end: check(source, summary) -> report dict."""
from __future__ import annotations

from collections import Counter

from .omissions import find_omissions
from .text import split_sentences
from .verify import SourceIndex, issue_dict, verify_claim

_RANK = {"critical": 3, "major": 2, "minor": 1}


def check(source: str, summary: str, top_k: int = 3) -> dict:
    idx = SourceIndex.build(source)
    claims = []
    for n, sp in enumerate(split_sentences(summary)):
        verdict, issues, ev = verify_claim(sp.text, idx, top_k)
        claims.append({
            "id": n, "text": sp.text, "start": sp.start, "end": sp.end, "verdict": verdict,
            "issues": [issue_dict(i) for i in issues],
            "evidence": [{"idx": i, "text": idx.sents[i].text, "start": idx.sents[i].start,
                          "end": idx.sents[i].end, "score": round(s, 3)} for i, s in ev],
        })
    omissions = find_omissions(source, summary)
    counts = Counter(c["verdict"] for c in claims)
    by_type = Counter(i["type"] for c in claims for i in c["issues"])
    by_type.update(o["type"] for o in omissions)
    sev = [i["severity"] for c in claims for i in c["issues"]] + [o["severity"] for o in omissions]
    top = max(sev, key=_RANK.get, default=None)
    risk = {"critical": "high", "major": "medium", "minor": "low"}.get(top, "none")
    return {
        "claims": claims,
        "omissions": omissions,
        "summary": {"claims": len(claims), **{v: counts.get(v, 0) for v in
                    ("supported", "unsupported", "contradicted", "unchecked")},
                    "omissions": len(omissions), "issues_by_type": dict(by_type), "risk": risk},
    }
