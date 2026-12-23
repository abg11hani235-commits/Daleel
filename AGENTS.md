# Daleel Graduation Project Workspace Guidelines

- Activate or invoke `.venv\Scripts\python.exe` for scripts and `pytest` runs; never commit `.env` (`NCBI_API_KEY`, `NCBI_EMAIL`).
- Keep PubMed/PMC ingestion idempotent: create a timestamped backup before writes, merge on `pmid`, preserve `_provenance`, and never overwrite raw JSONL corpora with blind `"w"` mode.
- Verify landmark trial PMIDs and titles against retrieved metadata (e.g., FIDELIO-DKD is PMID `33264825`, not `33264271`) and exclude non-diabetic CKD false positives (such as `FIND-CKD`).
- Record major architectural choices in `docs/decisions_log.md`.
