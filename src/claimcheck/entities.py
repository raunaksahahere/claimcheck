"""Rule-based extraction of clinically critical entities from a sentence."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MEDS = """acetaminophen paracetamol aspirin ibuprofen naproxen diclofenac ketorolac celecoxib tramadol morphine oxycodone
hydrocodone fentanyl codeine gabapentin pregabalin metformin insulin glipizide glimepiride glyburide sitagliptin
linagliptin empagliflozin dapagliflozin canagliflozin liraglutide semaglutide pioglitazone lisinopril enalapril
ramipril captopril losartan valsartan irbesartan candesartan olmesartan amlodipine nifedipine diltiazem verapamil
metoprolol atenolol carvedilol bisoprolol propranolol labetalol nebivolol hydrochlorothiazide chlorthalidone
furosemide torsemide bumetanide spironolactone eplerenone hydralazine clonidine isosorbide nitroglycerin digoxin
amiodarone sotalol flecainide warfarin heparin enoxaparin apixaban rivaroxaban dabigatran edoxaban clopidogrel
ticagrelor prasugrel atorvastatin simvastatin rosuvastatin pravastatin lovastatin ezetimibe levothyroxine
methimazole prednisone prednisolone methylprednisolone dexamethasone hydrocortisone amoxicillin ampicillin
penicillin cephalexin cefazolin ceftriaxone cefepime azithromycin clarithromycin doxycycline minocycline
ciprofloxacin levofloxacin moxifloxacin vancomycin linezolid clindamycin metronidazole trimethoprim sulfamethoxazole
nitrofurantoin meropenem piperacillin tazobactam gentamicin fluconazole acyclovir valacyclovir oseltamivir
omeprazole pantoprazole esomeprazole famotidine ondansetron metoclopramide sertraline fluoxetine citalopram
escitalopram paroxetine venlafaxine duloxetine bupropion mirtazapine trazodone amitriptyline quetiapine olanzapine
risperidone aripiprazole haloperidol lithium lorazepam diazepam alprazolam clonazepam zolpidem levetiracetam
phenytoin carbamazepine valproate lamotrigine topiramate albuterol ipratropium tiotropium montelukast
fluticasone budesonide salbutamol allopurinol colchicine tamsulosin finasteride oxybutynin sildenafil tamoxifen
anastrozole methotrexate hydroxychloroquine azathioprine tacrolimus mycophenolate cyclosporine potassium
magnesium calcium folic""".split()

ALIASES = {"tylenol": "acetaminophen", "paracetamol": "acetaminophen", "coumadin": "warfarin",
           "lasix": "furosemide", "asa": "aspirin", "glucophage": "metformin", "lipitor": "atorvastatin",
           "plavix": "clopidogrel", "eliquis": "apixaban", "xarelto": "rivaroxaban", "zocor": "simvastatin",
           "norvasc": "amlodipine", "zestril": "lisinopril", "lopressor": "metoprolol", "synthroid": "levothyroxine",
           "salbutamol": "albuterol", "advil": "ibuprofen", "motrin": "ibuprofen"}

_SUFFIXES = ("pril|sartan|olol|dipine|statin|mycin|cillin|cycline|floxacin|azole|prazole|tidine|formin|gliptin|"
             "glitazone|parin|xaban|oxetine|zepam|zolam|triptan|setron|gliflozin|glutide")
_MED_RE = re.compile(
    r"\b(" + "|".join(sorted(map(re.escape, list(MEDS) + list(ALIASES)), key=len, reverse=True)) + r")\b"
    r"|\b([a-z]{3,}(?:" + _SUFFIXES + r"))\b", re.I)

DOSE_UNITS = {"mg", "mcg", "g", "ml", "unit", "iu", "meq", "mg/kg"}
_UNIT_NORM = {"µg": "mcg", "units": "unit", "u": "unit", "wks": "week", "wk": "week", "hrs": "hour", "hr": "hour",
              "mins": "minute", "min": "minute", "yrs": "year", "yr": "year", "mos": "month", "mo": "month"}

_QTY_RE = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*(mg/kg|mg/dl|g/dl|mmol/l|meq/l|mcg|µg|mg|g|ml|l|units?|iu|meq|mmol|mmhg|bpm|%|kg|cm|mm|"
    r"days?|weeks?|wks?|months?|mos?|years?|yrs?|hours?|hrs?|minutes?|mins?)(?![A-Za-z])", re.I)
_BARE_RE = re.compile(r"(?<![\w./-])(\d+(?:\.\d+)?)(?![\w/%-]|\.\d)")
_AGE_RE = re.compile(r"(\d{1,3})[- ]?(?:year|yr)s?[- ]?old|(\d{1,3})\s*(?:y/o|yo)\b", re.I)
_BP_RE = re.compile(r"(?<![\d/])(\d{2,3})/(\d{2,3})(?![\d/])(?:\s*mmhg)?", re.I)
_MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_DATE_RES = [
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), lambda m: (int(m[2]), int(m[3]), int(m[1]))),
    (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b"),
     lambda m: (int(m[1]), int(m[2]), int(m[3]) + (2000 if int(m[3]) < 100 else 0))),
    (re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b",
                re.I), lambda m: (_MONTHS[m[1].lower()], int(m[2]), int(m[3]) if m[3] else None)),
]

_FREQ = [
    ("prn", r"\bprn\b|\bas needed\b"),
    ("qhs", r"\bqhs\b|\bat bedtime\b|\bnightly\b|\bat night\b"),
    ("weekly", r"\bweekly\b|\bonce a week\b|\bevery week\b"),
    ("bid", r"\bbid\b|\bb\.i\.d\.?|\btwice\s+(?:a\s+|per\s+)?(?:day|daily)\b|\btwo times (?:a )?day\b|\b2x/day\b"),
    ("tid", r"\btid\b|\bt\.i\.d\.?|\bthree times (?:a )?(?:day|daily)\b|\b3x/day\b"),
    ("qid", r"\bqid\b|\bq\.i\.d\.?|\bfour times (?:a )?(?:day|daily)\b|\b4x/day\b"),
    ("daily", r"\bdaily\b|\bqd\b|\bq\.d\.?|\bonce (?:a|per) day\b|\bevery day\b|\bonce daily\b"),
]
_FREQ_RE = [(n, re.compile(p, re.I)) for n, p in _FREQ]
_QH_RE = re.compile(r"\bq\s?(\d{1,2})\s?h(?:rs?)?\b|\bevery\s+(\d{1,2})\s*hours?\b", re.I)

_STATUS = [
    ("stopped", re.compile(r"\b(stop(?:ped)?|discontinu\w*|held|hold|d/c(?:'?d|ed)?|ceased|withh[eo]ld|withheld|taken off|"
                           r"no longer (?:taking|on))\b", re.I)),
    ("started", re.compile(r"\b(start(?:ed)?|initiat\w*|began|begin|commenc\w*|new(?:ly)?)\b", re.I)),
    ("changed", re.compile(r"\b(increas\w*|decreas\w*|reduc\w*|titrat\w*|uptitrat\w*|switch\w*|adjust\w*)\b", re.I)),
    ("continued", re.compile(r"\b(continu\w*|resum\w*|maintain\w*|remains? on)\b", re.I)),
]

_NEG_PRE = re.compile(r"\b(no|not|denies|denied|denying|without|negative for|never|absent|free of|ruled out|rules out|"
                      r"no evidence of|nor|nkda)\b", re.I)
_NEG_POST = re.compile(r"\b(?:was|were|is|are)?\s*(?:absent|negative|ruled out|excluded)\b", re.I)
_SCOPE_END = re.compile(r"[.;:]|\b(?:but|however|although|except|which|though|yet)\b", re.I)


@dataclass
class Med:
    name: str
    start: int
    end: int
    dose: tuple[float, str | None] | None = None
    freq: str | None = None
    status: str | None = None
    negated: bool = False


@dataclass
class Measure:
    label: str | None
    value: float | str
    unit: str | None
    raw: str
    kind: str = "measure"  # measure | duration | date | age | bp


@dataclass
class Entities:
    meds: list[Med] = field(default_factory=list)
    measures: list[Measure] = field(default_factory=list)


def canon_med(name: str) -> str:
    n = name.lower()
    return ALIASES.get(n, n)


def norm_unit(u: str | None) -> str | None:
    if u is None:
        return None
    u = u.lower()
    u = _UNIT_NORM.get(u, u)
    if u.endswith("s") and u not in {"mmhg"} and len(u) > 3:
        u = u[:-1]
    return u


def negation_ranges(s: str) -> list[tuple[int, int]]:
    """Character ranges of s that fall inside a negation scope."""
    ranges = []
    for m in _NEG_PRE.finditer(s):
        end = m.end()
        tail = s[end:end + 90]
        cut = _SCOPE_END.search(tail)
        if cut:
            tail = tail[:cut.start()]
        ranges.append((m.start(), end + len(tail)))
    for m in _NEG_POST.finditer(s):
        ranges.append((max(0, m.start() - 30), m.start()))
    return ranges


def is_negated(pos: int, ranges: list[tuple[int, int]]) -> bool:
    return any(a <= pos < b for a, b in ranges)


def _label_before(s: str, pos: int) -> str | None:
    from .text import STOPWORDS, stem
    words = re.findall(r"[A-Za-z][A-Za-z]+", s[max(0, pos - 40):pos])
    for w in reversed(words[-3:]):
        lw = w.lower()
        if lw in STOPWORDS or lw in {"mg", "mcg", "ml", "days", "day", "weeks", "week", "dl", "mmol"}:
            continue
        return stem(lw)
    return None


def _free(consumed: list[tuple[int, int]], a: int, b: int) -> bool:
    return not any(a < y and x < b for x, y in consumed)


def extract(s: str) -> Entities:
    ents = Entities()
    consumed: list[tuple[int, int]] = []

    for rx, fn in _DATE_RES:
        for m in rx.finditer(s):
            if _free(consumed, m.start(), m.end()):
                ents.measures.append(Measure(None, fn(m), None, m.group(0), "date"))
                consumed.append((m.start(), m.end()))
    for m in _AGE_RE.finditer(s):
        if _free(consumed, m.start(), m.end()):
            ents.measures.append(Measure("age", float(m.group(1) or m.group(2)), "year", m.group(0), "age"))
            consumed.append((m.start(), m.end()))
    for m in _BP_RE.finditer(s):
        if _free(consumed, m.start(), m.end()):
            ents.measures.append(Measure("bp", f"{m.group(1)}/{m.group(2)}", "mmhg", m.group(0), "bp"))
            consumed.append((m.start(), m.end()))

    # medications
    mentions = [(m.start(), m.end(), canon_med(m.group(0))) for m in _MED_RE.finditer(s)]
    neg = negation_ranges(s)
    for i, (a, b, name) in enumerate(mentions):
        med = Med(name, a, b)
        nxt = mentions[i + 1][0] if i + 1 < len(mentions) else len(s)
        prev_end = mentions[i - 1][1] if i else 0
        tail = s[b:min(nxt, b + 80)]
        cut = re.search(r"[;]|\.(?!\d)", tail)
        if cut:
            tail = tail[:cut.start()]
        pre = s[max(prev_end, a - 30):a]
        pre = re.split(r",|;|\.|\band\b|\bbut\b|\bwhile\b", pre)[-1]
        for n, rx in _FREQ_RE:
            if rx.search(tail):
                med.freq = n
                break
        else:
            q = _QH_RE.search(tail)
            if q:
                med.freq = f"q{q.group(1) or q.group(2)}h"
        post = re.split(r",|\band\b|\bbut\b|\bwhile\b", tail[:40])[0]
        for st, rx in _STATUS:
            if rx.search(pre) or rx.search(post):
                med.status = st
                if st == "stopped":
                    break
        med.negated = is_negated(a, neg)
        ents.meds.append(med)
        consumed.append((a, b))

    def owning_med(qs: int) -> Med | None:
        best = None
        for md in ents.meds:
            if md.end <= qs and qs - md.end <= 30 and not re.search(r"[;.]\s", s[md.end:qs]):
                best = md
        return best

    for m in _QTY_RE.finditer(s):
        if not _free(consumed, m.start(), m.end()):
            continue
        val, unit = float(m.group(1)), norm_unit(m.group(2))
        raw = m.group(0)
        consumed.append((m.start(), m.end()))
        if unit in DOSE_UNITS:
            md = owning_med(m.start())
            if md and md.dose is None:
                md.dose = (val, unit)
                continue
        if unit in {"day", "week", "month", "year", "hour", "minute"}:
            days = {"day": 1, "week": 7, "month": 30, "year": 365, "hour": 1 / 24, "minute": 1 / 1440}[unit] * val
            ents.measures.append(Measure(_label_before(s, m.start()), days, "day", raw, "duration"))
        else:
            ents.measures.append(Measure(_label_before(s, m.start()), val, unit, raw))

    for m in _BARE_RE.finditer(s):
        if not _free(consumed, m.start(), m.end()):
            continue
        md = owning_med(m.start())
        if md and md.dose is None and m.start() - md.end <= 3:
            md.dose = (float(m.group(1)), None)
            consumed.append((m.start(), m.end()))
            continue
        ents.measures.append(Measure(_label_before(s, m.start()), float(m.group(1)), None, m.group(0)))
        consumed.append((m.start(), m.end()))
    return ents
