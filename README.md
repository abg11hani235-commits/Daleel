# Daleel (دليل) — Clinical Evidence RAG System (Part A Research Checkpoint)

An academic research prototype for an evidence-based Retrieval-Augmented Generation (RAG) system tailored for biomedical literature and clinical guidelines in **Type 2 Diabetes (T2D)** and **Chronic Kidney Disease (CKD)**.

> **Project:** Arab Open University (AOU) — TM471 Graduation Project
>
> **Topic:** Evidence-Based AI Assistant for Diabetic Kidney Disease Management
>
> **Status Disclaimer:** Daleel is an **active, in-progress research prototype**, NOT a completed or clinically validated system.

---

## 📍 Current Project Status (Part A Checkpoint)

### Completed
- **PubMed metadata collection:** 1,169 unique records retrieved and preserved locally (`data/raw/pubmed/pubmed_records.jsonl`).
- **PMCID resolution v2.0.0:** Fixed ELink merged-LinkSet cross-assignment bug, added independent IDConv cross-verification, bounded retries, Entrez global `max_tries` state isolation, and version-aware cache invalidation (`src/daleel/ingestion/pmc_client.py`, `scripts/resolve_pmcids.py`).
- **Controlled promotion & integrity validation:** Validated PMCID v2.0.0 invariants (`584` resolved, `583` not_in_pmc, `2` embargoed, `0` resolution errors, `0` DOI mismatches, `0` ambiguous mappings) — see `reports/data_collection/pmcid_v2_staging_diff.json` and `reports/data_collection/reproducibility_manifest_v2.json`.
- **Retraction audit (read-only):** Audited all 1,169 records via live NLM PubMed XML and Crossref metadata (`4` confirmed retracted publications, `1` confirmed Expression of Concern, `43` Errata, `3` unresolved editorial review cases) — see `reports/data_collection/retraction_audit_v1.md`. No screening labels or corpus records have been mutated yet.
- **Automated tests:** `44 passed` in offline pytest verification (`tests/`).

### Not Implemented / Pending (Planned for Next Phases)
- Final screening approval (including manual exclusion of confirmed retracted records and editorial review cases).
- Topic relevance audit.
- Metadata completeness audit and final dataset freeze.
- Full-text acquisition and Open Access license verification.
- Parsing and chunking.
- Embedding and vector indexing.
- Agentic RAG pipeline execution and orchestration.
- Final end-to-end clinical and retrieval evaluation.

---

## 📌 Repository Layout

> Note: Directories such as `agents/`, `preprocessing/`, `retrieval/`, and `ui/` contain initial/scaffold code from early phases and are not yet integrated into an evaluated end-to-end RAG system.

```
Daleel Graduation Project/
├── configs/               # System configurations (models, retrieval, settings)
├── data/
│   ├── raw/               # Local raw datasets (PubMed records, PMC, Guidelines)
│   ├── interim/           # Cleaned and parsed intermediate documents
│   └── processed/         # Chunked and indexed outputs (not yet finalized)
├── docs/                  # Architecture, protocol, and data dictionaries
├── reports/               # Quality audits, staging diffs, and manifests
├── scripts/               # CLI pipelines (collection, staged PMCID resolution, audits)
├── src/daleel/            # Core package
│   ├── agents/            # Agent pipeline scaffolding
│   ├── ingestion/         # E-Utilities, PMC v2.0.0 resolver, and Guideline loaders
│   ├── preprocessing/     # Text cleaning, chunking, deduplication
│   ├── retrieval/         # Dense, sparse (BM25), reranking modules
│   └── utils/             # Helpers and structured logging
├── tests/                 # Unit, audit, and PMCID regression test suite (44 tests)
└── ui/                    # Streamlit clinician UI prototype
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10+
- Virtual environment (`venv`)

### 2. Setup Environment
```powershell
# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env` and fill in your NCBI credentials:
```env
NCBI_EMAIL=your_email@example.com
NCBI_API_KEY=your_ncbi_api_key_here
NCBI_TOOL=daleel_research
```

---

## 🔬 Data Ingestion & Audit Pipelines

### Collect & Expand PubMed Evidence
```powershell
$env:PYTHONPATH="src"
python scripts/collect_pubmed.py
```

### Resolve Open-Access PMCIDs (Staged v2.0.0)
`scripts/resolve_pmcids.py` enforces staged execution and refuses in-place overwrites of the active dataset or legacy mapping:
```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe scripts/resolve_pmcids.py --help
```

### Run Quality Audit
```powershell
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe scripts/audit_pubmed.py
```

---

## 🧪 Testing

Run all unit and integration tests:
```powershell
$env:PYTHONPATH=".;src"
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Latest verified suite result: **`44 passed`** (offline regression, preprocessing, PubMed client/audit, and retrieval initialization tests).

---

## 📄 License, Reproducibility & Disclaimers
- **Academic Research Prototype:** Daleel is not a medical device and is not clinically validated.
- **NCBI / PubMed Terms:** This project utilizes NCBI/NLM E-Utilities under NCBI policies and disclaimers. See `.licenses/pubmed_database_LICENSE.txt` for details. PubMed abstracts are subject to publisher copyright and do not carry blanket public redistribution rights; updated raw PubMed dataset files are intentionally omitted from this checkpoint commit and documented via SHA256 hashes and summary counts in `reports/data_collection/reproducibility_manifest_v2.json`.
