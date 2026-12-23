"""Staged PMCID resolver for Daleel Phase 3 remediation (v2.0.0).

Safety guarantees:
- Strictly staged execution: refuses in-place overwrite of input JSONL or legacy pmcid_mapping.json.
- Uses ELink (Python list + linkname="pubmed_pmc") + independent IDConv cross-verification.
- Enforces version-aware cache invalidation, global PMCID uniqueness, and field-isolation gates.
- Never downloads full-text articles.
"""

import argparse
import copy
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from daleel.ingestion.pmc_client import PMCClient, RESOLVER_VERSION
from daleel.ingestion.pubmed_client import PubMedClient
from daleel.utils.helpers import save_jsonl
from daleel.utils.logging import logger


def build_staging_diff(
    original_records: List[Dict[str, Any]],
    staged_records: List[Dict[str, Any]],
    invariants: Dict[str, Any],
    iso_ok: bool,
    iso_violations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute a detailed diff report comparing v1 input records vs v2 staged records."""
    orig_by_pmid = {str(r["pmid"]): r for r in original_records}
    staged_by_pmid = {str(r["pmid"]): r for r in staged_records}

    v1_status_counts = Counter(r.get("pmcid_status") for r in original_records)
    v2_status_counts = Counter(r.get("pmcid_status") for r in staged_records)

    transitions = Counter()
    v1_resolved_reconciliation = []
    embargoed_records = []
    doi_mismatch_records = []
    ambiguous_records = []

    for pmid, orig in orig_by_pmid.items():
        st = staged_by_pmid[pmid]
        s1 = orig.get("pmcid_status")
        s2 = st.get("pmcid_status")
        transitions[f"{s1} -> {s2}"] += 1

        if s1 == "resolved":
            p1 = orig.get("pmcid")
            p2 = st.get("pmcid")
            outcome = (
                "exact_match"
                if (s2 == "resolved" and p1 == p2)
                else ("corrected_pmcid" if s2 == "resolved" else f"reclassified_{s2}")
            )
            v1_resolved_reconciliation.append({
                "pmid": pmid,
                "v1_pmcid": p1,
                "v2_pmcid": p2,
                "v2_status": s2,
                "outcome": outcome,
            })

        if s2 == "embargoed":
            embargoed_records.append({
                "pmid": pmid,
                "title": st.get("title"),
                "pmcid_embargoed_id": st.get("pmcid_embargoed_id"),
                "pmcid_release_date": st.get("pmcid_release_date"),
                "pmcid_live": st.get("pmcid_live"),
            })
        elif s2 == "doi_mismatch":
            doi_mismatch_records.append({"pmid": pmid, "title": st.get("title"), "doi": st.get("doi")})
        elif s2 == "ambiguous_mapping":
            ambiguous_records.append({"pmid": pmid, "title": st.get("title")})

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "resolver_version": RESOLVER_VERSION,
        "total_records": len(original_records),
        "v1_status_counts": dict(v1_status_counts),
        "v2_status_counts": dict(v2_status_counts),
        "status_transitions": dict(transitions),
        "v1_resolved_24_reconciliation": v1_resolved_reconciliation,
        "embargoed_records": embargoed_records,
        "doi_mismatch_records": doi_mismatch_records,
        "ambiguous_records": ambiguous_records,
        "validation_invariants": invariants,
        "field_isolation_passed": iso_ok,
        "field_isolation_violations": iso_violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Staged PMCID resolution for Daleel corpus (read-only input).")
    parser.add_argument("--input", type=str, default="data/raw/pubmed/pubmed_records.jsonl", help="Read-only input JSONL")
    parser.add_argument(
        "--mapping_file",
        type=str,
        default="data/raw/pubmed/pmcid_mapping_v2.json",
        help="Staged mapping JSON output path",
    )
    parser.add_argument(
        "--staged_output",
        type=str,
        default="data/raw/pubmed/pubmed_records_staged.jsonl",
        help="Staged JSONL output path (must differ from --input)",
    )
    parser.add_argument(
        "--diff_report",
        type=str,
        default="reports/data_collection/pmcid_v2_staging_diff.json",
        help="Staging diff report JSON path",
    )
    parser.add_argument("--batch_size", type=int, default=50, help="Batch size for ELink")
    parser.add_argument("--idconv_batch_size", type=int, default=200, help="Batch size for IDConv")
    parser.add_argument("--delay", type=float, default=0.15, help="Delay between batches in seconds")
    parser.add_argument("--ignore_cache", action="store_true", help="Ignore existing mapping cache and resolve fresh")
    parser.add_argument("--dry_run", action="store_true", help="Inspect resolution requirements without modifying files")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    staged_path = Path(args.staged_output).resolve()
    mapping_path = Path(args.mapping_file).resolve()
    diff_path = Path(args.diff_report).resolve()
    legacy_mapping_path = Path("data/raw/pubmed/pmcid_mapping.json").resolve()

    if not input_path.exists():
        logger.error(f"Input file not found at {input_path}")
        return 1

    # Absolute safety guards: forbid mutating production input or legacy v1 cache
    if staged_path == input_path:
        logger.error("SAFETY BLOCK: --staged_output must not equal --input (read-only staging enforced).")
        return 1
    if mapping_path == legacy_mapping_path:
        logger.error("SAFETY BLOCK: --mapping_file must not overwrite legacy pmcid_mapping.json.")
        return 1

    logger.info("=== Daleel Phase 3 Remediation: Staged PMCID Resolution (v2.0.0) ===")
    records_map = PubMedClient.load_existing_records(input_path)
    original_records = list(records_map.values())
    pmids_all = [str(r["pmid"]).strip() for r in original_records if r.get("pmid")]
    stored_dois = {str(r["pmid"]).strip(): r.get("doi") for r in original_records if r.get("pmid")}
    logger.info(f"Loaded {len(original_records)} read-only records from {input_path}")

    pmc_client = PMCClient()

    existing_mapping: Dict[str, Dict[str, Any]] = {}
    if not args.ignore_cache and mapping_path.exists():
        try:
            with open(mapping_path, "r", encoding="utf-8") as f:
                existing_mapping = json.load(f)
            logger.info(f"Loaded {len(existing_mapping)} entries from {mapping_path}")
        except Exception as e:
            logger.warning(f"Could not read cache {mapping_path}; resolving fresh: {e}")

    pmids_to_resolve = (
        pmids_all if args.ignore_cache else pmc_client.filter_uncached_or_invalid_pmids(pmids_all, existing_mapping)
    )
    valid_cached = {p: existing_mapping[p] for p in pmids_all if p not in set(pmids_to_resolve) and p in existing_mapping}

    logger.info(f"Total PMIDs: {len(pmids_all)} | Valid v2 cached: {len(valid_cached)} | To resolve: {len(pmids_to_resolve)}")

    if args.dry_run:
        logger.info("[DRY RUN] Staging simulation complete. No network calls or file writes executed.")
        return 0

    new_reconciled: Dict[str, Dict[str, Any]] = {}
    if pmids_to_resolve:
        elink_res = pmc_client.resolve_pmcids(
            pmids_to_resolve,
            batch_size=args.batch_size,
            delay_sec=args.delay,
        )
        idconv_res = pmc_client.fetch_idconv_all(
            pmids_to_resolve,
            batch_size=args.idconv_batch_size,
            delay_sec=args.delay,
        )
        target_dois = {p: stored_dois.get(p) for p in pmids_to_resolve}
        new_reconciled = pmc_client.reconcile_with_idconv(elink_res, idconv_res, target_dois)

    combined_mapping = {p: (new_reconciled[p] if p in new_reconciled else valid_cached[p]) for p in pmids_all if (p in new_reconciled or p in valid_cached)}

    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(combined_mapping, f, indent=2)
    logger.info(f"Saved staged mapping table ({len(combined_mapping)} entries) to {mapping_path}")

    invariants = pmc_client.validate_mapping_invariants(original_records, combined_mapping)

    staged_records = copy.deepcopy(original_records)
    staged_records, status_counts = pmc_client.apply_pmcid_mapping(staged_records, combined_mapping)
    iso_ok, iso_violations = pmc_client.verify_field_isolation(original_records, staged_records)

    diff_report = build_staging_diff(original_records, staged_records, invariants, iso_ok, iso_violations)
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    with open(diff_path, "w", encoding="utf-8") as f:
        json.dump(diff_report, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved staging diff report to {diff_path}")

    if not invariants["passed"] or not iso_ok:
        logger.error(f"STAGING VALIDATION FAILED: invariants_passed={invariants['passed']}, field_isolation={iso_ok}")
        return 2

    staged_path.parent.mkdir(parents=True, exist_ok=True)
    save_jsonl(staged_records, str(staged_path))
    logger.info(f"Saved validated staged corpus ({len(staged_records)} records) to {staged_path}")
    logger.info(f"Resolution counts by status: {status_counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
