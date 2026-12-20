"""End-to-end: check(source, summary) -> report dict."""
from __future__ import annotations

from collections import Counter

from .entities import extract
from .omissions import find_omissions
from .text import split_sentences
from .verify import SourceIndex, issue_dict, verify_claim

_RANK = {"critical": 3, "major": 2, "minor": 1}


def _verdict(issues: list[dict], old: str) -> str:
    if any(i["kind"] == "contradicted" for i in issues):
        return "contradicted"
    return "unsupported" if issues else old


def nli_premises(c: dict, idx: SourceIndex) -> list[str] | None:
    """Evidence sentences the NLI layer should judge claim dict `c` against, or None if it must not run on it.

    Runs only on claims with no contradiction and no typed issue (a lexical-only UNSUPPORTED_FACT is allowed).
    A claim that names drugs is judged only against sentences about those drugs, never another drug's dose line."""
    if c["verdict"] == "unchecked" or any(i["type"] != "UNSUPPORTED_FACT" for i in c["issues"]):
        return None
    ev = c["evidence"]
    names = {m.name for m in extract(c["text"]).meds}
    if names:
        ev = [e for e in ev if any(m.name in names for m in idx.ents[e["idx"]].meds)]
    return [e["text"] for e in ev] or None


def check(source: str, summary: str, top_k: int = 3, semantic: bool = False) -> dict:
    """Verify `summary` against `source`. With semantic=True an optional NLI layer also runs on claims the rules
    left clean; if it is unavailable the result is rules-only and report["semantic"]["notice"] says why."""
    idx = SourceIndex.build(source)
    nli, notice = (None, None)
    if semantic:
        from .semantic import get_verifier
        nli, notice = get_verifier()
    claims = []
    for n, sp in enumerate(split_sentences(summary)):
        verdict, issues, ev = verify_claim(sp.text, idx, top_k)
        claims.append({
            "id": n, "text": sp.text, "start": sp.start, "end": sp.end, "verdict": verdict,
            "issues": [issue_dict(i) for i in issues],
            "evidence": [{"idx": i, "text": idx.sents[i].text, "start": idx.sents[i].start,
                          "end": idx.sents[i].end, "score": round(s, 3)} for i, s in ev],
        })
    if nli is not None:
        from .semantic import semantic_issue
        for c in claims:
            prem = nli_premises(c, idx)
            if prem is None:
                continue
            iss = semantic_issue(nli.judge(c["text"], prem))
            if iss:
                iss.evidence_idx = c["evidence"][0]["idx"] if c["evidence"] else None
                c["issues"].append(issue_dict(iss))
                c["verdict"] = _verdict(c["issues"], c["verdict"])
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
        "semantic": {"requested": semantic, "active": nli is not None,
                     "model": nli.model_name if nli is not None else None,
                     "notice": (f"Semantic layer unavailable, rules-only results: {notice}" if semantic and nli is None
                                else None)},
    }
