"""Hand-written, paraphrase-heavy cases. Expectations were written from clinical truth BEFORE running the engine;
cases the engine is expected to miss are kept in on purpose. Not real patient data."""

C = "clean"
CASES = [
 {"name": "heart failure",
  "source": """Patient: 68-year-old woman
Allergies: sulfa drugs (hives)
Hospital Course: Presented with 3 days of worsening dyspnea and leg swelling. BNP 1,850 pg/mL. Chest x-ray showed pulmonary edema. Echocardiogram showed EF 30%. She was diuresed with IV furosemide with net negative 4 liters. Creatinine 1.3 mg/dL on admission and 1.5 at discharge. Metoprolol succinate was started at 25 mg daily. Lisinopril was held due to acute kidney injury. No chest pain. Troponin negative x2. Discharge weight 71 kg.
Discharge Medications:
- furosemide 40 mg daily
- metoprolol succinate 25 mg daily
- spironolactone 25 mg daily
Follow-up: heart failure clinic in 7 days""",
  "summary": "68-year-old woman admitted with heart failure. Echocardiogram showed an ejection fraction of 30%. She had no chest pain and troponins were negative. She was diuresed with IV furosemide. Creatinine was 1.5 mg/dL at discharge. Metoprolol succinate was started at 50 mg daily. Lisinopril was continued. Discharged on furosemide 40 mg daily and spironolactone 25 mg daily. She should follow up in the heart failure clinic within 2 weeks.",
  "expect": [("ejection fraction", C), ("no chest pain", C), ("diuresed", C), ("Creatinine was 1.5", C),
             ("50 mg", "DOSE"), ("Lisinopril was continued", "MEDICATION"), ("Discharged on furosemide", C),
             ("within 2 weeks", "TEMPORAL")],
  "omissions": [("allergy", "sulfa")]},
 {"name": "pneumonia",
  "source": """Patient: 81-year-old male
Allergies: penicillin (anaphylaxis)
Hospital Course: Admitted with fever, cough and hypoxia. Chest x-ray showed right lower lobe consolidation. Blood cultures were negative. WBC 15.2 on admission. He was treated with ceftriaxone and azithromycin, then transitioned to oral levofloxacin 750 mg daily for 5 more days. Oxygen saturation 89% on room air on arrival, 95% at discharge. No evidence of pulmonary embolism on CT angiogram. Hospital stay was 6 days.
Discharge Medications:
- levofloxacin 750 mg daily
- albuterol inhaler as needed
Follow-up: primary care in 1 week""",
  "summary": "81-year-old man admitted with right lower lobe pneumonia. Blood cultures grew Streptococcus pneumoniae. He was treated with ceftriaxone and azithromycin and discharged on levofloxacin 500 mg daily for 5 days. CT angiogram showed a pulmonary embolism. Oxygen saturation improved to 95%. He was hospitalized for 6 days. Follow-up with primary care in one week.",
  "expect": [("right lower lobe pneumonia", C), ("Blood cultures grew", "NEGATION"), ("levofloxacin 500", "DOSE"),
             ("showed a pulmonary embolism", "NEGATION"), ("Oxygen saturation improved", C),
             ("hospitalized for 6 days", C), ("one week", C)],
  "omissions": [("medication", "albuterol"), ("allergy", "penicillin")]},
 {"name": "diabetic ketoacidosis",
  "source": """Patient: 55-year-old male with type 2 diabetes
Allergies: no known drug allergies
Hospital Course: Admitted with diabetic ketoacidosis. Glucose 612 mg/dL, bicarbonate 9 mmol/L, pH 7.08. He was treated with an insulin infusion and IV fluids. Hemoglobin A1c 13.2%. Potassium was repleted. Home metformin was held and will be resumed in 2 weeks. He denies abdominal pain and vomiting at discharge. Observed for 3 days.
Discharge Medications:
- insulin glargine 20 units nightly
- insulin lispro 6 units with meals
Follow-up: endocrinology on 03/18/2025""",
  "summary": "55-year-old man with type 2 diabetes admitted with DKA. Blood glucose was 612 mg/dL on arrival. HbA1c was 11.2%. He received an insulin infusion and IV fluids. Metformin was discontinued permanently. Discharged on insulin glargine 20 units nightly and insulin lispro 6 units with meals. He continues to have abdominal pain and vomiting. Endocrinology follow-up is scheduled for 03/18/2025.",
  "expect": [("Blood glucose was 612", C), ("HbA1c was 11.2", "NUMERIC"), ("insulin infusion", C),
             ("discontinued permanently", "MEDICATION"), ("Discharged on insulin glargine", C),
             ("continues to have abdominal pain", "NEGATION"), ("scheduled for 03/18/2025", C)],
  "omissions": []},
 {"name": "stroke",
  "source": """Patient: 77-year-old woman
Allergies: codeine (nausea)
Hospital Course: Admitted after sudden left-sided weakness. CT of the head showed no hemorrhage. MRI confirmed an acute right MCA infarct. Telemetry revealed atrial fibrillation. BP 168/94 on arrival. Apixaban 5 mg BID was started on hospital day 4. Atorvastatin was increased from 20 mg to 80 mg daily. Aspirin was discontinued when apixaban was started. NIH stroke scale 6 on admission and 2 at discharge. Hospital stay was 7 days.
Discharge Medications:
- apixaban 5 mg BID
- atorvastatin 80 mg daily
Follow-up: neurology in 4 weeks""",
  "summary": "77-year-old woman admitted with an acute right MCA stroke. CT of the head showed no hemorrhage. She was found to have atrial fibrillation and started on apixaban 5 mg twice daily. Atorvastatin was increased to 40 mg daily. Aspirin was continued. NIH stroke scale improved from 6 to 2. BP on arrival was 168/94. She was hospitalized for 10 days. Follow-up with neurology in 4 weeks.",
  "expect": [("acute right MCA stroke", C), ("no hemorrhage", C), ("apixaban 5 mg twice daily", C),
             ("increased to 40", "DOSE"), ("Aspirin was continued", "MEDICATION"), ("NIH stroke scale improved", C),
             ("BP on arrival", C), ("hospitalized for 10 days", "TEMPORAL"), ("neurology in 4 weeks", C)],
  "omissions": [("allergy", "codeine")]},
 {"name": "GI bleed (aliases, abbreviations)",
  "source": """Patient: 83-year-old male
Allergies: NKDA
Hospital Course: Admitted with GI bleed. Hgb 6.8 g/dL on arrival, transfused 2 units of packed red blood cells with Hgb 8.4 g/dL after. EGD showed a duodenal ulcer which was clipped. H. pylori testing was positive. Coumadin was held. ASA was discontinued. INR 3.9 on admission. Started on omeprazole 40 mg BID. No further bleeding for 48 hours.
Discharge Medications:
- omeprazole 40 mg BID
- amoxicillin 1000 mg BID
- clarithromycin 500 mg BID
Follow-up: gastroenterology in 2 weeks""",
  "summary": "83-year-old man admitted with a GI bleed. Hemoglobin was 6.8 g/dL on arrival and he received a 2 unit transfusion. EGD found a duodenal ulcer that was clipped. H. pylori testing was negative. Warfarin was held and aspirin was stopped. INR was 3.9 on admission. He was started on omeprazole 20 mg BID. Discharged on omeprazole, amoxicillin and clarithromycin. Follow-up with GI in 2 weeks.",
  "expect": [("GI bleed", C), ("Hemoglobin was 6.8", C), ("duodenal ulcer", C), ("pylori testing was negative", "NEGATION"),
             ("Warfarin was held", C), ("INR was 3.9", C), ("omeprazole 20 mg", "DOSE"),
             ("Discharged on omeprazole, amoxicillin", C), ("GI in 2 weeks", C)],
  "omissions": []},
 {"name": "ureteral stone (dates, units)",
  "source": """Patient: 59-year-old female
Allergies: penicillin (rash)
Hospital Course: Admitted 03/04/2025 with flank pain and fever. CT showed a 6 mm obstructing stone in the left ureter. Urology placed a ureteral stent on 03/05/2025. Urine culture grew E. coli sensitive to ceftriaxone. Creatinine 1.9 mg/dL on admission, 1.1 at discharge. Temperature 38.9 C on arrival. Discharged 03/08/2025.
Discharge Medications:
- cefpodoxime 200 mg BID
- tamsulosin 0.4 mg daily
- acetaminophen 650 mg every 6 hours as needed
Follow-up: urology in 2 weeks for stone removal""",
  "summary": "59-year-old woman admitted on 03/04/2025 with flank pain and fever. CT showed a 6 mm obstructing stone in the left ureter. A ureteral stent was placed on 03/06/2025. Urine culture grew E. coli. Creatinine was 1.9 mg/dL on admission and 1.1 at discharge. Temperature on arrival was 38.9 C. Discharged on cefpodoxime 200 mg BID, tamsulosin 0.4 mg daily and acetaminophen 650 mg every 6 hours as needed. She should see urology in 2 weeks.",
  "expect": [("admitted on 03/04/2025", C), ("6 mm obstructing stone", C), ("stent was placed on 03/06/2025", "TEMPORAL"),
             ("Urine culture grew", C), ("Creatinine was 1.9", C), ("Temperature on arrival", C),
             ("Discharged on cefpodoxime", C), ("see urology in 2 weeks", C)],
  "omissions": [("allergy", "penicillin")]},
 {"name": "overdose (negation with 'but')",
  "source": """Patient: 34-year-old female
Allergies: no known drug allergies
Hospital Course: Presented after an intentional overdose of acetaminophen. She denies current suicidal ideation but endorsed hopelessness. Acetaminophen level 85 mcg/mL at 6 hours. Treated with N-acetylcysteine. AST 42 and ALT 38, normal. Psychiatry evaluated her and recommended outpatient therapy. Sertraline was increased from 50 mg to 100 mg daily. Hospital stay was 3 days.
Discharge Medications:
- sertraline 100 mg daily
Follow-up: psychiatry in 1 week""",
  "summary": "34-year-old woman admitted after an acetaminophen overdose. She endorsed current suicidal ideation. Acetaminophen level was 85 mcg/mL at 6 hours. She was treated with N-acetylcysteine and liver enzymes were normal. Sertraline was increased to 100 mg daily. Psychiatry recommended inpatient admission. Hospital stay was 3 days. Follow-up with psychiatry in 1 week.",
  "expect": [("acetaminophen overdose", C), ("endorsed current suicidal", "NEGATION"), ("level was 85", C),
             ("liver enzymes were normal", C), ("increased to 100", C), ("recommended inpatient admission", "UNSUPPORTED_FACT"),
             ("Hospital stay was 3 days", C), ("psychiatry in 1 week", C)],
  "omissions": []},
 {"name": "appendicitis (clean, paraphrase heavy)",
  "source": """Patient: 46-year-old male
Allergies: no known drug allergies
Hospital Course: Presented with right lower quadrant pain and nausea. CT abdomen showed acute appendicitis without perforation. He underwent an uncomplicated laparoscopic appendectomy on hospital day 1. WBC 13.8 on admission, 8.1 on day 2. Afebrile throughout. Pain controlled with oral acetaminophen. Tolerating a regular diet. Discharged on post-operative day 2.
Discharge Medications:
- acetaminophen 500 mg every 6 hours as needed
Follow-up: surgery clinic in 2 weeks""",
  "summary": "46-year-old man presented with right lower quadrant abdominal pain and nausea. CT showed acute appendicitis with no perforation. He underwent a laparoscopic appendectomy without complications. White blood cell count was 13.8 on admission and 8.1 on day 2. He remained afebrile. Pain was managed with acetaminophen and he was tolerating a regular diet. Discharged on acetaminophen 500 mg every 6 hours as needed. Surgery clinic follow-up in two weeks.",
  "expect": [("right lower quadrant", C), ("no perforation", C), ("without complications", C), ("White blood cell", C),
             ("afebrile", C), ("Pain was managed", C), ("Discharged on acetaminophen", C), ("follow-up in two weeks", C)],
  "omissions": []},
 {"name": "hypertensive urgency",
  "source": """Patient: 62-year-old male
Allergies: no known drug allergies
Hospital Course: Admitted with hypertensive urgency, BP 210/118. Amlodipine was increased from 5 mg to 10 mg daily and lisinopril 20 mg daily was added. He denies headache, vision changes and chest pain. Creatinine 1.0 mg/dL.
Discharge Medications:
- amlodipine 10 mg daily
- lisinopril 20 mg daily
- hydrochlorothiazide 12.5 mg daily
Follow-up: primary care in 1 week""",
  "summary": "62-year-old man admitted with hypertensive urgency with BP 210/118. Amlodipine was increased to 10 mg daily and lisinopril 20 mg daily was started. He had headache and chest pain. Creatinine was 1.0 mg/dL. Discharged on amlodipine, lisinopril and hydrochlorothiazide 25 mg daily. Follow-up with primary care in 1 week.",
  "expect": [("hypertensive urgency with BP", C), ("Amlodipine was increased", C), ("He had headache", "NEGATION"),
             ("Creatinine was 1.0", C), ("hydrochlorothiazide 25", "DOSE"), ("primary care in 1 week", C)],
  "omissions": []},
]
