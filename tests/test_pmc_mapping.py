"""Offline unit and regression tests for PMC mapping client and PMCID resolution.

Covers:
1. Merged-LinkSet bug reproduction and prevention of cross-PMID assignment.
2. Python list & linkname="pubmed_pmc" passed to Entrez.elink.
3. Fail-closed behavior on merged/omitted LinkSets when fallback is disabled.
4. Bounded retry behavior without retry amplification (459-call prevention).
5. Independent IDConv cross-verification: DOI mismatch, embargoed (live=False), and disagreement handling.
6. Global duplicate PMCID detection blocking staging validation.
7. Explicit status accounting (resolved, not_in_pmc, embargoed, resolution_error, doi_mismatch, ambiguous_mapping).
8. Version-aware cache invalidation (re-queueing unversioned v1 and error entries).
9. Strict staging field isolation (non-PMCID fields byte-identical).
10. Phase 4 full-text download safety guard (NotImplementedError).
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from daleel.ingestion.pmc_client import PMCClient


@pytest.fixture
def pmc_client():
    return PMCClient()


def test_pmc_client_initialization(pmc_client):
    assert pmc_client is not None
    assert pmc_client.email is not None


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_elink_passes_python_list_and_linkname(mock_read, mock_elink, pmc_client):
    mock_elink.return_value.__enter__.return_value = MagicMock()
    mock_read.return_value = [
        {"IdList": ["36331190"], "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "7614055"}]}]},
        {"IdList": ["30990260"], "LinkSetDb": []},
    ]

    results = pmc_client.resolve_pmcid_batch(["36331190", "30990260"])
    assert mock_elink.called
    kwargs = mock_elink.call_args.kwargs
    assert isinstance(kwargs["id"], list), "Entrez.elink id must be a list, never a comma-joined string"
    assert kwargs["id"] == ["36331190", "30990260"]
    assert kwargs.get("linkname") == "pubmed_pmc"
    assert results["36331190"]["pmcid"] == "PMC7614055"
    assert results["36331190"]["status"] == "resolved"
    assert results["30990260"]["pmcid"] is None
    assert results["30990260"]["status"] == "not_in_pmc"


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_merged_linkset_bug_triggers_fallback_no_cross_assignment(mock_read, mock_elink, pmc_client):
    """Reproduces the exact v1 bug payload where Entrez returns 1 merged LinkSet for 2 PMIDs."""
    mock_elink.return_value.__enter__.return_value = MagicMock()
    merged_bug_response = [
        {
            "IdList": ["42964092", "42823485"],
            "LinkSetDb": [
                {
                    "LinkName": "pubmed_pmc",
                    "Link": [{"Id": "13768187"}, {"Id": "13719300"}],
                }
            ],
        }
    ]
    unit_resp_1 = [
        {"IdList": ["42964092"], "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "13719300"}]}]}
    ]
    unit_resp_2 = [
        {"IdList": ["42823485"], "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "13768187"}]}]}
    ]
    mock_read.side_effect = [merged_bug_response, unit_resp_1, unit_resp_2]

    results = pmc_client.resolve_pmcid_batch(["42964092", "42823485"], max_retries=1)
    assert results["42964092"]["pmcid"] == "PMC13719300"
    assert results["42964092"]["status"] == "resolved"
    assert results["42823485"]["pmcid"] == "PMC13768187"
    assert results["42823485"]["status"] == "resolved"


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_merged_linkset_without_fallback_fails_closed(mock_read, mock_elink, pmc_client):
    mock_elink.return_value.__enter__.return_value = MagicMock()
    mock_read.return_value = [
        {
            "IdList": ["42964092", "42823485"],
            "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "13768187"}]}],
        }
    ]

    results = pmc_client.resolve_pmcid_batch(["42964092", "42823485"], max_retries=1, allow_single_fallback=False)
    assert results["42964092"]["pmcid"] is None
    assert results["42964092"]["status"] == "resolution_error"
    assert results["42823485"]["pmcid"] is None
    assert results["42823485"]["status"] == "resolution_error"


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_omitted_pmid_in_elink_not_marked_not_in_pmc(mock_read, mock_elink, pmc_client):
    mock_elink.return_value.__enter__.return_value = MagicMock()
    # Second PMID omitted completely from ELink response
    mock_read.return_value = [
        {"IdList": ["42964092"], "LinkSetDb": []},
    ]

    results = pmc_client.resolve_pmcid_batch(["42964092", "30990260"], max_retries=1, allow_single_fallback=False)
    assert results["30990260"]["status"] == "resolution_error"
    assert results["30990260"]["pmcid"] is None


@patch("daleel.ingestion.pmc_client.time.sleep", return_value=None)
@patch("daleel.ingestion.pmc_client.Entrez.elink")
def test_nested_retry_bounded_on_transport_outage(mock_elink, mock_sleep, pmc_client):
    """Ensure a transport failure on a 50-PMID batch does NOT trigger 50-PMID retry amplification."""
    mock_elink.side_effect = RuntimeError("NCBI transport timeout")
    batch = [str(1000 + i) for i in range(50)]

    results = pmc_client.resolve_pmcid_batch(batch, max_retries=3)
    # Must NOT amplify into 50+ individual fallback attempts on a transport outage
    assert mock_elink.call_count <= 3
    assert len(results) == 50
    for pmid in batch:
        assert results[pmid]["status"] == "resolution_error"
        assert results[pmid]["pmcid"] is None


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_multiple_pmcids_for_single_pmid_marked_ambiguous(mock_read, mock_elink, pmc_client):
    mock_elink.return_value.__enter__.return_value = MagicMock()
    mock_read.return_value = [
        {
            "IdList": ["12345"],
            "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "111"}, {"Id": "222"}]}],
        }
    ]

    results = pmc_client.resolve_pmcid_batch(["12345"], max_retries=1)
    assert results["12345"]["status"] == "ambiguous_mapping"
    assert results["12345"]["pmcid"] is None


def test_reconcile_idconv_doi_mismatch_and_embargo(pmc_client):
    elink_res = {
        "1001": {"pmcid": "PMC1001", "status": "resolved", "resolved_at": "2026-12-07T00:00:00Z"},
        "42566081": {"pmcid": None, "status": "not_in_pmc", "resolved_at": "2026-12-07T00:00:00Z"},
        "30990260": {"pmcid": None, "status": "not_in_pmc", "resolved_at": "2026-12-07T00:00:00Z"},
        "2002": {"pmcid": "PMC2002", "status": "resolved", "resolved_at": "2026-12-07T00:00:00Z"},
    }
    idconv_res = {
        "1001": {"pmid": 1001, "pmcid": "PMC1001", "doi": "10.1000/wrong", "requested-id": "1001"},
        "42566081": {
            "pmid": 42566081,
            "pmcid": "PMC13451175",
            "doi": "10.1007/s40199-026-00637-7",
            "live": False,
            "release-date": "2027-08-07",
            "requested-id": "42566081",
        },
        "30990260": {"pmid": 30990260, "status": "error", "errmsg": "Identifier not found in PMC", "requested-id": "30990260"},
        "2002": {"pmid": 2002, "pmcid": "PMC2002", "doi": "10.1000/ok", "requested-id": "2002"},
    }
    stored_dois = {
        "1001": "10.1000/expected",
        "42566081": "10.1007/s40199-026-00637-7",
        "30990260": "10.1056/NEJMoa1811744",
        "2002": "10.1000/ok",
    }

    reconciled = pmc_client.reconcile_with_idconv(elink_res, idconv_res, stored_dois)
    assert reconciled["1001"]["status"] == "doi_mismatch"
    assert reconciled["1001"]["pmcid"] is None

    assert reconciled["42566081"]["status"] == "embargoed"
    assert reconciled["42566081"]["pmcid"] is None
    assert reconciled["42566081"]["pmcid_live"] is False
    assert reconciled["42566081"]["pmcid_release_date"] == "2027-08-07"
    assert reconciled["42566081"]["pmcid_embargoed_id"] == "PMC13451175"

    assert reconciled["30990260"]["status"] == "not_in_pmc"
    assert reconciled["30990260"]["pmcid"] is None

    assert reconciled["2002"]["status"] == "resolved"
    assert reconciled["2002"]["pmcid"] == "PMC2002"
    assert reconciled["2002"]["pmcid_live"] is True
    assert reconciled["2002"]["pmcid_oa_status"] == "unverified"
    assert reconciled["2002"]["pmcid_doi_verified"] is True


def test_validate_mapping_invariants_blocks_duplicate_pmcid(pmc_client):
    records = [
        {"pmid": "1001", "doi": "10.1000/a"},
        {"pmid": "1002", "doi": "10.1000/b"},
    ]
    bad_mapping = {
        "1001": {"pmcid": "PMC9999", "status": "resolved", "resolver_version": "2.0.0"},
        "1002": {"pmcid": "PMC9999", "status": "resolved", "resolver_version": "2.0.0"},
    }
    report = pmc_client.validate_mapping_invariants(records, bad_mapping)
    assert report["passed"] is False
    assert "PMC9999" in report["duplicate_pmcids"]


def test_cache_invalidation_requeues_v1_and_errors(pmc_client):
    all_pmids = ["1001", "1002", "1003", "1004"]
    mixed_cache = {
        # Unversioned legacy v1 entry -> must be invalidated
        "1001": {"pmcid": "PMC111", "status": "resolved", "resolved_at": "2026-11-20T00:00:00Z"},
        # Versioned v2 resolution_error -> must be retried
        "1002": {"pmcid": None, "status": "resolution_error", "resolver_version": "2.0.0"},
        # Versioned v2 valid resolved -> valid cache hit
        "1003": {"pmcid": "PMC333", "status": "resolved", "resolver_version": "2.0.0"},
        # Versioned v2 valid embargoed -> valid cache hit
        "1004": {"pmcid": None, "status": "embargoed", "resolver_version": "2.0.0"},
    }
    to_resolve = pmc_client.filter_uncached_or_invalid_pmids(all_pmids, mixed_cache)
    assert to_resolve == ["1001", "1002"]


def test_staging_mutates_pmcid_fields_only(pmc_client):
    original_records = [
        {
            "pmid": "1001",
            "title": "Article 1",
            "abstract": "Abstract 1",
            "doi": "10.1000/1",
            "screening_status": "included",
            "_provenance": {"source": "ncbi"},
            "pmcid": "PMC_WRONG",
            "pmcid_status": "resolved",
        },
        {
            "pmid": "1002",
            "title": "Article 2",
            "abstract": "Abstract 2",
            "doi": "10.1000/2",
            "screening_status": "excluded",
            "_provenance": {"source": "ncbi"},
            "pmcid": None,
            "pmcid_status": "not_in_pmc",
        },
    ]
    mapping = {
        "1001": {
            "pmcid": None,
            "status": "not_in_pmc",
            "resolved_at": "2026-12-07T00:00:00Z",
            "resolver_version": "2.0.0",
        },
        "1002": {
            "pmcid": "PMC2002",
            "status": "resolved",
            "resolved_at": "2026-12-07T00:00:00Z",
            "pmcid_live": True,
            "pmcid_oa_status": "unverified",
            "pmcid_doi_verified": True,
            "resolver_version": "2.0.0",
        },
    }
    staged = [dict(r) for r in original_records]
    updated, counts = pmc_client.apply_pmcid_mapping(staged, mapping)
    assert counts["resolved"] == 1
    assert counts["not_in_pmc"] == 1
    assert updated[0]["pmcid"] is None
    assert updated[1]["pmcid"] == "PMC2002"

    iso_ok, violations = pmc_client.verify_field_isolation(original_records, updated)
    assert iso_ok is True
    assert violations == []


def test_fetch_full_text_raises_not_implemented(pmc_client):
    with pytest.raises(NotImplementedError):
        pmc_client.fetch_full_text("PMC1234567")


@patch("daleel.ingestion.pmc_client.time.sleep", return_value=None)
@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_fallback_circuit_breaker_on_consecutive_transport_errors(mock_read, mock_elink, mock_sleep, pmc_client):
    """If merged LinkSet triggers fallback and 3 single-PMID calls error, abort remaining calls."""
    mock_elink.return_value.__enter__.return_value = MagicMock()
    merged_bug_response = [
        {
            "IdList": ["1", "2", "3", "4", "5"],
            "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "99"}]}],
        }
    ]
    mock_read.side_effect = [
        merged_bug_response,
        RuntimeError("fail 1"),
        RuntimeError("fail 2"),
        RuntimeError("fail 3"),
    ]

    results = pmc_client.resolve_pmcid_batch(["1", "2", "3", "4", "5"], max_retries=1)
    # 1 batch call + 3 single calls = 4 (circuit breaker skipped calls 4 and 5)
    assert mock_read.call_count == 4
    for p in ["1", "2", "3", "4", "5"]:
        assert results[p]["status"] == "resolution_error"
        assert results[p]["pmcid"] is None


def test_idconv_transport_failure_marked_resolution_error(pmc_client):
    elink_res = {"1001": {"pmcid": None, "status": "not_in_pmc", "resolved_at": "2026-12-07T00:00:00Z"}}
    idconv_res = {"1001": {"status": "idconv_error", "errmsg": "ReadTimeout"}}
    reconciled = pmc_client.reconcile_with_idconv(elink_res, idconv_res, {"1001": "10.1000/x"})
    assert reconciled["1001"]["status"] == "resolution_error"
    assert reconciled["1001"]["pmcid"] is None


def test_idempotency_reapply_mapping_preserves_output(pmc_client):
    base = [{"pmid": "1001", "title": "T1", "doi": "10.1000/1"}]
    mapping = {
        "1001": {
            "pmcid": "PMC1001",
            "status": "resolved",
            "resolved_at": "2026-12-07T00:00:00Z",
            "pmcid_live": True,
            "pmcid_oa_status": "unverified",
            "pmcid_doi_verified": True,
            "resolver_version": "2.0.0",
        }
    }
    first, c1 = pmc_client.apply_pmcid_mapping([dict(base[0])], mapping)
    second, c2 = pmc_client.apply_pmcid_mapping([dict(first[0])], mapping)
    assert first == second
    assert c1 == c2 == {"resolved": 1}


def test_resolve_pmcids_cli_refuses_in_place_overwrite(monkeypatch, tmp_path):
    from scripts import resolve_pmcids

    inp = tmp_path / "pubmed_records.jsonl"
    inp.write_text('{"pmid":"1001"}\n', encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        ["resolve_pmcids.py", "--input", str(inp), "--staged_output", str(inp), "--dry_run"],
    )
    assert resolve_pmcids.main() == 1


def test_pmc_client_init_does_not_mutate_entrez_max_tries(monkeypatch):
    from Bio import Entrez
    from daleel.ingestion.pubmed_client import PubMedClient

    monkeypatch.setattr(Entrez, "max_tries", 3)
    PMCClient()
    assert Entrez.max_tries == 3

    # Verify PubMedClient retains Entrez retry configuration after PMCClient initialization
    PubMedClient()
    assert Entrez.max_tries == 3


@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_entrez_max_tries_restored_after_success(mock_read, mock_elink, monkeypatch):
    from Bio import Entrez

    monkeypatch.setattr(Entrez, "max_tries", 3)
    observed_during_call = []

    def fake_elink(**kwargs):
        observed_during_call.append(Entrez.max_tries)
        cm = MagicMock()
        cm.__enter__.return_value = MagicMock()
        return cm

    mock_elink.side_effect = fake_elink
    mock_read.return_value = [{"IdList": ["1001"], "LinkSetDb": []}]

    client = PMCClient()
    assert Entrez.max_tries == 3
    res = client.resolve_pmcid_batch(["1001"])
    assert res["1001"]["status"] == "not_in_pmc"
    assert observed_during_call == [1]
    assert Entrez.max_tries == 3


@patch("daleel.ingestion.pmc_client.time.sleep", return_value=None)
@patch("daleel.ingestion.pmc_client.Entrez.elink")
def test_entrez_max_tries_restored_after_exception(mock_elink, mock_sleep, monkeypatch):
    from Bio import Entrez

    monkeypatch.setattr(Entrez, "max_tries", 5)
    observed_during_calls = []

    def failing_elink(**kwargs):
        observed_during_calls.append(Entrez.max_tries)
        raise RuntimeError("Simulated transport failure")

    mock_elink.side_effect = failing_elink

    client = PMCClient()
    res = client.resolve_pmcid_batch(["1001", "1002"], max_retries=3)
    assert observed_during_calls == [1, 1, 1]
    assert Entrez.max_tries == 5
    assert res["1001"]["status"] == "resolution_error"
    assert res["1002"]["status"] == "resolution_error"


@patch("daleel.ingestion.pmc_client.time.sleep", return_value=None)
@patch("daleel.ingestion.pmc_client.Entrez.elink")
@patch("daleel.ingestion.pmc_client.Entrez.read")
def test_entrez_max_tries_restored_after_read_exception_and_fallback(mock_read, mock_elink, mock_sleep, monkeypatch):
    from Bio import Entrez

    monkeypatch.setattr(Entrez, "max_tries", 4)
    mock_elink.return_value.__enter__.return_value = MagicMock()
    # First call raises inside Entrez.read; second call returns merged LinkSet triggering fallback
    mock_read.side_effect = [
        ValueError("Corrupt XML stream"),
        [{"IdList": ["1001", "1002"], "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "10"}]}]}],
        [{"IdList": ["1001"], "LinkSetDb": [{"LinkName": "pubmed_pmc", "Link": [{"Id": "10"}]}]}],
        [{"IdList": ["1002"], "LinkSetDb": []}],
    ]

    client = PMCClient()
    res = client.resolve_pmcid_batch(["1001", "1002"], max_retries=2)
    assert Entrez.max_tries == 4
    assert res["1001"]["pmcid"] == "PMC10"
    assert res["1002"]["status"] == "not_in_pmc"
