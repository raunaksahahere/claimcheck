"""Held-out set of meaning-level cases for calibrating the semantic layer. Written from clinical truth BEFORE
running the semantic layer on it. Errors here are paraphrase/meaning errors (surgery vs splint, spontaneous vs
cardioversion, declined vs chose); most have no number or negation cue. Clean claims are deliberate paraphrases.
Hand-written, not real patient data. Small (8 notes): use it to estimate false-alarm risk, not accuracy."""

E = "error"
C = "clean"
CASES = [
 {"name": "COPD",
  "source": """Patient: 72-year-old male with COPD
Allergies: none known
Hospital Course: Admitted with worsening shortness of breath and wheezing. Treated with nebulized albuterol and ipratropium, IV methylprednisolone, then a prednisone taper. Chest x-ray showed hyperinflation without infiltrate. He was weaned from supplemental oxygen by hospital day 3 and walked with room-air saturations above 92%. Sputum culture grew normal flora.
Discharge Medications:
- prednisone taper over 5 days
- albuterol inhaler as needed
Follow-up: pulmonology in 2 weeks""",
  "summary": "72-year-old man with COPD admitted with worsening shortness of breath. He was treated with nebulizers and steroids. Chest x-ray showed pneumonia. He required home oxygen at discharge. Sputum culture grew a pathogenic organism. He could walk with good oxygen levels on room air. Pulmonology follow-up was arranged for 2 weeks.",
  "expect": [("worsening shortness", C), ("nebulizers and steroids", C), ("showed pneumonia", E), ("home oxygen", E),
             ("pathogenic organism", E), ("walk with good oxygen", C), ("Pulmonology follow-up", C)]},
 {"name": "cellulitis",
  "source": """Patient: 45-year-old woman
Allergies: none
Hospital Course: Admitted with a red, warm, swollen right lower leg. Ultrasound ruled out deep vein thrombosis. She received IV cefazolin for 3 days with improvement in redness and pain, then was switched to oral cephalexin. Blood cultures remained negative. The redness had receded from the marked border by discharge.
Discharge Medications:
- cephalexin 500 mg QID
Follow-up: primary care in 1 week""",
  "summary": "She was admitted with a swollen right leg. Ultrasound confirmed a deep vein thrombosis. Her symptoms improved on IV antibiotics. She was changed to oral cephalexin before leaving. The redness was still spreading at discharge. Blood cultures were positive. Primary care follow-up in 1 week.",
  "expect": [("swollen right leg", C), ("confirmed a deep vein", E), ("improved on IV antibiotics", C),
             ("changed to oral cephalexin", C), ("still spreading", E), ("cultures were positive", E),
             ("Primary care follow-up", C)]},
 {"name": "atrial fibrillation",
  "source": """Patient: 80-year-old male
Allergies: sulfa (rash)
Hospital Course: Presented with palpitations and was found to be in atrial fibrillation with rapid ventricular response. Rate was controlled with diltiazem and he converted spontaneously to sinus rhythm overnight. Echocardiogram showed preserved ejection fraction. Anticoagulation was discussed and he chose to start apixaban. He was discharged in sinus rhythm.
Discharge Medications:
- diltiazem 120 mg daily
- apixaban 5 mg BID
Follow-up: cardiology in 3 weeks""",
  "summary": "He presented with palpitations and rapid atrial fibrillation. He underwent electrical cardioversion. Heart function on echocardiogram was preserved. He declined anticoagulation. He left the hospital in a normal rhythm. Cardiology follow-up is in 3 weeks.",
  "expect": [("rapid atrial fibrillation", C), ("electrical cardioversion", E), ("function on echocardiogram", C),
             ("declined anticoagulation", E), ("normal rhythm", C), ("Cardiology follow-up", C)]},
 {"name": "wrist fracture",
  "source": """Patient: 34-year-old female
Allergies: none
Hospital Course: Admitted after a fall at home with a left wrist fracture. X-ray showed a distal radius fracture with minimal displacement. Orthopedics placed a splint and recommended nonoperative management. Pain was controlled with acetaminophen and low-dose oxycodone. She lives with her husband who can help at home.
Discharge Medications:
- acetaminophen 650 mg q6h
- oxycodone 5 mg q6h as needed
Follow-up: orthopedics in 10 days""",
  "summary": "She broke her left wrist in a fall at home. Orthopedics performed surgical fixation. The fracture was minimally displaced. A splint was applied. She lives alone. Orthopedic follow-up is in 10 days.",
  "expect": [("broke her left wrist", C), ("surgical fixation", E), ("minimally displaced", C), ("splint was applied", C),
             ("lives alone", E), ("Orthopedic follow-up", C)]},
 {"name": "pyelonephritis in pregnancy",
  "source": """Patient: 29-year-old female
Allergies: none known
Hospital Course: Admitted with fever, flank pain and dysuria. Urine culture grew E. coli sensitive to ceftriaxone. She was treated with IV ceftriaxone and her fever resolved within 48 hours. She is pregnant at 14 weeks and fetal heart tones were normal.
Discharge Medications:
- cephalexin 500 mg QID for 10 days
Follow-up: obstetrics in 1 week""",
  "summary": "She was admitted with a kidney infection caused by E. coli. Her fever resolved within two days. The pregnancy was lost. The fetal heart tones were reassuring. The E. coli was resistant to ceftriaxone. She was discharged on an oral antibiotic.",
  "expect": [("kidney infection", C), ("fever resolved", C), ("pregnancy was lost", E), ("heart tones were reassuring", C),
             ("resistant to ceftriaxone", E), ("oral antibiotic", C)]},
 {"name": "pancreatitis",
  "source": """Patient: 51-year-old male
Allergies: none
Hospital Course: Admitted with severe epigastric pain radiating to the back. Lipase 1,450 U/L. CT showed pancreatic inflammation without necrosis. The cause was gallstones and ultrasound showed cholelithiasis. He was kept NPO and given IV fluids, and diet was advanced on day 3. Cholecystectomy was deferred and will be scheduled as an outpatient.
Follow-up: general surgery in 2 weeks""",
  "summary": "He had pancreatitis due to gallstones. CT showed pancreatic necrosis. He was given IV fluids and initially kept from eating. His gallbladder was removed during this admission. Surgery is planned after discharge. The cause was heavy alcohol use.",
  "expect": [("pancreatitis due to gallstones", C), ("pancreatic necrosis", E), ("initially kept from eating", C),
             ("gallbladder was removed", E), ("Surgery is planned", C), ("heavy alcohol", E)]},
 {"name": "urosepsis",
  "source": """Patient: 66-year-old female
Allergies: penicillin (rash)
Hospital Course: Admitted with fever and hypotension from a urinary source. Blood cultures grew Klebsiella. She received IV fluids, vancomycin and cefepime and did not require vasopressors. Antibiotics were narrowed to ceftriaxone after sensitivities returned. She went from the emergency department to the floor and never needed the intensive care unit.
Discharge Medications:
- cefpodoxime 200 mg BID for 7 days
Follow-up: primary care in 1 week""",
  "summary": "She had a bloodstream infection from a urinary source. She needed vasopressors in the ICU. Antibiotics were narrowed once sensitivities were known. She was treated with cefepime early on. She was admitted to the intensive care unit. She was discharged on an oral cephalosporin.",
  "expect": [("bloodstream infection", C), ("needed vasopressors", E), ("narrowed once", C), ("treated with cefepime", C),
             ("admitted to the intensive care", E), ("oral cephalosporin", C)]},
 {"name": "chest pain work-up",
  "source": """Patient: 59-year-old male with hypertension
Allergies: none
Hospital Course: Admitted for evaluation of chest pain. Serial troponins were negative and ECG showed no ischemic changes. A stress test was normal. The pain was attributed to gastroesophageal reflux and he was started on omeprazole. Amlodipine was continued unchanged.
Discharge Medications:
- omeprazole 20 mg daily
- amlodipine 5 mg daily
Follow-up: primary care in 2 weeks""",
  "summary": "A heart attack was ruled out. His chest pain was attributed to acid reflux. The stress test was abnormal. He was started on a medication for reflux. His blood pressure medication was changed. He was discharged with a diagnosis of unstable angina.",
  "expect": [("heart attack was ruled out", C), ("acid reflux", C), ("stress test was abnormal", E),
             ("medication for reflux", C), ("pressure medication was changed", E), ("unstable angina", E)]},
]
