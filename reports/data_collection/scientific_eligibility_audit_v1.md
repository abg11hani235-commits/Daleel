# Daleel — Read-Only Scientific Evidence Eligibility Audit (`v1`)

**Audit Date (UTC):** 2026-12-07
**Git Baseline Checkpoint:** `24e9722cfd0b060028ee7b2a1c29692f7efeeb96` (`pre-submission-improvements`)
**Mode:** Strictly Read-Only (zero corpus, mapping, or screening mutations applied; zero full-text downloads)
**Companion Decision Tables:**
- `reports/data_collection/scientific_eligibility_review_table_v1.csv` (`109` unique audited PMIDs)
- `reports/data_collection/scientific_eligibility_review_table_v1.json` (`109` unique audited PMIDs)

---

## 1. Executive Summary & Taxonomy

This audit evaluates the scientific and editorial eligibility of **1,169** PubMed records in `data/raw/pubmed/pubmed_records.jsonl` (current baseline screening state: `1,120 included`, `39 needs_manual_review`, `10 excluded`), building on the PMCID v2.0.0 promotion and live NLM PubMed XML + Crossref verification.

To prevent conflating distinct editorial states, every audited finding is classified into one of six mutually clear categories, separating **verified factual status** from **recommended screening actions**:

| Status / Eligibility Category | Audited Count | Current Screening Breakdown | Core Finding |
|---|---:|---|---|
| **1. Retracted** | **4** | `3 included`, `1 needs_manual_review` | Confirmed via NLM `Retracted Publication` PT, bidirectional `RetractionIn`/`RetractionOf` XML links, and Crossref `publisher` + `retraction-watch` notices. |
| **2. Expression of Concern** | **1** | `1 included` | Newly confirmed via NLM `ExpressionOfConcernIn` (`PMID 35312741`) and Crossref RSC publisher update (`10.1039/d2fo90024f`). |
| **3. Corrected / Erratum** | **43** *(45 notices)* | `42 included`, `1 needs_manual_review` | Official `Published Erratum` notices (`ErratumIn`). **Valid publications — NOT retracted.** |
| **4. Duplicate publication** | **2** *(1 pair)* | `2 needs_manual_review` | `41971206` & `40698099` (*Rom J Ophthalmol*, 2025 iss 4 vs iss 2): unflagged suspected duplicate reprint + off-topic CSME ophthalmology. *(Legitimate JACC/Circulation co-pub `42265997`/`42263157` verified separately.)* |
| **5. Off-topic (Verified)** | **17** *(+2 dupes = 19 total)* | `12 needs_manual_review`, `5 included` *(+2 dupes in `needs_manual_review`)* | Explicit non-T2D/non-CKD scope verified from titles & abstracts (e.g., Spine MRI `33264271`, DIAMOND non-diabetic CKD `32559474`, Type 1 Diabetes `31371432`). |
| **6. Unresolved** | **14** | `13 included`, `1 needs_manual_review` | `35918261` commentary letter (`abs_len=0`); `30894318` 2019 ACC/AHA Guideline (`abs_len=0`); `12` `included` `PT=Letter` items lacking PubMed abstracts. |

*(Note: Within the `39 needs_manual_review` subset, `7` records are strong **Candidate Eligible (`T2D+CKD`)** studies and `16` are **Candidate Mixed/General Cohort** records requiring manual clinical review, bringing the `needs_manual_review` audit total to `1 + 2 + 1 + 12 + 7 + 16 = 39`.)*

---

## 2. Retracted Articles Verification (`4` Confirmed)

### Verified Facts
All 4 articles carry NLM Publication Type `Retracted Publication`, explicit `RetractionIn` XML links to dedicated `Retraction Notice` PMIDs (`RetractionOf`), and matching Crossref `updated-by` (`type="retraction"`) records from both `publisher` and `retraction-watch`:

| PMID | Title | DOI | Current Screening | Verified Publication Status | Notice PMID & DOI | Retraction Date | Recommended Action | Confidence |
|---|---|---|---|---|---|---|---|---|
| `35872926` | Serum Adiponectin Level in Different Stages of Type 2 Diabetic Kidney Disease: A Meta-Analysis. | `10.1155/2022/1863243` | `included` | **Retracted** | `37416202` (`10.1155/2023/9846897`, *Comput Math Methods Med*) | 2023-06-28 | **Exclude (`retracted_publication`)** | High |
| `33777345` | Value Analysis of Using Urinary Microalbumin in Artificial Intelligence Medical Institutions to Detect Early Renal Damage in Diabetes. | `10.1155/2021/6678454` | `included` | **Retracted** | `36437816` (`10.1155/2022/9871586`, *J Healthc Eng*) | 2022-11-17 | **Exclude (`retracted_publication`)** | High |
| `28403083` | Subclinical hypothyroidism and the risk of chronic kidney disease in T2D subjects: A case-control and dose-response analysis. | `10.1097/MD.0000000000006519` | `included` | **Retracted** | `36897736` (`10.1097/MD.0000000000033331`, *Medicine (Baltimore)*) | 2023-03-10 | **Exclude (`retracted_publication`)** | High |
| `37667546` | Risk factors of foot ulcers in patients with end-stage renal disease on dialysis: A meta-analysis. | `10.1111/iwj.14348` | `needs_manual_review` | **Retracted** | `40049754` (`10.1111/iwj.70316`, *Int Wound J*, Wiley) | 2025-03-06 | **Exclude (`retracted_publication`)** | High |

*Notice text detail observed in NLM XML:* Notice `40049754` explicitly states `37667546` was retracted because *"all parties have concluded that this article was accepted solely on the basis of a compromised peer review process."* Notices `37416202` and `36437816` state `[This retracts the article DOI: ...]`.

---

## 3. Expression of Concern Verification (`1` Confirmed)

### Verified Facts
- **`PMID 30113051`** — *Metabolic and genetic response to probiotics supplementation in patients with diabetic nephropathy: a randomized, double-blind, placebo-controlled trial.* (*Food & function*, 2018; DOI `10.1039/c8fo00888d`; `pmcid=None`).
- **Current Screening Status:** `included`
- **Verified Publication Status:** **Expression of Concern** (NOT retracted)
- **Authoritative Evidence:**
  - NLM PubMed XML `<CommentsCorrections RefType="ExpressionOfConcernIn">` → **`PMID 35312741`** (`Food Funct. 2022 Apr 4;13(7):4229`, PT `Expression of Concern`, `ExpressionOfConcernFor` → `30113051`).
  - Crossref API (`Royal Society of Chemistry (RSC)`): `updated-by` `type="expression_of_concern"`, `source="publisher"`, updated `2022-03-21`, DOI `10.1039/d2fo90024f`.

### Recommendation
- **Manual clinical appraisal (Confidence: High):** Do not blindly retain in unwarned synthesis; either **exclude** or quarantine/down-rank pending full notice assessment.

---

## 4. Corrected / Erratum Articles (`43` Valid Articles / `45` Notices)

### Verified Facts
- `43` corpus records (`42 included`, `1 needs_manual_review`: `PMID 30894318`) link to `45` official `Published Erratum` notices via `<CommentsCorrections RefType="ErratumIn">` (`38061371` and `30894318` each have 2 errata).
- Complete PMID-by-PMID errata list is recorded in `reports/data_collection/retraction_audit_v1.md` and `scientific_eligibility_review_table_v1.csv/.json`.
- **Critical Distinction:** An `ErratumIn` notice corrects localized text, authorship, or numerical tables and **never implies retraction**.

### Recommendation
- **Retain** the `41` eligible `included` articles (`42` minus `32559474`, which is independently off-topic non-diabetic CKD), logging the linked Erratum PMID(s) for verification before numerical extraction.

---

## 5. Unresolved Editorial & Potential Duplicate Cases

### 5A. Suspected Duplicate Publication Pair (`41971206` & `40698099`) vs. Legitimate Co-Publication (`42265997` & `42263157`)

* **Suspected Duplicate Pair (`Romanian journal of ophthalmology`, 2025) — Verified Facts:**
  - **`PMID 40698099`**: Vol 69, Issue 2 (`2025 Apr-Jun`), pages `219-227`, DOI `10.22336/rjo.2025.35`, Crossref print `2025-06-15`, author #4 `Bhadada S`, `abs_len=2399` (`xml=2337`), `pmcid=PMC12277995`.
  - **`PMID 41971206`**: Vol 69, Issue 4 (`2025 Oct-Dec`), pages `519-527`, DOI `10.22336/rjo.2025.80`, Crossref print `2025-12-30`, author #4 `Bhadadaxys S`, `abs_len=2396` (`xml=2334`), `pmcid=PMC13065104`.
  - Both share identical titles (*Assessing the Role of Statins as an Adjunctive Anti-VEGF Therapy for Clinically Significant Macular Edema (CSME) in Type 2 Diabetes Mellitus*), identical first/other authors, and near-verbatim abstracts differing only in 3 minor phrasing edits (`over a six-month period` vs `six months`, etc.). Neither carries an NLM `Duplicate Publication` PT or `RetractionIn` notice in PubMed XML or Crossref.
  - **Scope Note:** Both evaluate diabetic macular edema (ophthalmology) without CKD cohort eligibility (`ckd_relevance="unclear"`, `has_ckd=False` in abstract).
  - **Recommended Action (Confidence: Medium for duplicate classification; High for off-topic scope):** **Exclude both** as off-topic ophthalmology / suspected duplicate publication pair.

* **Verified Legitimate Joint Co-Publication (`canonical_work_id="work_0d0acbf3d686"`) — Verified Facts:**
  - **`PMID 42265997`** (*Journal of the American College of Cardiology*, 2026 Jun 9, `10.1016/j.jacc.2026.03.056`, `included`) and **`PMID 42263157`** (*Circulation*, 2026 Jul 28, `10.1161/CIR.0000000000001453`, `included`) represent simultaneous society co-publication of the *2026 AHA/ACC/ADA/ASN Guideline for Cardiovascular-Kidney-Metabolic Syndrome*, with identical `1,328`-char XML abstracts and 0 retraction/concern/erratum links.
  - **Recommended Action (Confidence: High):** **Retain** and deduplicate at `canonical_work_id` during indexing/synthesis.

### 5B. Commentary Letter & Empty-Abstract `included` Cases (`14` Unresolved + `3` Empty-Abstract T2D+CKD Records)

* **`PMID 35918261`** (`included`, *Primary care diabetes* 2022, `10.1016/j.pcd.2022.07.003`, p. 717):
  - **Verified Facts:** Title begins `"Comment on: Serum uric acid levels and diabetic kidney disease..."`. Live NLM PubMed XML shows `PT=['Letter', 'Meta-Analysis', "Research Support, Non-U.S. Gov't"]`, `abs_len=0`, and `CommentsCorrections=[]` (PubMed did not populate a `CommentOn` link; Crossref confirms Elsevier BV `journal-article` p. 717).
  - **Recommended Action (Confidence: Medium):** **Manual editorial triage** — likely **exclude** as 1-page commentary correspondence lacking abstract/primary data.
* **Other `included` `PT=Letter` / Empty-Abstract Records:**
  - Live XML checks across all `23` local special records confirm **`12` additional `included` `PT=Letter` items** (`38840474`, `38629597`, `37116858`, `36508495`, `35613364`, `35045931`, `34181127`, `33045203`, `31707795`, `31685351`, `27306615`, `25614693`) genuinely have `abs_len=0` in NLM PubMed XML (they are research letters reporting RCTs/meta-analyses, e.g., SCORED/CREDENCE/PROCEED/VERTIS-CV, not commentary letters — unresolved only for abstract-based synthesis until Phase 4 full-text/PMCID check).
  - Three `included` non-letter records also have empty PubMed abstracts (`36842879` Diabetes Canada antihyperglycemic eGFR guideline, `33111477` APSN DKD Guideline, `28318215` Semaglutide CV outcomes), while `2` `PT=Letter` RCT records (`31591045`, `26443993`) *do* have abstracts (`1,103` and `1,373` chars).

---

## 6. Metadata Sufficiency & Eligibility Audit of All `39` `needs_manual_review` Records

### 6A. Metadata Sufficiency Summary (`39 / 39` Inspected Locally & Against Live PubMed XML)

| Metadata Field | Present Locally (`n=39`) | Live PubMed XML Notes | Sufficiency Impact |
|---|---:|---|---|
| **Title, Journal, Year, DOI, PubTypes** | **39 / 39 (100%)** | Confirmed | Complete |
| **Abstract** | **38 / 39 (97.4%)** (`748–2,698` chars) | `30894318` genuinely has `abs_len=0` in PubMed XML (`pmcid=PMC7685565`). | `38/39` sufficient for abstract-level screening; `1/39` (`30894318`) insufficient without PMC full text. |
| **MeSH Terms** | **37 / 39 (94.9%)** | `41534762` has `0` in XML too; `42805503` had `0` locally at `2026-11-20` ingestion and now has `9` in live XML. | Abstracts are present (`1,483` and `2,164` chars), so screening is not blocked. |
| **Authors** | **38 / 39 (97.4%)** | `42805503` had `0` locally at ingestion and now has `4` in live XML. | Refresh recommended in future metadata completeness audit; does not block topic triage. |

**Conclusion on Metadata Sufficiency:** **`38 of 39` (`97.4%`)** `needs_manual_review` records have sufficient title + abstract metadata for manual screening. Only **`PMID 30894318`** (2019 ACC/AHA Guideline, `abs_len=0`) lacks abstract text and requires inspecting its resolved PMC full text (`PMC7685565`) or table of contents.

### 6B. Distribution Across Verified Categories & Preliminary Eligibility (`39` Records)

1. **Retracted (`1`):** `37667546` → **Exclude (`retracted_publication`, High confidence)**.
2. **Suspected Duplicate + Off-topic (`2`):** `41971206`, `40698099` (*Rom J Ophthalmol* CSME statins) → **Exclude (`off_topic_and_suspected_duplicate`, Medium/High)**.
3. **Unresolved / Insufficient Abstract Metadata (`1`):** `30894318` (2019 ACC/AHA Primary Prevention Guideline, `abs_len=0`, 2 `ErratumIn` notices) → **Manual full-text review (`PMC7685565`)**.
4. **Verified Off-Topic in `needs_manual_review` (`12`):**
   - `33264271` (Spine MRI emergent review — mis-seeded `landmark_seed` PMID), `26924097` (Hepatitis C extrahepatic manifestations), `29280174` (Periodontal diseases consensus), `42504070` (Probiotic constipation symptom relief), `38300475` (HIV ART & NCD screening in SSA), `41912112` (Obesity kidney transplant surgical guideline), `42805503` (EASL-EASD-EASO MASH liver guidance), `41534762` (General T2D physical activity guideline), `42237280` (Adolescent obesity cohort morbidity), `35053253` (NAFLD liver stiffness & CKD), `27355619` (Resistance training in general ESRD), `42290203` (Aortic valve calcification CT substudy in T2D).
5. **Candidate Eligible — Confirmed T2D + CKD / ESKD Cohort (`7`):**
   - `42546972` (CANVAS + CREDENCE ESKD/CV IPD meta-analysis), `42360278` (rtCGM in T2D + ESKF hemodialysis RCT), `37880609` (UK Kidney Association SGLT2i in CKD 2023 Guideline), `31828166` (T2D hemodialysis insulin adjustment RCT), `31389201` (Trelagliptin in T2D + severe renal impairment/ESRD Phase 3 RCT), `31133457` (Closed-loop insulin in T2D hemodialysis RCT), `29320770` (4D T2D hemodialysis mortality RCT).
6. **Candidate Mixed / General Cohort Requiring Clinical Scope Decision (`16`):**
   - High-priority T2D+cardiorenal/renal candidates likely to include after clinical check: `38852020` (DCRM 2.0 Multispecialty Guideline), `36057779` (SGLT2i vs GLP-1RA composite kidney outcomes), `35925319` (SGLT2i CVOTs incl. ESRD), `33833070` (BMJ Rapid Rec T2D ESKD risk models), `29241199` (TREAT trial anemia approaching ESRD).
   - Mixed/unclear cohort scope needing human inclusion rule decision: `41730832` (SLD/MASLD & CKD MR/meta-analysis), `41173587` (SGLT2i + MRA in CKD — check T2D share), `41029853` (GLP-1RA + SGLT2i/finerenone outcomes), `40397037` (VALUE BP kidney protection in diabetic/non-diabetic HTN), `38300379` (SGLT2i in HF), `38211482` (GLP-1RA/SGLT2i non-CV mortality in T2D), `37417375` (suPAR in T1D+T2D UACR 30–500 trial), `36966544` (Lobeglitazone vs pioglitazone in T2D), `34279713` (SPK transplant in T2D+ESKD), `27679583` (ADVANCE peripheral pulses vascular outcomes), `26744123` (SPK transplant in T1D & T2D ESRD).

*(Full row-by-row evidence for all `39` records is provided in `scientific_eligibility_review_table_v1.csv` and `.json`.)*

---

## 7. Incidental Off-Topic Findings Inside `included` (`5` Verified Cases)

Although a full 1,120-record topic relevance audit is a dedicated subsequent phase, scanning `included` titles/abstracts for special flags surfaced **5 clear off-topic records** currently marked `included`:

| PMID | Title | Current Screening | Verified Evidence | Recommended Action |
|---|---|---|---|---|
| `37046125` | *The efficacy and safety of SGLT2 inhibitors in patients with non-diabetic chronic kidney disease: a systematic review and meta-analysis.* | `included` | Title + abstract target non-diabetic nephropathy cohorts only. | **Exclude (`off_topic_non_diabetic`)** |
| `32559474` | *Effects of the SGLT2 inhibitor dapagliflozin on proteinuria in non-diabetic patients with chronic kidney disease (DIAMOND): a randomised, double-blind, crossover trial.* | `included` | Abstract confirms participants were *"without a diagnosis of diabetes"* (also carries `ErratumIn` `32593322`). | **Exclude (`off_topic_non_diabetic`)** |
| `31371432` | *The Impact of Sotagliflozin on Renal Function, Albuminuria, Blood Pressure, and Hematocrit in Adults With Type 1 Diabetes.* | `included` | Pooled `inTandem1/2` trial exclusively in **Type 1 Diabetes**. | **Exclude (`off_topic_t1d_only`)** |
| `30761562` | *Systematic review with meta-analysis: extrahepatic manifestations in chronic hepatitis C virus-infected patients in East Asia.* | `included` | Cohort is chronic **HCV** patients with diabetes/CKD evaluated only as extrahepatic prevalence. | **Exclude (`off_topic`)** |
| `30461693` | *ACOG Practice Bulletin No. 201: Pregestational Diabetes Mellitus.* | `included` | Obstetric management of pregestational diabetes during pregnancy. | **Exclude (`off_topic`)** |

---

## 8. Integrity & Non-Mutation Verification

This audit made **zero edits** to `data/raw/pubmed/pubmed_records.jsonl`, `data/raw/pubmed/pmcid_mapping.json`, screening fields, or existing backups, and downloaded **zero full-text articles**. All 109 decision-review records are available in `scientific_eligibility_review_table_v1.csv` and `scientific_eligibility_review_table_v1.json` for manual review before any status updates are executed.
