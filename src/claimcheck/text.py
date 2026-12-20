"""Segmentation and tokenization."""
from __future__ import annotations

import re
from dataclasses import dataclass

ABBREV = {"dr", "mr", "mrs", "ms", "vs", "approx", "pt", "st", "no", "e.g", "i.e", "q.d", "b.i.d", "t.i.d",
          "q.i.d", "p.o", "p.r.n", "s.p", "c.f"}

STOPWORDS = set("""a an the and or of to in on at for with by from as is are was were be been being it its this
that these those he she they his her their there then than but if so such also up out into over after before
during while had has have did does do not no per via about without within had given status patient pt""".split())

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.\-/'][a-z0-9]+)*")


@dataclass
class Span:
    text: str
    start: int
    end: int


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def stem(tok: str) -> str:
    if len(tok) > 5 and tok.endswith("ies"):
        return tok[:-3] + "y"
    for suf in ("ing", "ed", "es", "s"):
        if len(tok) > len(suf) + 3 and tok.endswith(suf):
            return tok[: -len(suf)]
    return tok


ABBR = {"ef": "ejection fraction", "lvef": "ejection fraction", "wbc": "white blood cell", "hgb": "hemoglobin",
        "hb": "hemoglobin", "bp": "blood pressure", "hba1c": "hemoglobin a1c", "a1c": "hemoglobin a1c",
        "gi": "gastrointestinal", "egd": "endoscopy", "inr": "inr", "dka": "diabetic ketoacidosis",
        "ckd": "chronic kidney disease", "aki": "acute kidney injury", "chf": "heart failure", "hf": "heart failure",
        "copd": "chronic obstructive pulmonary disease", "uti": "urinary tract infection", "pcp": "primary care",
        "cr": "creatinine", "k": "potassium", "na": "sodium", "bun": "urea nitrogen", "htn": "hypertension",
        "dm": "diabetes", "mi": "myocardial infarction", "pe": "pulmonary embolism", "cva": "stroke",
        "ct": "ct", "mri": "mri", "afib": "atrial fibrillation", "af": "atrial fibrillation"}


def expand_abbr(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for t in tokens:
        out.extend(ABBR.get(t, t).split())
    return out


def content_stems(text: str) -> list[str]:
    out = []
    for t in expand_abbr(tokenize(text)):
        if t in STOPWORDS or len(t) < 3 or t.replace(".", "").isdigit():
            continue
        out.append(stem(t))
    return out


_BULLET_RE = re.compile(r"^\s*(?:[-*\u2022]+|\d{1,2}[.)])\s+")


def _boundaries(text: str) -> list[tuple[int, int]]:
    """Return raw (start, end) segments split on newline, ';' and sentence-final punctuation."""
    segs: list[tuple[int, int]] = []
    start, i, n = 0, 0, len(text)
    while i < n:
        c = text[i]
        cut = False
        if c in "\n;":
            cut = True
        elif c in ".!?" and (i + 1 >= n or text[i + 1].isspace()):
            word = re.findall(r"[A-Za-z.]+$", text[start:i])
            w = (word[0] if word else "").strip(".").lower()
            nxt = text[i + 1:i + 3].strip()
            is_list_num = bool(re.fullmatch(r"\d{1,2}", text[start:i].strip()))
            if is_list_num or len(w) == 1:
                cut = False
            elif c == "." and w in ABBREV and nxt[:1].isupper() is False:
                cut = False
            elif c == "." and w in {"dr", "mr", "mrs", "ms", "pt", "st", "vs"}:
                cut = False
            else:
                cut = True
        if cut:
            segs.append((start, i + 1 if c not in "\n" else i))
            start = i + 1
        i += 1
    if start < n:
        segs.append((start, n))
    return segs


def split_sentences(text: str) -> list[Span]:
    """Split into sentence/clause spans keeping character offsets. Decimals and common abbreviations survive."""
    spans: list[Span] = []
    for s, e in _boundaries(text):
        seg = text[s:e]
        b = _BULLET_RE.match(seg)
        if b:
            s += b.end()
            seg = text[s:e]
        lead = len(seg) - len(seg.lstrip())
        seg_t = seg.strip()
        if seg_t.endswith(";"):
            seg_t = seg_t[:-1].rstrip()
        if not seg_t:
            continue
        spans.append(Span(seg_t, s + lead, s + lead + len(seg_t)))
    return spans
