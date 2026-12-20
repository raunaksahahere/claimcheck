"""Synthetic discharge notes + summaries with labelled injected errors (for evaluation only).

Templated and in-distribution: scores on this data are optimistic and are NOT a clinical validation.
"""
from __future__ import annotations

import random

DRUGS = {  # name: (doses, freqs, unit)
    "lisinopril": ([5, 10, 20, 40], ["daily"], "mg"), "metformin": ([500, 850, 1000], ["bid"], "mg"),
    "atorvastatin": ([10, 20, 40, 80], ["qhs", "daily"], "mg"), "amlodipine": ([2.5, 5, 10], ["daily"], "mg"),
    "metoprolol": ([25, 50, 100], ["bid"], "mg"), "furosemide": ([20, 40, 80], ["daily"], "mg"),
    "apixaban": ([2.5, 5], ["bid"], "mg"), "warfarin": ([2, 5, 7.5], ["daily"], "mg"),
    "levothyroxine": ([50, 75, 100, 125], ["daily"], "mcg"), "omeprazole": ([20, 40], ["daily"], "mg"),
    "prednisone": ([10, 20, 40], ["daily"], "mg"), "losartan": ([25, 50, 100], ["daily"], "mg"),
    "carvedilol": ([3.125, 6.25, 12.5, 25], ["bid"], "mg"), "spironolactone": ([25, 50], ["daily"], "mg"),
    "gabapentin": ([100, 300, 600], ["tid"], "mg"), "sertraline": ([50, 100], ["daily"], "mg"),
    "amoxicillin": ([500, 875], ["bid", "tid"], "mg"), "doxycycline": ([100, 200], ["bid"], "mg"),
    "clopidogrel": ([75], ["daily"], "mg"), "aspirin": ([81, 325], ["daily"], "mg"),
}
FREQ_PHRASES = {"daily": ["daily", "once daily"], "bid": ["BID", "twice daily"], "tid": ["TID", "three times daily"],
                "qhs": ["nightly", "at bedtime"]}
FREQ_SWAP = {"daily": "bid", "bid": "daily", "tid": "bid", "qhs": "bid"}
DX = ["community-acquired pneumonia", "congestive heart failure exacerbation", "COPD exacerbation",
      "urinary tract infection", "atrial fibrillation with rapid ventricular response", "diabetic ketoacidosis",
      "lower extremity cellulitis", "acute kidney injury", "hypertensive urgency", "viral gastroenteritis",
      "asthma exacerbation"]
SYMPTOMS = ["chest pain", "shortness of breath", "fever", "nausea", "vomiting", "syncope", "hemoptysis", "dysuria"]
STOP_REASONS = ["bradycardia", "hypotension", "elevated creatinine", "gastrointestinal bleeding"]
ALLERGENS = ["penicillin", "sulfamethoxazole", "codeine", "ibuprofen", "morphine"]
SPECIALTIES = ["primary care", "cardiology", "nephrology", "pulmonology", "endocrinology"]
FABRICATED = [
    "An echocardiogram showed mild mitral regurgitation.",
    "MRI of the brain demonstrated a small chronic infarct.",
    "Blood cultures grew Staphylococcus aureus.",
    "Renal ultrasound revealed mild hydronephrosis.",
    "A colonoscopy was performed and a polyp was removed.",
    "He received a blood transfusion of two units.",
    "A biopsy of the lesion was sent to pathology.",
    "Physical therapy evaluated her and recommended a walker.",
]
LABS = [("creatinine", "mg/dL", 0.6, 3.5, 1), ("hemoglobin", "g/dL", 7.0, 15.0, 1),
        ("potassium", "mmol/L", 3.0, 5.8, 1), ("ejection fraction", "%", 20, 60, 0)]


def _num(rng, lo, hi, nd):
    return round(rng.uniform(lo, hi), nd) if nd else int(rng.uniform(lo, hi))


def _fmt(x) -> str:
    return f"{x:g}"


def _med_phrase(name, dose, freq, unit, rng) -> str:
    return f"{name} {_fmt(dose)} {unit} {rng.choice(FREQ_PHRASES[freq])}"


def generate_case(rng: random.Random) -> dict:
    age, male = rng.randint(38, 92), rng.random() < 0.5
    he = "He" if male else "She"
    sex = "male" if male else "female"
    dx = rng.choice(DX)
    stay = rng.randint(2, 12)
    fu_weeks, fu_spec = rng.randint(1, 8), rng.choice(SPECIALTIES)
    allergy = rng.choice(ALLERGENS) if rng.random() < 0.7 else None
    denied = rng.sample(SYMPTOMS, 2)
    labs = []
    for name, unit, lo, hi, nd in rng.sample(LABS, 2):
        labs.append((name, unit, _num(rng, lo, hi, nd)))
    bp = (rng.randint(100, 190), rng.randint(60, 105))
    names = rng.sample(list(DRUGS), 5)
    dmeds, stopped = names[:rng.randint(3, 4)], names[4]
    meds = []
    for n in dmeds:
        doses, freqs, unit = DRUGS[n]
        meds.append({"name": n, "dose": rng.choice(doses), "freq": rng.choice(freqs), "unit": unit})
    stop_reason = rng.choice(STOP_REASONS)

    src = [f"Patient: {age}-year-old {sex}",
           f"Allergies: {allergy} (rash)" if allergy else "Allergies: no known drug allergies",
           f"Hospital Course: Admitted with {dx}. Denies {denied[0]} and {denied[1]}. "
           + " ".join(f"{n.capitalize()} {_fmt(v)} {u} on admission." for n, u, v in labs)
           + f" Blood pressure {bp[0]}/{bp[1]} mmHg on arrival. {stopped.capitalize()} was stopped due to {stop_reason}."
           f" Hospital stay was {stay} days.",
           "Discharge Medications:"]
    src += [f"- {_med_phrase(m['name'], m['dose'], m['freq'], m['unit'], rng)}" for m in meds]
    src += [f"Follow-up: {fu_spec} in {fu_weeks} weeks"]
    source = "\n".join(src)

    S = []  # (text, label, meta)
    S.append((rng.choice([f"{age}-year-old {sex} admitted with {dx}.",
                          f"This {age}-year-old {sex} presented with {dx}."]), "clean", {}))
    S.append((rng.choice([f"{he} denied {denied[0]} and {denied[1]}.", f"No {denied[0]} or {denied[1]} was reported."]),
              "clean", {"kind": "neg"}))
    for n, u, v in labs:
        S.append((rng.choice([f"Admission {n} was {_fmt(v)} {u}.", f"{n.capitalize()} on admission measured {_fmt(v)} {u}."]),
                  "clean", {"kind": "lab", "name": n, "unit": u, "val": v}))
    S.append((f"Blood pressure on arrival was {bp[0]}/{bp[1]} mmHg.", "clean", {"kind": "bp"}))
    S.append((rng.choice([f"{stopped.capitalize()} was stopped due to {stop_reason}.",
                          f"{stopped.capitalize()} was held because of {stop_reason}."]), "clean",
              {"kind": "stopped", "name": stopped, "reason": stop_reason}))
    S.append((rng.choice([f"Hospital stay lasted {stay} days.", f"{he} was hospitalized for {stay} days."]), "clean",
              {"kind": "stay"}))
    for m in meds:
        S.append((rng.choice([f"Discharged on {_med_phrase(m['name'], m['dose'], m['freq'], m['unit'], rng)}.",
                              f"{m['name'].capitalize()} {_fmt(m['dose'])} {m['unit']} "
                              f"{rng.choice(FREQ_PHRASES[m['freq']])} was continued at discharge."]), "clean",
                  {"kind": "med", **m}))
    S.append((f"Allergic to {allergy}." if allergy else "No known drug allergies.", "clean",
              {"kind": "allergy", "allergen": allergy}))
    S.append((f"Follow-up with {fu_spec} in {fu_weeks} weeks.", "clean", {"kind": "fu", "spec": fu_spec}))

    sents = [list(x) for x in S]
    omitted: list[dict] = []
    n_err = rng.choices([0, 1, 2, 3], weights=[3, 3, 3, 2])[0]
    types = rng.sample(["DOSE", "MEDICATION", "NUMERIC", "TEMPORAL", "NEGATION", "UNSUPPORTED_FACT", "OMISSION"], n_err)
    for t in types:
        if t == "UNSUPPORTED_FACT":
            sents.insert(rng.randint(1, len(sents)), [rng.choice(FABRICATED), t, {}])
            continue
        cand = {"DOSE": ["med"], "MEDICATION": ["med", "stopped"], "NUMERIC": ["lab", "bp"],
                "TEMPORAL": ["fu", "stay"], "NEGATION": ["neg", "allergy"], "OMISSION": ["med", "allergy"]}[t]
        pool = [s for s in sents if s[1] == "clean" and s[2].get("kind") in cand
                and not (t in {"OMISSION", "NEGATION"} and s[2].get("kind") == "allergy" and not s[2].get("allergen"))]
        if not pool:
            continue
        s = rng.choice(pool)
        m, kind = s[2], s[2]["kind"]
        if t == "DOSE":
            doses, _, unit = DRUGS[m["name"]]
            alt = [d for d in doses if d != m["dose"]]
            if alt and rng.random() < 0.75:
                s[0] = f"Discharged on {_med_phrase(m['name'], rng.choice(alt), m['freq'], unit, rng)}."
            else:
                s[0] = f"Discharged on {m['name']} {_fmt(m['dose'])} {unit} {rng.choice(FREQ_PHRASES[FREQ_SWAP[m['freq']]])}."
        elif t == "MEDICATION" and kind == "med":
            other = rng.choice([d for d in DRUGS if d not in names])
            omitted.append({"category": "medication", "item": m["name"]})
            doses, freqs, unit = DRUGS[other]
            s[0] = f"Discharged on {_med_phrase(other, rng.choice(doses), rng.choice(freqs), unit, rng)}."
        elif t == "MEDICATION":
            s[0] = f"{m['name'].capitalize()} was continued throughout the admission."
        elif t == "NUMERIC" and kind == "lab":
            lo, hi = (m["val"] * 0.5, m["val"] * 0.75) if rng.random() < 0.5 else (m["val"] * 1.3, m["val"] * 1.8)
            if m["unit"] == "%":
                lo, hi = (m["val"] * 0.5, m["val"] * 0.75) if m["val"] > 35 else (m["val"] * 1.5, m["val"] * 1.9)
            new = round(rng.uniform(lo, hi), 1 if isinstance(m["val"], float) else 0)
            new = int(new) if not isinstance(m["val"], float) else new
            if new == m["val"]:
                new = m["val"] + (2 if not isinstance(m["val"], float) else 0.7)
            s[0] = f"Admission {m['name']} was {_fmt(new)} {m['unit']}."
        elif t == "NUMERIC":
            s[0] = f"Blood pressure on arrival was {bp[0] + rng.choice([-30, -20, 25, 35])}/{bp[1]} mmHg."
        elif t == "TEMPORAL" and kind == "fu":
            w = rng.choice([x for x in range(1, 13) if x != fu_weeks])
            s[0] = f"Follow-up with {fu_spec} in {w} weeks."
        elif t == "TEMPORAL":
            d = rng.choice([x for x in range(1, 15) if x != stay])
            s[0] = f"Hospital stay lasted {d} days."
        elif t == "NEGATION" and kind == "neg":
            s[0] = f"{he} reported {denied[0]} and {denied[1]}."
        elif t == "NEGATION":
            s[0] = "No known drug allergies."
        elif t == "OMISSION":
            sents.remove(s)
            omitted.append({"category": "allergy" if kind == "allergy" else "medication",
                            "item": m["allergen"] if kind == "allergy" else m["name"]})
            continue
        s[1] = t
    summary = " ".join(x[0] for x in sents)
    return {"source": source, "summary": summary,
            "sentences": [{"text": x[0], "label": x[1]} for x in sents], "omitted": omitted}


def generate_dataset(n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    return [generate_case(rng) for _ in range(n)]
