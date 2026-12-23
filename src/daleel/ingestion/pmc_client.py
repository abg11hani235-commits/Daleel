"""PubMed Central (PMC) client for PMCID resolution and full-text retrieval.

Phase 3 Remediation (v2.0.0):
- Fixes ELink batch collapse by passing a Python list (never comma-joined string)
  with linkname="pubmed_pmc" and strict len(IdList) == 1 LinkSet validation.
- Single-layer bounded retries (disables Biopython nested Entrez.max_tries amplification).
- Independent cross-verification via NCBI PMC ID Converter API (DOI & live/embargo checks).
- Global PMCID uniqueness, field-isolation verification, and version-aware cache invalidation.
- Full-text downloading remains strictly deferred to Phase 4.
"""

import os
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import requests
from Bio import Entrez
from dotenv import find_dotenv, load_dotenv
from daleel.utils.logging import logger


RESOLVER_VERSION = "2.0.0"
IDCONV_API_URL = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/"
PMCID_PATTERN = re.compile(r"^PMC\d+$")

PMCID_ALLOWED_FIELDS = frozenset({
    "pmcid",
    "pmcid_status",
    "pmcid_resolved_at",
    "pmcid_live",
    "pmcid_release_date",
    "pmcid_embargoed_id",
    "pmcid_oa_status",
    "pmcid_doi_verified",
    "pmcid_resolver_version",
})

VALID_CACHE_STATUSES = frozenset({"resolved", "not_in_pmc", "embargoed"})

# Guards scoped Entrez.max_tries swaps across PMCClient calls in the same process.
# Note: External Entrez callers (e.g., PubMedClient) do not share this lock, so
# concurrent multi-threaded Entrez calls across different clients are not thread-safe.
_ENTREZ_RETRY_LOCK = threading.RLock()


class _StructuralELinkError(ValueError):
    """Raised when ELink returns a merged or incomplete LinkSet structure."""


class PMCClient:
    """Client for NCBI PMC E-Utilities and ID Converter verification."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        email: Optional[str] = None,
        tool: str = "daleel_research",
    ):
        load_dotenv(find_dotenv(usecwd=True))
        self.email = email or os.getenv("NCBI_EMAIL") or os.getenv("USER_EMAIL")
        self.api_key = api_key or os.getenv("NCBI_API_KEY")
        self.tool = tool or os.getenv("NCBI_TOOL", "daleel_research")

        Entrez.email = self.email
        Entrez.tool = self.tool
        if self.api_key:
            Entrez.api_key = self.api_key

    def _fetch_elink_records(self, clean_pmids: List[str]) -> Any:
        """Execute Entrez.elink with scoped Entrez.max_tries=1, restoring prior value."""
        with _ENTREZ_RETRY_LOCK:
            prev_max_tries = getattr(Entrez, "max_tries", 3)
            Entrez.max_tries = 1
            try:
                # CRITICAL: Pass Python list (NOT comma-joined string) so ELink
                # returns one LinkSet per PMID; restrict to linkname="pubmed_pmc".
                with Entrez.elink(
                    dbfrom="pubmed",
                    db="pmc",
                    id=clean_pmids,
                    linkname="pubmed_pmc",
                ) as handle:
                    return Entrez.read(handle)
            finally:
                Entrez.max_tries = prev_max_tries

    @staticmethod
    def _normalize_doi(doi: Optional[str]) -> str:
        return (doi or "").strip().lower()

    def resolve_pmcid_batch(
        self,
        batch_pmids: List[str],
        max_retries: int = 3,
        allow_single_fallback: bool = True,
    ) -> Dict[str, Dict[str, Any]]:
        """Resolve a batch of PMIDs to PMCIDs via NCBI ELink (one LinkSet per PMID)."""
        now_utc = datetime.now(timezone.utc).isoformat()
        clean_pmids = [str(p).strip() for p in batch_pmids if str(p).strip()]
        results: Dict[str, Dict[str, Any]] = {}

        if not clean_pmids:
            return results

        expected_set = set(clean_pmids)
        structural_failure: Optional[str] = None
        last_error: Optional[str] = None

        for attempt in range(max(1, max_retries)):
            try:
                records = self._fetch_elink_records(clean_pmids)

                parsed: Dict[str, Dict[str, Any]] = {}
                for item in records:
                    id_list = [str(x).strip() for x in item.get("IdList", [])]
                    if len(id_list) != 1:
                        raise _StructuralELinkError(
                            f"ELink returned non-unit LinkSet IdList (len={len(id_list)}); "
                            "refusing cross-batch assignment."
                        )

                    src_id = id_list[0]
                    if src_id not in expected_set:
                        raise _StructuralELinkError(
                            f"ELink returned unexpected PMID {src_id!r} not in batch."
                        )

                    pmc_ids: List[str] = []
                    for link_db in item.get("LinkSetDb", []):
                        if link_db.get("LinkName") == "pubmed_pmc":
                            for lnk in link_db.get("Link", []):
                                raw_id = lnk.get("Id")
                                if raw_id:
                                    pmc_ids.append(f"PMC{str(raw_id).strip()}")

                    pmc_ids = list(dict.fromkeys(pmc_ids))

                    if len(pmc_ids) == 1:
                        parsed[src_id] = {
                            "pmcid": pmc_ids[0],
                            "status": "resolved",
                            "resolved_at": now_utc,
                            "resolution_method": "ncbi_elink_pubmed_pmc",
                            "resolver_version": RESOLVER_VERSION,
                        }
                    elif len(pmc_ids) > 1:
                        parsed[src_id] = {
                            "pmcid": None,
                            "candidate_pmcids": pmc_ids,
                            "status": "ambiguous_mapping",
                            "resolved_at": now_utc,
                            "resolution_method": "ncbi_elink_pubmed_pmc",
                            "resolver_version": RESOLVER_VERSION,
                        }
                    else:
                        parsed[src_id] = {
                            "pmcid": None,
                            "status": "not_in_pmc",
                            "resolved_at": now_utc,
                            "resolution_method": "ncbi_elink_pubmed_pmc",
                            "resolver_version": RESOLVER_VERSION,
                        }

                missing_from_response = expected_set - set(parsed.keys())
                if missing_from_response:
                    raise _StructuralELinkError(
                        f"ELink response omitted {len(missing_from_response)} PMIDs: "
                        f"{sorted(missing_from_response)[:5]}"
                    )

                return parsed

            except _StructuralELinkError as se:
                structural_failure = str(se)
                logger.warning(f"ELink structural anomaly for {len(clean_pmids)} IDs: {se}")
                break
            except Exception as e:
                last_error = str(e)
                logger.warning(
                    f"ELink batch resolution attempt {attempt + 1}/{max_retries} "
                    f"failed for {len(clean_pmids)} IDs: {e}"
                )
                if attempt < max_retries - 1:
                    time.sleep(min(2.0 ** attempt, 8.0))

        # Only trigger single-PMID fallback on structural anomalies (never amplify transport outages)
        if structural_failure and allow_single_fallback and len(clean_pmids) > 1:
            logger.info(
                f"Falling back to single-PMID ELink resolution for {len(clean_pmids)} IDs "
                "due to structural anomaly..."
            )
            consecutive_transport_errors = 0
            for idx, pmid in enumerate(clean_pmids):
                if consecutive_transport_errors >= 3:
                    logger.error("Fallback circuit breaker triggered after 3 consecutive errors.")
                    for rem in clean_pmids[idx:]:
                        results[rem] = {
                            "pmcid": None,
                            "status": "resolution_error",
                            "error": "Fallback aborted by circuit breaker",
                            "resolved_at": now_utc,
                            "resolution_method": "ncbi_elink_pubmed_pmc",
                            "resolver_version": RESOLVER_VERSION,
                        }
                    break
                single_res = self.resolve_pmcid_batch(
                    [pmid], max_retries=1, allow_single_fallback=False
                )
                results.update(single_res)
                if single_res.get(pmid, {}).get("status") == "resolution_error":
                    consecutive_transport_errors += 1
                else:
                    consecutive_transport_errors = 0
                time.sleep(0.15)
            return results

        err_msg = structural_failure or last_error or "ELink resolution failed"
        for pmid in clean_pmids:
            results[pmid] = {
                "pmcid": None,
                "status": "resolution_error",
                "error": err_msg,
                "resolved_at": now_utc,
                "resolution_method": "ncbi_elink_pubmed_pmc",
                "resolver_version": RESOLVER_VERSION,
            }
        return results

    def resolve_pmcids(
        self,
        pmids: List[str],
        batch_size: int = 50,
        delay_sec: float = 0.15,
        max_retries: int = 3,
    ) -> Dict[str, Dict[str, Any]]:
        """Resolve PMIDs via ELink in bounded, rate-limited batches."""
        all_results: Dict[str, Dict[str, Any]] = {}
        total = len(pmids)
        if total == 0:
            return all_results

        logger.info(f"Resolving PMCIDs via ELink for {total} PMIDs in batches of {batch_size}...")
        for i in range(0, total, batch_size):
            batch = pmids[i : i + batch_size]
            batch_res = self.resolve_pmcid_batch(batch, max_retries=max_retries)
            all_results.update(batch_res)

            resolved_cnt = sum(1 for v in batch_res.values() if v.get("status") == "resolved")
            err_cnt = sum(1 for v in batch_res.values() if v.get("status") == "resolution_error")
            logger.info(
                f"ELink batch {i // batch_size + 1}/{(total + batch_size - 1) // batch_size}: "
                f"{resolved_cnt}/{len(batch)} resolved, {err_cnt} errors."
            )
            if delay_sec > 0 and i + batch_size < total:
                time.sleep(delay_sec)

        return all_results

    def fetch_idconv_batch(
        self,
        batch_pmids: List[str],
        max_retries: int = 3,
        timeout: float = 25.0,
    ) -> Dict[str, Dict[str, Any]]:
        """Query NCBI PMC ID Converter API for a batch of up to 200 PMIDs."""
        clean_pmids = [str(p).strip() for p in batch_pmids if str(p).strip()]
        if not clean_pmids:
            return {}

        last_err: Optional[str] = None
        for attempt in range(max(1, max_retries)):
            try:
                resp = requests.get(
                    IDCONV_API_URL,
                    params={
                        "ids": ",".join(clean_pmids),
                        "format": "json",
                        "tool": self.tool,
                        "email": self.email,
                    },
                    timeout=timeout,
                )
                resp.raise_for_status()
                payload = resp.json()
                if payload.get("status") != "ok":
                    raise ValueError(f"IDConv returned non-ok status: {payload.get('status')}")

                out: Dict[str, Dict[str, Any]] = {}
                for rec in payload.get("records", []):
                    req_id = str(rec.get("requested-id", "")).strip()
                    if req_id:
                        out[req_id] = rec

                missing = set(clean_pmids) - set(out.keys())
                for m in missing:
                    out[m] = {"status": "idconv_error", "errmsg": "PMID omitted from IDConv response"}
                return out
            except Exception as e:
                last_err = str(e)
                logger.warning(
                    f"IDConv batch attempt {attempt + 1}/{max_retries} failed for {len(clean_pmids)} IDs: {e}"
                )
                if attempt < max_retries - 1:
                    time.sleep(min(2.0 ** attempt, 8.0))

        return {
            pmid: {"status": "idconv_error", "errmsg": last_err or "IDConv request failed"}
            for pmid in clean_pmids
        }

    def fetch_idconv_all(
        self,
        pmids: List[str],
        batch_size: int = 200,
        delay_sec: float = 0.15,
        max_retries: int = 3,
    ) -> Dict[str, Dict[str, Any]]:
        """Query PMC ID Converter API for all target PMIDs in batches."""
        all_idconv: Dict[str, Dict[str, Any]] = {}
        total = len(pmids)
        if total == 0:
            return all_idconv

        logger.info(f"Cross-checking {total} PMIDs via PMC ID Converter API in batches of {batch_size}...")
        for i in range(0, total, batch_size):
            batch = pmids[i : i + batch_size]
            all_idconv.update(self.fetch_idconv_batch(batch, max_retries=max_retries))
            if delay_sec > 0 and i + batch_size < total:
                time.sleep(delay_sec)
        return all_idconv

    def reconcile_with_idconv(
        self,
        elink_results: Dict[str, Dict[str, Any]],
        idconv_results: Dict[str, Dict[str, Any]],
        stored_dois: Optional[Dict[str, Optional[str]]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """Reconcile ELink resolution with IDConv DOI, PMCID, and live/embargo metadata."""
        now_utc = datetime.now(timezone.utc).isoformat()
        reconciled: Dict[str, Dict[str, Any]] = {}
        doi_lookup = stored_dois or {}

        for pmid, el in elink_results.items():
            el_status = el.get("status")
            el_pmcid = el.get("pmcid")
            el_time = el.get("resolved_at", now_utc)
            idc = idconv_results.get(pmid, {})
            idc_status = idc.get("status")
            idc_pmcid = idc.get("pmcid")

            # Preserve explicit ELink errors or ambiguities
            if el_status in {"resolution_error", "ambiguous_mapping"}:
                reconciled[pmid] = {
                    **el,
                    "pmcid": None,
                    "pmcid_live": None,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": None,
                    "pmcid_doi_verified": None,
                    "resolver_version": RESOLVER_VERSION,
                }
                continue

            # Never silently fall back if IDConv failed at transport level
            if idc_status == "idconv_error" or not idc:
                reconciled[pmid] = {
                    "pmcid": None,
                    "status": "resolution_error",
                    "error": idc.get("errmsg", "Missing IDConv cross-check response"),
                    "resolved_at": el_time,
                    "pmcid_live": None,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": None,
                    "pmcid_doi_verified": None,
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }
                continue

            # Explicit embargo handling (IDConv live=False)
            if idc_pmcid and idc.get("live") is False:
                reconciled[pmid] = {
                    "pmcid": None,  # Keep non-downloadable until release date
                    "status": "embargoed",
                    "resolved_at": el_time,
                    "pmcid_live": False,
                    "pmcid_release_date": idc.get("release-date"),
                    "pmcid_embargoed_id": idc_pmcid,
                    "pmcid_oa_status": "embargoed",
                    "pmcid_doi_verified": self._check_doi_match(doi_lookup.get(pmid), idc.get("doi")),
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }
                continue

            # Both ELink and IDConv report a live PMCID
            if el_pmcid and idc_pmcid:
                if el_pmcid != idc_pmcid:
                    reconciled[pmid] = {
                        "pmcid": None,
                        "candidate_pmcids": [el_pmcid, idc_pmcid],
                        "status": "ambiguous_mapping",
                        "error": f"ELink ({el_pmcid}) disagrees with IDConv ({idc_pmcid})",
                        "resolved_at": el_time,
                        "pmcid_live": None,
                        "pmcid_release_date": None,
                        "pmcid_embargoed_id": None,
                        "pmcid_oa_status": None,
                        "pmcid_doi_verified": None,
                        "resolution_method": "ncbi_elink_plus_idconv",
                        "resolver_version": RESOLVER_VERSION,
                    }
                    continue

                doi_status = self._check_doi_match(doi_lookup.get(pmid), idc.get("doi"))
                if doi_status is False:
                    reconciled[pmid] = {
                        "pmcid": None,
                        "candidate_pmcid": el_pmcid,
                        "status": "doi_mismatch",
                        "stored_doi": self._normalize_doi(doi_lookup.get(pmid)),
                        "idconv_doi": self._normalize_doi(idc.get("doi")),
                        "resolved_at": el_time,
                        "pmcid_live": None,
                        "pmcid_release_date": None,
                        "pmcid_embargoed_id": None,
                        "pmcid_oa_status": None,
                        "pmcid_doi_verified": False,
                        "resolution_method": "ncbi_elink_plus_idconv",
                        "resolver_version": RESOLVER_VERSION,
                    }
                    continue

                reconciled[pmid] = {
                    "pmcid": el_pmcid,
                    "status": "resolved",
                    "resolved_at": el_time,
                    "pmcid_live": True,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": "unverified",
                    "pmcid_doi_verified": doi_status,
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }
                continue

            # Disagreement where one says present (and live) and the other says absent
            if el_pmcid or idc_pmcid:
                reconciled[pmid] = {
                    "pmcid": None,
                    "candidate_pmcids": [x for x in (el_pmcid, idc_pmcid) if x],
                    "status": "ambiguous_mapping",
                    "error": f"Presence mismatch: ELink={el_pmcid}, IDConv={idc_pmcid}",
                    "resolved_at": el_time,
                    "pmcid_live": None,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": None,
                    "pmcid_doi_verified": None,
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }
                continue

            # Both ELink and IDConv confirm absence in PMC
            if el_status == "not_in_pmc" and idc_status == "error" and "not found in pmc" in (idc.get("errmsg") or "").lower():
                reconciled[pmid] = {
                    "pmcid": None,
                    "status": "not_in_pmc",
                    "resolved_at": el_time,
                    "pmcid_live": None,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": None,
                    "pmcid_doi_verified": None,
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }
            else:
                reconciled[pmid] = {
                    "pmcid": None,
                    "status": "resolution_error",
                    "error": f"Unexpected IDConv state: {idc}",
                    "resolved_at": el_time,
                    "pmcid_live": None,
                    "pmcid_release_date": None,
                    "pmcid_embargoed_id": None,
                    "pmcid_oa_status": None,
                    "pmcid_doi_verified": None,
                    "resolution_method": "ncbi_elink_plus_idconv",
                    "resolver_version": RESOLVER_VERSION,
                }

        return reconciled

    @classmethod
    def _check_doi_match(cls, stored_doi: Optional[str], api_doi: Optional[str]) -> Any:
        s_doi = cls._normalize_doi(stored_doi)
        a_doi = cls._normalize_doi(api_doi)
        if s_doi and a_doi:
            return s_doi == a_doi
        return "unverified_missing_doi"

    @staticmethod
    def filter_uncached_or_invalid_pmids(
        pmids: List[str],
        existing_mapping: Dict[str, Dict[str, Any]],
    ) -> List[str]:
        """Return PMIDs not present in valid, version-current cache entries."""
        to_resolve: List[str] = []
        for pmid in pmids:
            entry = existing_mapping.get(pmid)
            if not entry:
                to_resolve.append(pmid)
                continue
            if entry.get("resolver_version") != RESOLVER_VERSION:
                to_resolve.append(pmid)
                continue
            if entry.get("status") not in VALID_CACHE_STATUSES:
                to_resolve.append(pmid)
                continue
        return to_resolve

    @staticmethod
    def validate_mapping_invariants(
        records: List[Dict[str, Any]],
        mapping: Dict[str, Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Validate strict identity, uniqueness, embargo, and error-isolation invariants."""
        record_pmids = {str(r.get("pmid", "")).strip() for r in records if r.get("pmid")}
        mapping_pmids = set(mapping.keys())

        missing_pmids = sorted(record_pmids - mapping_pmids)
        extra_pmids = sorted(mapping_pmids - record_pmids)

        status_counts = Counter(v.get("status", "unknown") for v in mapping.values())
        invalid_formats = []
        pmcid_to_pmids: Dict[str, List[str]] = {}
        embargo_violations = []
        oa_violations = []
        doi_mismatch_pmids = []

        for pmid in sorted(record_pmids & mapping_pmids):
            entry = mapping[pmid]
            st = entry.get("status")
            pmc = entry.get("pmcid")

            if st == "doi_mismatch":
                doi_mismatch_pmids.append(pmid)

            if pmc is not None:
                if not PMCID_PATTERN.match(str(pmc)):
                    invalid_formats.append({"pmid": pmid, "pmcid": pmc})
                pmcid_to_pmids.setdefault(str(pmc), []).append(pmid)

            if st == "resolved":
                if not pmc:
                    invalid_formats.append({"pmid": pmid, "pmcid": pmc, "reason": "resolved_without_pmcid"})
                if entry.get("pmcid_oa_status") != "unverified":
                    oa_violations.append({"pmid": pmid, "pmcid_oa_status": entry.get("pmcid_oa_status")})

            if st == "embargoed":
                if pmc is not None or entry.get("pmcid_live") is not False:
                    embargo_violations.append({"pmid": pmid, "entry": entry})

        duplicate_pmcids = {k: v for k, v in pmcid_to_pmids.items() if len(v) > 1}

        passed = (
            len(missing_pmids) == 0
            and len(extra_pmids) == 0
            and status_counts.get("resolution_error", 0) == 0
            and status_counts.get("ambiguous_mapping", 0) == 0
            and len(doi_mismatch_pmids) == 0
            and len(invalid_formats) == 0
            and len(duplicate_pmcids) == 0
            and len(embargo_violations) == 0
            and len(oa_violations) == 0
        )

        return {
            "passed": passed,
            "total_records": len(record_pmids),
            "total_mapped_keys": len(mapping_pmids),
            "status_counts": dict(status_counts),
            "missing_pmids": missing_pmids,
            "extra_pmids": extra_pmids,
            "invalid_pmcid_formats": invalid_formats,
            "duplicate_pmcids": duplicate_pmcids,
            "doi_mismatch_pmids": doi_mismatch_pmids,
            "embargo_violations": embargo_violations,
            "oa_violations": oa_violations,
            "unique_live_pmcids": len(pmcid_to_pmids),
        }

    @staticmethod
    def apply_pmcid_mapping(
        records: List[Dict[str, Any]],
        mapping: Dict[str, Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
        """Apply validated PMCID mapping to dataset records, mutating PMCID fields only."""
        counts: Counter = Counter()

        for r in records:
            pmid = str(r.get("pmid", "")).strip()
            if pmid in mapping:
                info = mapping[pmid]
                st = info.get("status", "resolution_error")
                r["pmcid"] = info.get("pmcid")
                r["pmcid_status"] = st
                r["pmcid_resolved_at"] = info.get("resolved_at")
                r["pmcid_live"] = info.get("pmcid_live")
                r["pmcid_release_date"] = info.get("pmcid_release_date")
                r["pmcid_embargoed_id"] = info.get("pmcid_embargoed_id")
                r["pmcid_oa_status"] = info.get("pmcid_oa_status")
                r["pmcid_doi_verified"] = info.get("pmcid_doi_verified")
                r["pmcid_resolver_version"] = info.get("resolver_version", RESOLVER_VERSION)
                counts[st] += 1
            else:
                r["pmcid"] = None
                r["pmcid_status"] = "unmapped"
                r["pmcid_resolved_at"] = None
                r["pmcid_live"] = None
                r["pmcid_release_date"] = None
                r["pmcid_embargoed_id"] = None
                r["pmcid_oa_status"] = None
                r["pmcid_doi_verified"] = None
                r["pmcid_resolver_version"] = RESOLVER_VERSION
                counts["unmapped"] += 1

        return records, dict(counts)

    @staticmethod
    def verify_field_isolation(
        original_records: List[Dict[str, Any]],
        staged_records: List[Dict[str, Any]],
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Verify that zero non-PMCID fields were modified during staging."""
        violations: List[Dict[str, Any]] = []
        if len(original_records) != len(staged_records):
            violations.append({
                "reason": "record_count_mismatch",
                "original": len(original_records),
                "staged": len(staged_records),
            })
            return False, violations

        orig_by_pmid = {str(r.get("pmid", "")).strip(): r for r in original_records}
        staged_by_pmid = {str(r.get("pmid", "")).strip(): r for r in staged_records}

        if set(orig_by_pmid.keys()) != set(staged_by_pmid.keys()):
            violations.append({"reason": "pmid_set_mismatch"})
            return False, violations

        for pmid, orig in orig_by_pmid.items():
            staged = staged_by_pmid[pmid]
            all_keys = (set(orig.keys()) | set(staged.keys())) - PMCID_ALLOWED_FIELDS
            for k in sorted(all_keys):
                if orig.get(k) != staged.get(k):
                    violations.append({"pmid": pmid, "field": k})
                    if len(violations) >= 50:
                        return False, violations

        return len(violations) == 0, violations

    def fetch_full_text(self, pmcid: str):
        """Retrieve full text XML/JSON for a PMC article (deferred to Phase 4)."""
        raise NotImplementedError("Full-text downloading is strictly deferred to Phase 4 per project safety rules.")
