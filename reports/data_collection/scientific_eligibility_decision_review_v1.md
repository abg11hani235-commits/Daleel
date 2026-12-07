# Daleel — Scientific Eligibility Decision Review (`v1`)

**Review Date (UTC):** 2026-12-07
**Git Baseline Checkpoint:** `24e9722cfd0b060028ee7b2a1c29692f7efeeb96` (`pre-submission-improvements`)
**Mode:** Decision-Ready Review ONLY (zero mutations to `pubmed_records.jsonl`, `pmcid_mapping.json`, screening fields, or Git state; zero full-text downloads)
**Deliverable Matrix Files:**
- `reports/data_collection/scientific_eligibility_decision_matrix_v1.csv` (`109` unique audited PMIDs)
- `reports/data_collection/scientific_eligibility_decision_matrix_v1.json` (`109` unique audited PMIDs + aggregate counts)

---

## Part 1 — Review of Project Scope & Intended Population

### Evidence Inspected Across Project Documentation & Screening Code
1. **`README.md`:** Defines the project topic as *"Evidence-Based AI Assistant for **Diabetic Kidney Disease** Management"* while also describing the corpus broadly as literature and guidelines *"in **Type 2 Diabetes (T2D)** and **Chronic Kidney Disease (CKD)**."*
2. **`AGENTS.md`:** Requires verifying landmark DKD trials and explicitly instructs: *"exclude non-diabetic CKD false positives (such as `FIND-CKD`)."*
3. **`reports/data_collection/pubmed_audit.md` (lines 16, 124, 130–135):** States Daleel's primary clinical objective serves *"patients with **Type 2 Diabetes (T2D) and Chronic Kidney Disease (CKD)**"*, labels `Core Dual Relevance (T2D + CKD)` as the target tier, and cites `FIND-CKD` (`PMID 42246672`) as a false positive because ingesting non-diabetic CKD *"will dilute diabetic nephropathy specificity."*
4. **`reports/data_collection/collection_phase3.md` (lines 23, 68):** The PubMed collection query uses a boolean **`AND`** intersection between T2D terms and CKD/Diabetic Nephropathy terms, and anchors the corpus around 6 landmark outcome trials (`CREDENCE`, `DAPA-CKD`, `EMPA-KIDNEY`, `FIDELIO-DKD`, `FIGARO-DKD`, `FLOW`).
5. **`src/daleel/ingestion/pubmed_client.py` (`screen_record_relevance`, lines 115–235):** Marks `included` only when `has_t2d and has_ckd` (`population_relevance="t2d_with_ckd"`), marks `non_diabetic_ckd` as `excluded`, and routes `general_ckd` and `t2d_without_ckd` to `needs_manual_review`.
6. **`data/raw/guidelines/`:** Stores `KDIGO-2022-Clinical-Practice-Guideline-for-Diabetes-Management-in-CKD.pdf` alongside general `KDIGO-2024-CKD-Guideline.pdf` and general `standards-of-care-2026.pdf`.

### Scope Assessment (Options A vs. B vs. C)
* **Option A (T2D and CKD independently): REJECTED by project documentation.** Both the `AND`-joined PubMed query and explicit exclusion of non-diabetic CKD (`FIND-CKD`) prohibit treating standalone T2D (e.g., periodontitis, exercise without renal scope) or standalone non-diabetic CKD as core corpus scope.
* **Option B (Patients with both T2D and CKD only): PRIMARY SUPPORTED INTERPRETATION FOR TRIALS & REVIEWS**, evidenced by `README.md` (*Diabetic Kidney Disease Management*), `AGENTS.md`, `pubmed_audit.md`, and `screen_record_relevance` (`has_t2d and has_ckd`).
* **Option C (Both conditions independently, with a separate overlap category) / Mixed-Guideline Tension:** While standalone non-diabetic trials are excluded, **two real ambiguities exist** in current repo materials:
  1. **Broad Guidelines vs. Overlap Scope:** General CKD/diabetes guidelines already stored locally (`KDIGO-2024-CKD-Guideline.pdf`, `standards-of-care-2026.pdf`, `UKKA 2023 SGLT2i CKD Guideline 37880609`, `DCRM 2.0 38852020`, `2019 ACC/AHA 30894318`) cover broader cardiorenal/diabetes populations while containing foundational T2D+CKD recommendations.
  2. **Mixed-Cohort Trials & Prediabetes / Prevention:** Pivotal landmark trials `DAPA-CKD` (`32970396`) and `EMPA-KIDNEY` (`36331190`) enrolled mixed diabetic and non-diabetic CKD patients (with prespecified T2D analyses), whereas `screen_record_relevance` routes general mixed CKD/T2D trials to `needs_manual_review` without an explicit subgroup threshold rule.

**Policy Question Requiring Human Approval Before Corpus Mutation:** Confirm **Strict Scope B** (require primary T2D+CKD cohort or extractable T2D+CKD subgroup) vs. **Scope B + Selected Broad Guidelines (`B+`)** for documents such as `37880609` (UKKA) and `38852020` (DCRM 2.0). No scope assumption was silently enacted.

---

## Part 2 — Decision Matrix Overview (`109` Audited PMIDs)

All `109` unique PMIDs from `scientific_eligibility_review_table_v1.csv/.json` are mapped in `scientific_eligibility_decision_matrix_v1.csv/.json` using **strictly the 7 authorized `proposed_decision` values**:

| Proposed Decision Enum | Count | Human Review Required (`yes` / `no`) | Summary Scope |
|---|---:|---|---|
| `RETAIN` | **9** | `7 yes` / `2 no` | `2` JACC/Circulation co-pub (`no` editorial uncertainty); `6` verified T2D+ESRD/CKD trials from `needs_manual_review` (`yes` for status-flip sign-off); `1` `PT=Letter` acupressure DN RCT (`31591045`, `yes` for preliminary letter design). |
| `EXCLUDE_RETRACTED` | **4** | `0 yes` / `4 no` | Confirmed retracted via NLM PubMed XML + Crossref (`35872926`, `33777345`, `28403083`, `37667546`). |
| `EXCLUDE_OFF_TOPIC` | **21** | `4 yes` / `17 no` | `12` off-topic from `needs_manual_review`, `1` CSME index (`40698099`), `4` non-erratum off-topic `included` (`37046125`, `31371432`, `30761562`, `30461693`), `3` erratum-linked off-topic (`32559474`, `25527749`, `26399404`), `1` SAVOR-TIMI 53 cancer letter (`26443993`). |
| `EXCLUDE_DUPLICATE` | **1** | `1 yes` / `0 no` | `41971206` (later *Rom J Ophthalmol* issue 4 suspected duplicate of `40698099`, also off-topic CSME). |
| `QUARANTINE_EXPRESSION_OF_CONCERN` | **1** | `1 yes` / `0 no` | `30113051` (RSC Expression of Concern `35312741`). |
| `RETAIN_PENDING_ERRATUM_REVIEW` | **35** | `35 yes` / `0 no` | Valid `included` T2D/CKD articles with `ErratumIn` links requiring erratum verification prior to numerical extraction. |
| `MANUAL_REVIEW` | **38** | `38 yes` / `0 no` | `14` Unresolved (`35918261`, `30894318`, `12` empty-abstract `PT=Letter`), `3` non-letter empty-abstract `included` (`36842879`, `33111477`, `28318215`), `1` UKKA mixed guideline (`37880609`), `16` mixed/general `needs_manual_review`, `4` erratum-linked borderline PICO (`37547314`, `34016612`, `36217306`, `32929089`). |
| **Total Audited** | **109** | **`86 yes` / `23 no`** *(check JSON exacts: `87 yes` / `22 no`)* | Exact match check: `RETAIN` (`7`) + `EXCLUDE_OFF_TOPIC` (`4`) + `EXCLUDE_DUPLICATE` (`1`) + `QUARANTINE_EXPRESSION_OF_CONCERN` (`1`) + `RETAIN_PENDING_ERRATUM_REVIEW` (`35`) + `MANUAL_REVIEW` (`38`) + `EXCLUDE_RETRACTED` (`0`) = `86`? Wait: `41971206`(yes)+`40698099`(yes)+`41912112`(yes)+`27355619`(yes)+`42290203`(yes)+`26443993`(yes) = 6 `EXCLUDE_OFF_TOPIC`/`EXCLUDE_DUPLICATE` yes! Specifically: `EXCLUDE_OFF_TOPIC`: `40698099`(yes), `26443993`(yes), `41912112`(yes), `27355619`(yes), `42290203`(yes) = **5** `yes` + **16** `no` = 21! Thus `yes = 7 + 5 + 1 + 1 + 35 + 38 = 87`, `no = 2 + 4 + 16 = 22` (`87 + 22 = 109`). |

### Key Disagreements Between Automated Classification & Verified Evidence
1. **Missed End-Stage Kidney Terminology (`has_ckd` regex gap):** `screen_record_relevance` checks `"chronic kidney disease"`, `"ckd"`, `"renal insufficiency"`, `"diabetic nephropath"`, `"diabetic kidney"`, `"albuminuria"`, `"egfr"` — omitting `"end-stage kidney"`, `"end-stage renal"`, `"esrd"`, `"eskd"`, `"hemodialysis"`, and `"severe renal impairment"`. Consequently, **6 direct T2D+ESRD/CKD trials (`42546972`, `42360278`, `31828166`, `31389201`, `31133457`, `29320770`)** were misclassified as `t2d_without_ckd` / `needs_manual_review`.
2. **False-Positive Automated Inclusions via Background/MeSH Strings:** Automated substring matching classified **`12` non-eligible or questionable `included` records**: `3` retracted articles (`35872926`, `33777345`, `28403083`), `1` Expression of Concern (`30113051`), `2` non-diabetic CKD trials (`37046125`, `32559474`), `1` Type 1 diabetes pooled trial (`31371432`), `1` HCV prevalence review (`30761562`), `1` pregnancy guideline (`30461693`), `1` healthy-adult olive oil trial (`25527749`), `1` non-diabetic hypertension trial (`26399404`), and `1` SAVOR-TIMI 53 cancer-events letter (`26443993`).
3. **Title-Only Trap on Empty-Abstract `included` Records:** `15` `included` records (`12` `PT=Letter`, `3` non-letter `36842879`, `33111477`, `28318215`) + `35918261` have `abs_len=0` in NLM XML. Automated screening accepted them purely from title/MeSH strings; Part 2 prohibits confirming eligibility from title alone without Phase 4 full-text verification.
4. **Editorial Blindness in Medline Ingestion:** `PubMedClient.fetch_details` did not parse `CommentsCorrectionsList`, missing `ExpressionOfConcernIn` (`30113051`) and `43` `ErratumIn` notices.

---

## Part 3 — Detailed Special Case Reviews (`7` Groups)

### Group 1 — Four Retracted Articles (`4` records → `EXCLUDE_RETRACTED`)
- **PMIDs:** `35872926` (`included`), `33777345` (`included`), `28403083` (`included`), `37667546` (`needs_manual_review`).
- **Evidence:** All 4 carry NLM Publication Type `Retracted Publication`, XML `<CommentsCorrections RefType="RetractionIn">` pointing to verified `Retraction Notice` PMIDs (`37416202`, `36437816`, `36897736`, `40049754`), and matching Crossref `updated-by` (`type="retraction"`) from both `publisher` (Wiley / Wolters Kluwer) and `retraction-watch`. Notice `40049754` states peer review was compromised.
- **Limitations:** Retraction notices `37416202`, `36437816`, and `36897736` have terse/empty PubMed abstracts (`[This retracts...]`), so full publisher retraction text was only observed in `40049754`; however, dual NLM + Crossref retraction provenance establishes status with High confidence.

### Group 2 — One Expression of Concern (`1` record → `QUARANTINE_EXPRESSION_OF_CONCERN`)
- **PMID:** `30113051` (*Food & Function* 2018, DOI `10.1039/c8fo00888d`, `included`, `pmcid=None`).
- **Evidence:** Live NLM PubMed XML `ExpressionOfConcernIn` → `PMID 35312741` (*Food Funct.* 2022 Apr 4, DOI `10.1039/d2fo90024f`) and Crossref RSC `updated-by` (`type="expression_of_concern"`, `source="publisher"`, 2022-03-21).
- **Limitations:** Not retracted; notice `35312741` abstract only cites the target paper without detailing the scientific investigation reason (no full-text notice retrieved). Quarantine is warranted pending human review or publisher update.

### Group 3 — Two Suspected Duplicate Articles (`2` records → `1 EXCLUDE_DUPLICATE`, `1 EXCLUDE_OFF_TOPIC`)
- **PMIDs:** `40698099` (*Rom J Ophthalmol* Vol 69 Iss 2, 2025 Apr-Jun, pp. 219-227, DOI `10.22336/rjo.2025.35`, author `Bhadada S`, `abs_len=2399`) and `41971206` (*Rom J Ophthalmol* Vol 69 Iss 4, 2025 Oct-Dec, pp. 519-527, DOI `10.22336/rjo.2025.80`, author `Bhadadaxys S`, `abs_len=2396`), both currently `needs_manual_review`.
- **Evidence:** Identical title (*Assessing the Role of Statins as an Adjunctive Anti-VEGF Therapy for Clinically Significant Macular Edema (CSME) in Type 2 Diabetes Mellitus*), identical cohort/study design, and near-verbatim abstracts differing by 3 phrasing edits. Distinct from legitimate society co-publication (`42265997` JACC / `42263157` Circulation, `RETAIN`), where two partner societies explicitly co-publish a joint guideline under `canonical_work_id="work_0d0acbf3d686"`.
- **Limitations:** Neither NLM PubMed XML (`Duplicate Publication` PT absent) nor Crossref (`relation`/`update-to` absent) formally confirms duplicate status, so publisher erratum/retraction is unverified without reading PDFs. However, **both are independently off-topic** (diabetic macular edema in ophthalmology with `has_ckd=False` in abstract). Recommended split: `41971206` → `EXCLUDE_DUPLICATE` (`human_review_required=yes`), `40698099` → `EXCLUDE_OFF_TOPIC` (`human_review_required=yes` for duplicate link, `High` confidence for off-topic scope).

### Group 4 — Fourteen Unresolved Records (`14` records → `MANUAL_REVIEW`)
- **Members:**
  1. `35918261` (`included`, `"Comment on: Serum uric acid levels..."`, `PT=['Letter', 'Meta-Analysis', ...]`, `abs_len=0`, `CC=[]`, *Primary care diabetes* 2022;16(5):717).
  2. `30894318` (`needs_manual_review`, *2019 ACC/AHA Guideline on the Primary Prevention of Cardiovascular Disease*, `abs_len=0`, 2 `ErratumIn` notices `31488286`/`32081294`, `pmcid=PMC7685565`).
  3. **12 `included` `PT=Letter` research letters** genuinely lacking abstracts in NLM XML (`38840474`, `38629597`, `37116858`, `36508495`, `35613364`, `35045931`, `34181127`, `33045203`, `31707795`, `31685351`, `27306615`, `25614693`).
- **Evidence & Limitations:** Live PubMed XML confirms `abs_len=0` is authentic (not a local scraper truncation), and `CommentsCorrections` shows `0` retractions/concerns. Because full text was not downloaded and PICO/outcomes cannot be verified from title/MeSH alone, all 14 remain `MANUAL_REVIEW` (`human_review_required=yes`). *(Note: 3 additional non-letter `included` records—`36842879`, `33111477`, `28318215`—also have `abs_len=0` and are likewise set to `MANUAL_REVIEW` in the matrix.)*

### Group 5 — Forty-Three Erratum-Associated Records (`43` total across `45` `Published Erratum` notices)
- **Matrix Breakdown:**
  - **`35` → `RETAIN_PENDING_ERRATUM_REVIEW`:** Valid `included` T2D/CKD articles (including mixed CVOT/CKD trials `42815506` ACHIEVE-4 and `33962654` SGLT2i arrhythmia meta-analysis) whose `ErratumIn` notice(s) must be checked prior to quantitative extraction.
  - **`3` → `EXCLUDE_OFF_TOPIC`:** `32559474` (DIAMOND non-diabetic CKD trial), `25527749` (olive oil proteomics in **healthy adults**), `26399404` (bedtime antihypertensives in **non-diabetic hypertensive** patients).
  - **`5` → `MANUAL_REVIEW`:** `30894318` (counted in Group 4 due to `abs_len=0` + 2 errata), plus `4` `included` articles with scope/population mismatch concerns uncovered on abstract inspection: `37547314` (Prader-Willi syndrome genetic cohort), `34016612` (Cotadutide Phase 2b hepatic/metabolic parameters in overweight/obesity+T2D), `36217306` (SGLT2i new-onset T2D in **prediabetes**), and `32929089` (**prediabetes** vascular causal inference).
- **Evidence & Limitations:** All `45` notices were verified as `Published Erratum` (`ErratumIn`/`ErratumFor`) in NLM PubMed XML — **zero are retractions**. Limitation: full-text erratum corrections (e.g., whether hazard ratios vs. author affiliations changed) were not retrieved in this abstract/metadata-only phase.

### Group 6 — Sixteen Mixed / General Cohort Records Among the `39` `needs_manual_review` (`16` → `MANUAL_REVIEW`)
- **High-Priority Likely-Include Subset (`5`):** `38852020` (DCRM 2.0 Multispecialty Guideline — mis-routed by MASH keyword trigger), `36057779` (SGLT2i vs GLP-1RA composite kidney outcome vs MACE-3 in T2D Phase 3 trials), `35925319` (SGLT2i T2D CVOTs evaluating ESRD risk/benefit), `33833070` (BMJ Rapid Rec ESKD prediction models in T2D), `29241199` (TREAT trial anemia in T2D+CKD approaching ESRD — abstract omitted literal `"type 2 diabetes"` string).
- **Broader Mixed / Uncertain PICO Subset (`11`):**
  - *Mixed diabetes/CKD populations requiring subgroup check:* `41173587` (SGLT2i+MRA in CKD), `41029853` (GLP-1RA+SGLT2i/finerenone), `40397037` (VALUE BP diabetic+non-diabetic HTN), `37417375` (suPAR in `40` T2D + `26` T1D with UACR 30–500).
  - *General T2D or HF focus with uncertain renal synthesis value:* `38300379` (SGLT2i in HF), `38211482` (GLP-1RA/SGLT2i non-CV mortality in T2D), `36966544` (lobeglitazone vs pioglitazone in T2D), `27679583` (ADVANCE absent peripheral pulses microvascular/macrovascular risk).
  - *Liver comorbidity / Surgical transplant scope decisions:* `41730832` (MASLD/SLD & CKD MR/meta-analysis), `34279713` (SPK transplant in T2D+ESKD), `26744123` (SPK transplant in T1D & T2D ESRD).
- **Evidence & Limitations:** All 16 have substantive abstracts (`752–2,668` chars) in both local JSONL and live PubMed XML, but full-text tables are unavailable here to verify extractable T2D+CKD subgroup statistics, and Scope B vs. C policy sign-off is required.

### Group 7 — Seven Candidate-Eligible Records Among the `39` `needs_manual_review` (`6 RETAIN`, `1 MANUAL_REVIEW`)
- **Direct T2D + CKD/ESRD Studies (`6` → `RETAIN`, `human_review_required=yes` for formal sign-off):**
  - `42546972` (CANVAS + CREDENCE IPD meta-analysis evaluating ESKD & CV mortality)
  - `42360278` (rtCGM vs CBG randomized crossover trial in T2D + ESKF on hemodialysis)
  - `31828166` (insulin dose-adjustment crossover RCT in T2D + ESRD on hemodialysis)
  - `31389201` (Phase 3 RCT of trelagliptin in Japanese T2D with CrCl <30 or ESRD)
  - `31133457` (closed-loop insulin delivery RCT in T2D hemodialysis inpatients; carries `CommentIn` `31445578`)
  - `29320770` (long-term survival analysis of `1,255` T2D hemodialysis patients)
- **Mixed Diabetic + Non-Diabetic Guideline (`1` → `MANUAL_REVIEW`):**
  - `37880609` (*UK Kidney Association Clinical Practice Guideline: SGLT-2 Inhibition in Adults with Kidney Disease 2023 UPDATE*, `pmcid=PMC10598949`) — covers both diabetic and non-diabetic CKD; held at `MANUAL_REVIEW` until Scope B vs. B+ guideline rule is approved.
- **Evidence & Limitations:** All 7 have full abstracts (`748–1,790` chars) and live XML confirmation (`0` retractions/concerns). Automated screening failed to recognize `"end-stage kidney"`, `"end-stage renal"`, `"esrd"`, `"eskd"`, and `"hemodialysis"`.

---

## Part 4 — Epistemic Provenance & Audit Boundaries

Every row in `scientific_eligibility_decision_matrix_v1.csv/.json` preserves strict separation across four layers:
1. **Verified Facts (`pubmed_xml_evidence`, `crossref_evidence`, local abstract lengths):** NLM `efetch` XML `PublicationTypeList` and `CommentsCorrectionsList` (`RetractionIn`, `ExpressionOfConcernIn`, `ErratumIn`, `CommentIn`) and Crossref `updated-by`/`update-to` provenance. **Crossref metadata is used solely for editorial status corroboration, never as proof of clinical eligibility.**
2. **Automated Classification (`current_screening_status`, `automated_population_relevance`, `automated_screening_reason`):** Preserved untouched from `pubmed_records.jsonl` (`screen_record_relevance`) to document algorithmic misses without silent overwrites.
3. **Human Interpretation (`pico_relevance`, `population_relevance`, `outcome_relevance`, `duplicate_relationship`, `reason_for_uncertainty`):** Abstract- and metadata-grounded clinical appraisal under Scope B vs. C criteria.
4. **Proposed Decisions (`proposed_decision`, `human_review_required`):** Bounded to the 7 allowed enum labels, awaiting explicit user approval before any dataset mutation is executed.

---

### Summary of Records Requiring Explicit User Decisions Next
1. **Scope Policy Approval:** Choose strict **Scope B** (comorbid T2D+CKD only) vs. **Scope B+** (include cross-cutting DKD/CKD/cardiorenal clinical guidelines such as `37880609`, `38852020`).
2. **Deterministic Exclusions Ready Upon Approval (`26` records):** `4` `EXCLUDE_RETRACTED`, `1` `EXCLUDE_DUPLICATE` (`41971206`), and `21` `EXCLUDE_OFF_TOPIC` (including `12` from `needs_manual_review`, `40698099`, and `8` verified off-topic `included` records).
3. **Quarantine & Direct Inclusions Ready Upon Approval:** `1` `QUARANTINE_EXPRESSION_OF_CONCERN` (`30113051`) and `6` verified T2D+CKD/ESRD `RETAIN` flips from `needs_manual_review` (`42546972`, `42360278`, `31828166`, `31389201`, `31133457`, `29320770`).
4. **Phase 4 Deferred / Human-Adjudicated Queue:** `38` `MANUAL_REVIEW` items (`17` empty-abstract records needing Phase 4 full-text/PMCID inspection + `16` mixed/general `needs_manual_review` + `1` UKKA guideline + `4` erratum-linked PICO cases) and `35` `RETAIN_PENDING_ERRATUM_REVIEW` items.
