# Daleel — Phase 3: Retraction & Publication Status Audit (`retraction_audit_v1`)

**Audit Date (UTC):** 2026-12-07  
**Mode:** Strictly Read-Only (zero corpus/mapping edits; no screening decisions modified)  
**Active Corpus Inspected:** `data/raw/pubmed/pubmed_records.jsonl` (`1,169` records, `1,169` unique PMIDs)  
**Active Mapping Inspected:** `data/raw/pubmed/pmcid_mapping.json` (`1,169` entries)

---

## 1. Executive Summary

A comprehensive, read-only retraction and publication-status audit was conducted across all **1,169** records in the active Daleel PubMed corpus using live NLM PubMed XML (`PublicationTypeList` and `CommentsCorrectionsList`), linked notice XML retrieval, and supplementary Crossref metadata verification.

| Publication Status Category | Count | Currently `included` | Currently `needs_manual_review` |
|---|---:|---:|---:|
| **Confirmed Retracted Publications** | **4** | **3** | **1** |
| **Confirmed Retraction Notices (in corpus)** | **0** | 0 | 0 |
| **Confirmed Expressions of Concern** | **1** | **1** | 0 |
| **Confirmed Corrections / Errata (`ErratumIn`)** | **43** *(45 notices)* | **42** | **1** |
| **Unresolved / Editorial Review Cases** | **3** *(4 records)* | **1** | **2** *(+1 co-pub pair)* |

**Key Findings:**
1. All **3 previously identified retracted papers** (`PMID 35872926`, `33777345`, `28403083`) are confirmed retracted via NLM `Retracted Publication` + `RetractionIn` notices + Crossref publisher/Retraction-Watch metadata, and remain `screening_status="included"`.
2. **1 additional confirmed retraction** (`PMID 37667546`, retracted 2025-03-06 via `PMID 40049754`) is present with `screening_status="needs_manual_review"`.
3. **1 newly discovered Expression of Concern** (`PMID 30113051`, `screening_status="included"`) was detected via live PubMed XML `ExpressionOfConcernIn` (`PMID 35312741`, 2022-03-21) and confirmed via Crossref — previously invisible because local Medline ingestion did not extract `ExpressionOfConcernIn` links.
4. **43 articles** carry official `ErratumIn` correction notices (`45` `Published Erratum` notices total), and **3 unresolved editorial cases** (`35918261` commentary letter; `41971206`/`40698099` potential duplicate journal publication) require manual review.

---

## 2. Audit Methodology, Sources & Limitations

### Methodology
1. **Local Integrity & Schema Scan:** Verified `1,169` records and `1,169` unique PMIDs in `data/raw/pubmed/pubmed_records.jsonl`. Recorded baseline SHA256 hashes of `pubmed_records.jsonl` and `pmcid_mapping.json`. Inspected `publication_types`, `screening_status`, `t2d_relevance`, `ckd_relevance`, `population_relevance`, `study_design_relevance`, `canonical_work_id`, and keyword matches (`retract*`, `withdraw*`, `errat*`, `corrigend*`, `expression of concern`, `comment on`, `correction`).
2. **Authoritative Live NLM PubMed XML Check:** Queried `Entrez.efetch(db="pubmed", retmode="xml")` across all `1,169` PMIDs in 6 controlled batches (`batch_size=200`), parsing `<PublicationTypeList>` and `<CommentsCorrectionsList>` (`RetractionIn`, `RetractionOf`, `PartialRetractionIn`, `ExpressionOfConcernIn`, `ErratumIn`, `ErratumFor`, `RepublishedIn`, `RepublishedFrom`, `CommentIn`, `CommentOn`, `UpdateIn`, `UpdateOf`).
3. **Notice Verification:** Fetched PubMed XML for all `50` linked notice PMIDs (`Retraction Notice`, `Expression of Concern`, `Published Erratum`) to verify notice titles, DOIs, and publication types.
4. **Crossref Supplementary Check:** Queried `https://api.crossref.org/works/{doi}` for the 4 retracted articles and 1 Expression of Concern record to verify `updated-by` (`retraction` / `expression_of_concern`) notices.

### Sources & Limitations
* **Primary Source:** NLM PubMed E-Utilities XML (`efetch.fcgi`), authoritative for `Retracted Publication`, `RetractionIn`, `ExpressionOfConcernIn`, and `ErratumIn`.
* **Supplementary Source:** Crossref REST API (`api.crossref.org/works/`).
* **Limitations:**
  * `5` corpus records lack a DOI (`38294744`, `38290470`, `37820676`, `28318215`, `28174351`); Crossref DOI verification is unavailable for those 5 (all 5 had clean live PubMed XML with 0 retraction/concern/erratum links).
  * `296` `CommentIn` links across `163` articles represent published correspondence/letters rather than retractions or expressions of concern and were not individually read at full-text level.
  * `9` Cochrane/preprint `UpdateOf` links point to earlier versions/preprints (`UpdateOf`) rather than retractions of the current record.
  * Local Medline extraction (`pubmed_client.py`) stores `PT` (`publication_types`) only and omits `CommentsCorrectionsList`, explaining why `ExpressionOfConcernIn` (`30113051`) and `ErratumIn` (`43` articles) were absent from local JSONL fields.

---

## 3. Special Review of the 3 Previously Identified Retracted Papers (`included`)

All 3 papers were discovered directly from the active corpus (`publication_types` containing `"Retracted Publication"` and `screening_status == "included"`) and independently confirmed via live NLM XML and Crossref:

1. **`PMID 35872926`** — *Serum Adiponectin Level in Different Stages of Type 2 Diabetic Kidney Disease: A Meta-Analysis.*
   * **DOI:** `10.1155/2022/1863243` | **Current Status:** `screening_status="included"`
   * **Verification:** Confirmed retracted on `2023-06-28`. NLM `Retracted Publication` PT + `RetractionIn` → `PMID 37416202` (`10.1155/2023/9846897`, *Comput Math Methods Med*, `"Retracted: Serum Adiponectin Level..."`, PT `Retraction Notice`) + Crossref `updated-by` (`type="retraction"`, sources: `publisher`, `retraction-watch`).
   * **Confidence:** High (Confirmed) | **Action:** Recommend manual exclusion (`screening_status -> "excluded"`).

2. **`PMID 33777345`** — *Value Analysis of Using Urinary Microalbumin in Artificial Intelligence Medical Institutions to Detect Early Renal Damage in Diabetes.*
   * **DOI:** `10.1155/2021/6678454` | **Current Status:** `screening_status="included"`
   * **Verification:** Confirmed retracted on `2022-11-17`. NLM `Retracted Publication` PT + `RetractionIn` → `PMID 36437816` (`10.1155/2022/9871586`, *J Healthc Eng*, `"Retracted: Value Analysis..."`, PT `Retraction Notice`) + Crossref `updated-by` (`type="retraction"`, sources: `publisher`, `retraction-watch`).
   * **Confidence:** High (Confirmed) | **Action:** Recommend manual exclusion (`screening_status -> "excluded"`).

3. **`PMID 28403083`** — *Subclinical hypothyroidism and the risk of chronic kidney disease in T2D subjects: A case-control and dose-response analysis.*
   * **DOI:** `10.1097/MD.0000000000006519` | **Current Status:** `screening_status="included"`
   * **Verification:** Confirmed retracted on `2023-03-10`. NLM `Retracted Publication` PT + `RetractionIn` → `PMID 36897736` (`10.1097/MD.0000000000033331`, *Medicine (Baltimore)*, `"Subclinical hypothyroidism... : Retraction."`, PT `Retraction Notice`) + Crossref `updated-by` (`type="retraction"`, sources: `publisher`, `retraction-watch`).
   * **Confidence:** High (Confirmed) | **Action:** Recommend manual exclusion (`screening_status -> "excluded"`).

---

## 4. Full Findings Table

### 4A. Confirmed Retractions & Expressions of Concern (5 Records)

| PMID | Title | DOI | Current Screening Status | Detected Publication Status | Evidence Source | Evidence Identifier / URL | Confidence | Recommended Review Action |
|---|---|---|---|---|---|---|---|---|
| `35872926` | Serum Adiponectin Level in Different Stages of Type 2 Diabetic Kidney Disease: A Meta-Analysis. | `10.1155/2022/1863243` | `included` | **Confirmed Retracted Publication** | PubMed XML + Crossref | Notice PMID [`37416202`](https://pubmed.ncbi.nlm.nih.gov/37416202/) / DOI `10.1155/2023/9846897` | High | **Exclude** (`retracted_publication`) |
| `33777345` | Value Analysis of Using Urinary Microalbumin in Artificial Intelligence Medical Institutions to Detect Early Renal Damage in Diabetes. | `10.1155/2021/6678454` | `included` | **Confirmed Retracted Publication** | PubMed XML + Crossref | Notice PMID [`36437816`](https://pubmed.ncbi.nlm.nih.gov/36437816/) / DOI `10.1155/2022/9871586` | High | **Exclude** (`retracted_publication`) |
| `28403083` | Subclinical hypothyroidism and the risk of chronic kidney disease in T2D subjects: A case-control and dose-response analysis. | `10.1097/MD.0000000000006519` | `included` | **Confirmed Retracted Publication** | PubMed XML + Crossref | Notice PMID [`36897736`](https://pubmed.ncbi.nlm.nih.gov/36897736/) / DOI `10.1097/MD.0000000000033331` | High | **Exclude** (`retracted_publication`) |
| `37667546` | Risk factors of foot ulcers in patients with end-stage renal disease on dialysis: A meta-analysis. | `10.1111/iwj.14348` | `needs_manual_review` | **Confirmed Retracted Publication** | PubMed XML + Crossref | Notice PMID [`40049754`](https://pubmed.ncbi.nlm.nih.gov/40049754/) / DOI `10.1111/iwj.70316` | High | **Exclude** (`retracted_publication`) |
| `30113051` | Metabolic and genetic response to probiotics supplementation in patients with diabetic nephropathy: a randomized, double-blind, placebo-controlled trial. | `10.1039/c8fo00888d` | `included` | **Confirmed Expression of Concern** | PubMed XML + Crossref | Notice PMID [`35312741`](https://pubmed.ncbi.nlm.nih.gov/35312741/) / DOI `10.1039/d2fo90024f` | High | **Manual Clinical Review / Downgrade or Exclude** |

### 4B. Unresolved Editorial / Potential Duplicate Cases (3 Cases / 4 Records)

| PMID | Title | DOI | Current Screening Status | Detected Status | Evidence Source | Evidence Identifier / URL | Confidence | Recommended Review Action |
|---|---|---|---|---|---|---|---|---|
| `35918261` | Comment on: Serum uric acid levels and diabetic kidney disease in patients with type 2 diabetes mellitus: A dose-response meta-analysis. | `10.1016/j.pcd.2022.07.003` | `included` | **Unresolved: Commentary Letter** (`PT=Letter`, empty abstract, no retraction/concern) | PubMed XML + Local JSONL | [`pubmed/35918261`](https://pubmed.ncbi.nlm.nih.gov/35918261/) | Medium | **Manual Review** (likely exclude as commentary letter, not primary evidence) |
| `41971206` | Assessing the Role of Statins as an Adjunctive Anti-VEGF Therapy for Clinically Significant Macular Edema (CSME) in Type 2 Diabetes Mellitus. | `10.22336/rjo.2025.80` | `needs_manual_review` | **Unresolved: Potential Duplicate Journal Publication** (`2025 Oct-Dec` vs `40698099` `2025 Apr-Jun`, no NLM `Duplicate Publication` notice) | Local JSONL + PubMed XML | [`pubmed/41971206`](https://pubmed.ncbi.nlm.nih.gov/41971206/) (linked to `40698099`) | Medium | **Manual Editorial Review** (confirm duplicate reprint & off-topic CSME scope) |
| `40698099` | Assessing the Role of Statins as an Adjunctive Anti-VEGF Therapy for Clinically Significant Macular Edema (CSME) in Type 2 Diabetes Mellitus. | `10.22336/rjo.2025.35` | `needs_manual_review` | **Unresolved: Potential Duplicate Journal Publication** (`2025 Apr-Jun` vs `41971206` `2025 Oct-Dec`, no NLM `Duplicate Publication` notice) | Local JSONL + PubMed XML | [`pubmed/40698099`](https://pubmed.ncbi.nlm.nih.gov/40698099/) (linked to `41971206`) | Medium | **Manual Editorial Review** (confirm duplicate reprint & off-topic CSME scope) |

*(Note: `42265997` in JACC and `42263157` in Circulation represent a verified legitimate joint society co-publication (`canonical_work_id="work_0d0acbf3d686"`) with 0 retraction/concern/erratum links.)*

### 4C. Confirmed Corrections / Errata (`ErratumIn`, 43 Records / 45 Notices)

All 43 records below remain valid primary/secondary publications with an official `Published Erratum` notice in NLM XML (`42` `included`, `1` `needs_manual_review`):

| # | PMID | DOI | Screening | Erratum Notice PMID(s) & DOI(s) | Recommended Review Action |
|---:|---|---|---|---|---|
| 1 | `42815506` | `10.1016/S0140-6736(26)01865-9` | `included` | `42880309` (`10.1016/S0140-6736(26)02055-6`) | Retain; log erratum reference |
| 2 | `40751239` | `10.1186/s12902-025-02006-y` | `included` | `40804608` (`10.1186/s12902-025-02021-z`) | Retain; log erratum reference |
| 3 | `39353639` | `10.1136/bmj-2024-080257` | `included` | `39572061` (`10.1136/bmj.q2605`) | Retain; check erratum if guideline numbers extracted |
| 4 | `38991584` | `10.1016/S2213-8587(24)00155-4` | `included` | `42114536` (`10.1016/S2213-8587(26)00121-X`) | Retain; log erratum reference |
| 5 | `38755195` | `10.1038/s41387-024-00285-3` | `included` | `38866744` (`10.1038/s41387-024-00304-3`) | Retain; log erratum reference |
| 6 | `38293914` | `10.1161/JAHA.123.031805` | `included` | `38471839` (`10.1161/JAHA.123.027762`) | Retain; log erratum reference |
| 7 | `38061371` | `10.1016/S2213-8587(23)00321-2` | `included` | `38301677` (`10.1016/S2213-8587(24)00033-0`), `39284330` (`10.1016/S2213-8587(24)00288-2`) | Retain; inspect errata for quantitative accuracy |
| 8 | `37952176` | `10.1001/jamacardio.2023.4664` | `included` | `38776071` (`10.1001/jamacardio.2024.1234`) | Retain; log erratum reference |
| 9 | `37547314` | `10.3389/fendo.2023.1168648` | `included` | `38318297` (`10.3389/fendo.2024.1357219`) | Retain; log erratum reference |
| 10 | `37439218` | `10.1080/13696998.2023.2235922` | `included` | `37587878` (`10.1080/13696998.2023.2245636`) | Retain; log erratum reference |
| 11 | `36856001` | `10.1002/iub.2711` | `included` | `37650586` (`10.1002/iub.2780`) | Retain; log erratum reference |
| 12 | `36633511` | `10.1111/dom.14976` | `included` | `37051782` (`10.1111/dom.15082`) | Retain; log erratum reference |
| 13 | `36328655` | `10.1016/j.jchf.2022.07.013` | `included` | `37558383` (`10.1016/j.jchf.2023.06.002`) | Retain; log erratum reference |
| 14 | `36217306` | `10.1210/clinem/dgac591` | `included` | `42485338` (`10.1210/clinem/dgag275`) | Retain; log erratum reference |
| 15 | `35961754` | `10.1016/j.cjca.2022.04.029` | `included` | `36333251` (`10.1016/j.cjca.2022.10.008`) | Retain; log erratum reference |
| 16 | `35061867` | `10.2337/dc21-1944` | `included` | `37310695` (`10.2337/dc23-er09`) | Retain; log erratum reference |
| 17 | `35023547` | `10.1093/eurheartj/ehab777` | `included` | `35023545` (`10.1093/eurheartj/ehab886`) | Retain; log erratum reference |
| 18 | `34619108` | `10.1016/S2213-8587(21)00242-4` | `included` | `35988544` (`10.1016/S2213-8587(22)00223-6`) | Retain; log erratum reference |
| 19 | `34446370` | `10.1016/j.jchf.2021.06.017` | `included` | `35654532` (`10.1016/j.jchf.2022.04.001`) | Retain; log erratum reference |
| 20 | `34016612` | `10.2337/dc20-2151` | `included` | `36228195` (`10.2337/dc22-er12`) | Retain; log erratum reference |
| 21 | `33975892` | `10.1136/bmj.n1091` | `included` | `35483730` (`10.1136/bmj.o1080`) | Retain; log erratum reference |
| 22 | `33962654` | `10.1186/s12933-021-01293-8` | `included` | `34481507` (`10.1186/s12933-021-01371-x`) | Retain; log erratum reference |
| 23 | `33441402` | `10.1136/bmj.m4573` | `included` | `35044930` (`10.1136/bmj.o109`) | Retain; log erratum reference |
| 24 | `32929089` | `10.1038/s41467-020-18386-9` | `included` | `33398036` (`10.1038/s41467-020-20663-6`) | Retain; log erratum reference |
| 25 | `32559474` | `10.1016/S2213-8587(20)30162-5` | `included` | `32593322` (`10.1016/S2213-8587(20)30217-5`) | Retain erratum note (non-diabetic scope review separate) |
| 26 | `31791665` | `10.1016/j.kint.2019.09.013` | `included` | `32331584` (`10.1016/j.kint.2020.03.009`) | Retain; log erratum reference |
| 27 | `31703120` | `10.1001/jama.2019.17380` | `included` | `32492096` (`10.1001/jama.2020.10205`) | Retain; log erratum reference |
| 28 | `31495651` | `10.1016/S2213-8587(19)30256-6` | `included` | `31669167` (`10.1016/S2213-8587(19)30354-7`) | Retain; log erratum reference |
| 29 | `31422062` | `10.1016/S2213-8587(19)30249-9` | `included` | `32085827` (`10.1016/S2213-8587(20)30037-1`) | Retain; log erratum reference |
| 30 | `31196815` | `10.1016/S2213-8587(19)30180-9` | `included` | `31324304` (`10.1016/S2213-8587(19)30221-9`) | Retain; log erratum reference |
| 31 | `31189517` | `10.1016/S2213-8587(19)30192-5` | `included` | `31320281` (`10.1016/S2213-8587(19)30246-3`) | Retain; log erratum reference |
| 32 | `30995972` | `10.1016/S0140-6736(19)30772-X` | `included` | `31084966` (`10.1016/S0140-6736(19)30939-0`) | Retain; log erratum reference |
| 33 | `30894318` | `10.1016/j.jacc.2019.03.010` | `needs_manual_review` | `31488286` (`10.1016/j.jacc.2019.07.011`), `32081294` (`10.1016/j.jacc.2019.12.016`) | Retain erratum note (pending manual guideline review) |
| 34 | `30424892` | `10.1016/S0140-6736(18)32590-X` | `included` | `32146927` (`10.1016/S0140-6736(18)33206-9`) | Retain; log erratum reference |
| 35 | `30058901` | `10.1080/17446651.2018.1455497` | `included` | `30084670` (`10.1080/17446651.2018.1466975`) | Retain; log erratum reference |
| 36 | `29888547` | `10.1111/dom.13413` | `included` | `30516008` (`10.1111/dom.13563`) | Retain; log erratum reference |
| 37 | `28187983` | `10.1016/j.kint.2016.11.023` | `included` | `28407880` (`10.1016/j.kint.2017.03.007`) | Retain; log erratum reference |
| 38 | `27585605` | `10.2337/dc16-1371` | `included` | `30674545` (`10.2337/dc19-er03`) | Retain; log erratum reference |
| 39 | `27532796` | `10.11124/JBISRIR-2016-003011` | `included` | `30204674` (`10.11124/JBISRIR-2017-003886`) | Retain; log erratum reference |
| 40 | `26399404` | `10.1007/s00125-015-3749-7` | `included` | `26546086` (`10.1007/s00125-015-3806-2`) | Retain; log erratum reference |
| 41 | `26370380` | `10.2337/dc15-1117` | `included` | `30104299` (`10.2337/dc18-er10a`) | Retain; log erratum reference |
| 42 | `26172895` | `10.1001/jama.2015.7446` | `included` | `26284731` (`10.1001/jama.2015.9237`) | Retain; log erratum reference |
| 43 | `25527749` | `10.3945/ajcn.114.094219` | `included` | `25934873` (`10.3945/ajcn.115.109223`) | Retain; log erratum reference |

*(Cleared false-positive keywords: 15 records containing `"withdrawn"`/`"withdrawal"`/`"correction"` in abstracts — e.g., `42210343`, `30793466`, `29767459`, `38837240` — refer to clinical drug/participant withdrawal or statistical correction, with 0 retraction/concern/erratum links in live PubMed XML.)*

---

## 5. Recommended Manual Decisions (No Automated Changes Applied)

1. **Immediate Exclusion upon Approval:** Exclude all **4 confirmed retracted publications** (`35872926`, `33777345`, `28403083`, `37667546`) from retrieval/indexing (`screening_status="excluded"`, `retraction_status="retracted"`).
2. **Expression of Concern Triage:** Manually review **`PMID 30113051`** (`10.1039/c8fo00888d`, `ExpressionOfConcernIn` → `35312741`) to decide whether to exclude or down-rank/warn in evidence appraisal.
3. **Editorial Triage:** Manually decide on **`PMID 35918261`** (`Comment on:` Letter, empty abstract) and **`PMID 41971206` / `40698099`** (duplicate *Romanian journal of ophthalmology* publication).
4. **Pipeline Enhancement (Future PR):** Update `PubMedClient.fetch_details` to inspect PubMed XML `<CommentsCorrectionsList>` (or Medline `EIN`/`RIN`/`ERR` tags) so Expressions of Concern and Errata are captured automatically at ingestion time.
