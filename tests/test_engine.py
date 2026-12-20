from claimcheck import check
from claimcheck.entities import extract
from claimcheck.text import split_sentences

SRC = """Patient: 72-year-old male
Allergies: penicillin (rash)
Hospital Course: Admitted with pneumonia. Denies chest pain. Creatinine 1.8 mg/dL on admission. Metoprolol was stopped due to bradycardia. Hospital stay was 5 days.
Discharge Medications:
- lisinopril 10 mg daily
- metformin 500 mg BID
- atorvastatin 40 mg nightly
Follow-up: primary care in 2 weeks"""


def issues(summary, src=SRC):
    r = check(src, summary)
    return r, [(i["type"], i["kind"]) for c in r["claims"] for i in c["issues"]]


def test_splitter_keeps_decimals_and_abbreviations():
    t = "Creatinine 1.4 mg/dL. Dr. Lee saw him. H. pylori was positive. E. coli grew."
    assert [s.text for s in split_sentences(t)] == [
        "Creatinine 1.4 mg/dL.", "Dr. Lee saw him.", "H. pylori was positive.", "E. coli grew."]


def test_spans_index_into_original_text():
    t = "- Follow-up in 2 weeks\n1. Stop metformin; start insulin."
    for s in split_sentences(t):
        assert t[s.start:s.end] == s.text


def test_extract_med_dose_freq_status():
    m = extract("Metformin 500 mg twice daily was stopped.").meds[0]
    assert (m.name, m.dose, m.freq, m.status) == ("metformin", (500.0, "mg"), "bid", "stopped")


def test_status_does_not_leak_between_meds():
    meds = extract("Lisinopril was held and metformin was continued.").meds
    assert [m.status for m in meds] == ["stopped", "continued"]


def test_faithful_summary_has_no_issues():
    r, iss = issues("72-year-old male admitted with pneumonia. He denies chest pain. Discharged on lisinopril 10 mg daily "
                    "and metformin 500 mg twice daily. Metoprolol was stopped due to bradycardia. Allergic to penicillin. "
                    "Atorvastatin 40 mg nightly. Follow-up in 2 weeks.")
    assert iss == [] and r["omissions"] == [] and r["summary"]["risk"] == "none"


def test_dose_error_is_critical_contradiction():
    r, iss = issues("Discharged on lisinopril 20 mg daily.")
    assert ("DOSE", "contradicted") in iss
    assert r["summary"]["risk"] == "high"


def test_frequency_error():
    assert ("DOSE", "contradicted") in issues("Metformin 500 mg once daily.")[1]


def test_fabricated_medication():
    assert ("MEDICATION", "unsupported") in issues("Discharged on sertraline 50 mg daily.")[1]


def test_stopped_med_reported_continued():
    assert ("MEDICATION", "contradicted") in issues("Metoprolol was continued.")[1]


def test_numeric_and_temporal_errors():
    _, iss = issues("Creatinine was 2.4 mg/dL on admission. Hospital stay was 9 days. Follow-up in 6 weeks.")
    assert ("NUMERIC", "contradicted") in iss and iss.count(("TEMPORAL", "contradicted")) == 2


def test_negation_flip():
    assert ("NEGATION", "contradicted") in issues("He reports chest pain.")[1]


def test_nkda_contradiction_and_no_duplicate_omission():
    r, iss = issues("No known drug allergies.")
    assert ("NEGATION", "contradicted") in iss
    assert not [o for o in r["omissions"] if o["category"] == "allergy"]


def test_unsupported_fact():
    assert ("UNSUPPORTED_FACT", "unsupported") in issues("An echocardiogram showed mild mitral regurgitation.")[1]


def test_omissions_found():
    r = check(SRC, "72-year-old male admitted with pneumonia. Discharged on lisinopril 10 mg daily.")
    got = {(o["category"], o["item"]) for o in r["omissions"]}
    assert {("medication", "metformin"), ("medication", "atorvastatin"), ("allergy", "penicillin")} <= got


def test_alias_resolution():
    src = "Hospital Course: Coumadin was held. ASA was discontinued."
    r = check(src, "Warfarin was held and aspirin was stopped.")
    assert r["summary"]["supported"] == 1


def test_report_shape_and_evidence():
    r = check(SRC, "Discharged on lisinopril 20 mg daily.")
    c = r["claims"][0]
    assert {"text", "start", "end", "verdict", "issues", "evidence"} <= set(c)
    assert any("lisinopril" in e["text"] for e in c["evidence"])
