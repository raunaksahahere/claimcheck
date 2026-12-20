"""Per-claim verification against an indexed source note."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

from .entities import Entities, Med, extract, is_negated, negation_ranges, _MED_RE
from .retrieval import BM25
from .text import STOPWORDS, Span, content_stems, split_sentences, stem

_GENERIC_WORDS = """admit admitted admission patient discharge discharged hospital hospitalized course stay lasted treat
treated presented present show showed found find report reported note noted remain remained receive received underwent
undergo later give given start started continue continued year old male female man woman history diagnosis
diagnosed condition improve improved improvement recover recovered stable overall dose dosage tablet tablets
daily twice once three four times time nightly bedtime bid tid qid qhs prn weekly every morning evening
week weeks day days month months hour hours follow followup held stopped discontinued increased decreased resumed
added should see seen will would recommend recommended plan planned advise advised schedule scheduled appointment
referred referral return instructions started given continues continued""".split()
GENERIC = set(_GENERIC_WORDS) | {stem(w) for w in _GENERIC_WORDS}

NEG_TOKEN_SKIP = set("""no not denies denied denying without negative never absent free ruled rules nor evidence nkda
known""".split())


@dataclass
class Issue:
    type: str            # MEDICATION DOSE NUMERIC TEMPORAL NEGATION UNSUPPORTED_FACT SEMANTIC
    kind: str            # contradicted | unsupported
    severity: str        # critical | major | minor
    detail: str
    evidence_idx: int | None = None


@dataclass
class SourceIndex:
    sents: list[Span]
    ents: list[Entities]
    neg: list[list[tuple[int, int]]]
    bm25: BM25
    all_stems: set[str]
    meds: dict[str, list[tuple[int, Med]]] = field(default_factory=dict)

    @classmethod
    def build(cls, source: str) -> "SourceIndex":
        sents = split_sentences(source)
        ents = [extract(s.text) for s in sents]
        neg = [negation_ranges(s.text) for s in sents]
        idx = cls(sents, ents, neg, BM25([s.text for s in sents]),
                  {t for s in sents for t in content_stems(s.text)})
        for i, e in enumerate(ents):
            for m in e.meds:
                idx.meds.setdefault(m.name, []).append((i, m))
        return idx


def _unit_ok(a: str | None, b: str | None) -> bool:
    return a is None or b is None or a == b


def _fmt_dose(d) -> str:
    v, u = d
    return f"{v:g} {u or ''}".strip()


def _check_meds(claim: str, ce: Entities, idx: SourceIndex) -> list[Issue]:
    issues: list[Issue] = []
    allergy_ctx = bool(re.search(r"allerg|intoleran|reaction", claim, re.I))
    for cm in ce.meds:
        occ = idx.meds.get(cm.name, [])
        if not occ:
            issues.append(Issue("MEDICATION", "unsupported", "major",
                                f"'{cm.name}' is not mentioned in the source."))
            continue
        if allergy_ctx:
            continue
        ev = occ[0][0]
        src = [m for _, m in occ]
        if cm.negated and not any(m.negated for m in src):
            issues.append(Issue("MEDICATION", "contradicted", "critical",
                                f"Summary says no {cm.name}, but the source mentions it.", ev))
            continue
        if not cm.negated and all(m.negated for m in src):
            issues.append(Issue("MEDICATION", "contradicted", "critical",
                                f"Summary mentions {cm.name}, but the source says it was not taken or given.", ev))
            continue
        if cm.status == "stopped" and not any(m.status == "stopped" for m in src):
            issues.append(Issue("MEDICATION", "contradicted", "critical",
                                f"Summary says {cm.name} was stopped; the source does not say so.", ev))
        elif cm.status in {"continued", "started", None} and not cm.negated and all(m.status == "stopped" for m in src):
            issues.append(Issue("MEDICATION", "contradicted", "critical",
                                f"Summary implies {cm.name} is active; the source says it was stopped.", ev))
        live = [m for m in src if not m.negated]
        if cm.dose:
            sd = [m.dose for m in live if m.dose]
            if sd and not any(d[0] == cm.dose[0] and _unit_ok(d[1], cm.dose[1]) for d in sd):
                issues.append(Issue("DOSE", "contradicted", "critical",
                                    f"{cm.name}: summary dose {_fmt_dose(cm.dose)}, source "
                                    + " / ".join(sorted({_fmt_dose(d) for d in sd})) + ".", ev))
            elif not sd:
                issues.append(Issue("DOSE", "unsupported", "major", f"{cm.name}: source gives no dose.", ev))
        if cm.freq:
            sf = {m.freq for m in live if m.freq}
            if sf and cm.freq not in sf:
                issues.append(Issue("DOSE", "contradicted", "critical",
                                    f"{cm.name}: summary frequency {cm.freq.upper()}, source "
                                    + "/".join(sorted(f.upper() for f in sf)) + ".", ev))
    return issues


def _same(a, b) -> bool:
    if isinstance(a, tuple) and isinstance(b, tuple):  # (month, day, year|None)
        return a[0] == b[0] and a[1] == b[1] and (a[2] is None or b[2] is None or a[2] == b[2])
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(a - b) < 1e-6


def _check_measures(ce: Entities, idx: SourceIndex, ev_idx: list[int]) -> list[Issue]:
    issues: list[Issue] = []
    src = [(i, m) for i, e in enumerate(idx.ents) for m in e.measures]
    ev = [(i, m) for i, m in src if i in ev_idx]
    for cm in ce.measures:
        if cm.kind == "duration":
            tol = 0.5
            found = any(m.kind == "duration" and abs(m.value - cm.value) <= tol for _, m in src)
            if found:
                continue
            other = [(i, m) for i, m in ev if m.kind == "duration"]
            if other:
                issues.append(Issue("TEMPORAL", "contradicted", "major",
                                    f"Summary says {cm.raw}; source says {other[0][1].raw}.", other[0][0]))
            else:
                issues.append(Issue("TEMPORAL", "unsupported", "minor", f"'{cm.raw}' is not in the source."))
            continue
        if cm.kind == "date":
            if any(m.kind == "date" and _same(m.value, cm.value) for _, m in src):
                continue
            other = [(i, m) for i, m in ev if m.kind == "date"]
            if other:
                issues.append(Issue("TEMPORAL", "contradicted", "major",
                                    f"Summary date {cm.raw}; source {other[0][1].raw}.", other[0][0]))
            else:
                issues.append(Issue("TEMPORAL", "unsupported", "minor", f"Date '{cm.raw}' is not in the source."))
            continue
        same_label = [(i, m) for i, m in src if m.kind == cm.kind and m.label == cm.label and cm.label]
        if same_label:
            if any(_same(m.value, cm.value) and _unit_ok(m.unit, cm.unit) for _, m in same_label):
                continue
            ev_sents = {i for i, _ in same_label}  # "1.3 mg/dL on admission and 1.5 at discharge": bare continuation value
            if any(i in ev_sents and m.kind == cm.kind and m.unit is None and _same(m.value, cm.value) for i, m in src):
                continue
            i, m = same_label[0]
            issues.append(Issue("NUMERIC", "contradicted", "major",
                                f"{cm.label or 'value'}: summary {cm.raw}, source {m.raw}.", i))
            continue
        if any(m.kind == cm.kind and _same(m.value, cm.value) and _unit_ok(m.unit, cm.unit) for _, m in src):
            continue
        same_unit = [(i, m) for i, m in ev if m.unit and m.unit == cm.unit and m.kind == cm.kind]
        if same_unit:
            issues.append(Issue("NUMERIC", "contradicted", "major",
                                f"Summary {cm.raw}; nearby source value {same_unit[0][1].raw}.", same_unit[0][0]))
        else:
            issues.append(Issue("NUMERIC", "unsupported", "major" if cm.unit else "minor",
                                f"'{cm.raw}' is not in the source."))
    return issues


_TOK = re.compile(r"[A-Za-z]{4,}")


def _polarity_tokens(text: str, neg: list[tuple[int, int]]) -> dict[str, set[bool]]:
    out: dict[str, set[bool]] = {}
    for m in _TOK.finditer(text):
        w = m.group(0).lower()
        if w in STOPWORDS or w in NEG_TOKEN_SKIP or _MED_RE.fullmatch(w):
            continue
        out.setdefault(stem(w), set()).add(is_negated(m.start(), neg))
    return out


def _check_negation(claim: str, idx: SourceIndex, ev_idx: list[int]) -> list[Issue]:
    issues: list[Issue] = []
    claim_neg = negation_ranges(claim)
    if re.search(r"\bno known (?:drug )?allerg|\bnkda\b|\bno allerg", claim, re.I):
        for i, s in enumerate(idx.sents):
            if re.search(r"allerg", s.text, re.I) and any(not m.negated for m in idx.ents[i].meds):
                issues.append(Issue("NEGATION", "contradicted", "critical",
                                    "Summary says no known allergies; source lists an allergy.", i))
                return issues
    ct = _polarity_tokens(claim, claim_neg)
    hits = []
    for t, pols in ct.items():
        src_pols: set[bool] = set()
        first = None
        for i in ev_idx:
            sp = _polarity_tokens(idx.sents[i].text, idx.neg[i])
            if t in sp:
                src_pols |= sp[t]
                first = i if first is None else first
        if src_pols and not (pols & src_pols):
            hits.append((t, True in pols, first))
    if hits:
        t, claim_is_neg, first = hits[0]
        words = ", ".join(h[0] for h in hits[:3])
        issues.append(Issue("NEGATION", "contradicted", "critical",
                            f"Polarity conflict on '{words}': summary "
                            f"{'negates' if claim_is_neg else 'asserts'} it, the source "
                            f"{'asserts' if claim_is_neg else 'negates'} it.", first))
    return issues


def lexical_gap(claim: str, idx: SourceIndex) -> tuple[float, list[str]]:
    # medication names are verified by dedicated checks (and aliases like ASA/aspirin differ lexically)
    no_meds = _MED_RE.sub(" ", claim)
    stems = [t for t in dict.fromkeys(content_stems(no_meds)) if t not in GENERIC]
    if not stems:
        return 1.0, []
    missing = [t for t in stems if t not in idx.all_stems]
    return 1 - len(missing) / len(stems), missing


def evidence_for(claim: str, ce: Entities, idx: SourceIndex, k: int = 3) -> list[tuple[int, float]]:
    top = idx.bm25.top(claim, k)
    seen = {i for i, _ in top}
    for m in ce.meds:
        for i, _ in idx.meds.get(m.name, [])[:2]:
            if i not in seen:
                top.append((i, 0.0))
                seen.add(i)
    return top


def verify_claim(claim: str, idx: SourceIndex, k: int = 3) -> tuple[str, list[Issue], list[tuple[int, float]]]:
    ce = extract(claim)
    ev = evidence_for(claim, ce, idx, k)
    ev_idx = [i for i, _ in ev]
    issues = _check_meds(claim, ce, idx) + _check_measures(ce, idx, ev_idx) + _check_negation(claim, idx, ev_idx)
    cov, missing = lexical_gap(claim, idx)
    verified = bool(ce.meds or ce.measures)  # entities already checked and clean -> demand more lexical evidence
    if not issues and cov < 0.5 and len(missing) >= (3 if verified else 2):
        issues.append(Issue("UNSUPPORTED_FACT", "unsupported", "major",
                            "Not found in the source: " + ", ".join(missing[:5]) + ".",
                            ev_idx[0] if ev_idx else None))
    if any(i.kind == "contradicted" for i in issues):
        verdict = "contradicted"
    elif issues:
        verdict = "unsupported"
    elif len(content_stems(claim)) < 2 and not ce.meds and not ce.measures:
        verdict = "unchecked"
    else:
        verdict = "supported"
    return verdict, issues, ev


def issue_dict(i: Issue) -> dict:
    return asdict(i)
