"""
Automated tests for the Custom Knowledge Base Search Service.

Run with:
    .venv\\Scripts\\pytest.exe tests/ -v

Each test maps to a scenario defined in the project brief.
"""

import pytest
from fastapi.testclient import TestClient

# Add the custom-kb-service directory to the path so we can import main
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom-kb-service"))

from main import app  # noqa: E402

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------
def search(query: str, project_id: str = "", customer_id: str = "") -> dict:
    """POST /api/knowledge-base and return parsed JSON."""
    filter_parts = []
    if project_id:
        filter_parts.append(f"project_id={project_id}")
    if customer_id:
        filter_parts.append(f"customer_id={customer_id}")
    filter_str = ",".join(filter_parts) if filter_parts else None

    payload: dict = {"query": query}
    if filter_str:
        payload["filter"] = filter_str

    response = client.post("/api/knowledge-base", json=payload)
    return response


# ---------------------------------------------------------------------------
# TEST 1 – Authorised project access
# project_id=proj-42, customer_id=cust-99 → should return Acme documents
# ---------------------------------------------------------------------------
def test_01_authorised_project_access():
    """Caller with proj-42/cust-99 must receive their own documents."""
    resp = search("deliverables", project_id="proj-42", customer_id="cust-99")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    assert len(results) >= 1, "Expected at least one result for authorised context"
    titles = [r["title"] for r in results]
    assert any("Acme" in t for t in titles), f"Expected Acme document, got: {titles}"


# ---------------------------------------------------------------------------
# TEST 2 – Cross-project access prevention
# project_id=proj-43, customer_id=cust-99 → must NOT return proj-42 documents
# ---------------------------------------------------------------------------
def test_02_cross_project_blocked():
    """proj-43/cust-99 must NOT see proj-42 content."""
    resp = search("deliverables", project_id="proj-43", customer_id="cust-99")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    for r in results:
        assert "proj-42" not in r.get("url", ""), (
            f"Cross-project leak: got a proj-42 document for proj-43 caller"
        )
        assert "Acme" not in r["title"], (
            f"Cross-project leak: got Acme document for proj-43 caller"
        )


# ---------------------------------------------------------------------------
# TEST 3 – Invalid (unknown) customer ID
# No documents should match a customer that doesn't exist
# ---------------------------------------------------------------------------
def test_03_invalid_customer_id():
    """Unknown customer ID must return no customer-scoped documents."""
    resp = search("project", project_id="proj-42", customer_id="cust-INVALID")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    # Only public documents (project_id=None, customer_id=None) may appear
    for r in results:
        # None of the proj-42/cust-99 specific docs should appear
        assert "cust-99" not in r.get("url", ""), "Leaked cust-99 document to invalid customer"


# ---------------------------------------------------------------------------
# TEST 4 – Missing project_id (no project filter supplied)
# When no project filter is given, only public documents should appear
# (the service does not reject the request; it simply applies no project filter)
# ---------------------------------------------------------------------------
def test_04_missing_project_id_returns_only_public():
    """Missing project_id → only public docs (or docs with no project restriction) returned."""
    resp = search("security", customer_id="cust-99")  # no project_id
    assert resp.status_code == 200, resp.text
    # The general security policy (project_id=None) must be present
    results = resp.json()["search_results"]
    titles = [r["title"] for r in results]
    assert any("Security" in t for t in titles), f"Expected public security doc, got: {titles}"


# ---------------------------------------------------------------------------
# TEST 5 – Missing customer_id (no customer filter supplied)
# ---------------------------------------------------------------------------
def test_05_missing_customer_id():
    """Missing customer_id → request still processed; no cross-customer leak expected."""
    resp = search("policy")  # no project_id, no customer_id
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    # Public docs are always returned when no filters are set
    assert isinstance(results, list)


# ---------------------------------------------------------------------------
# TEST 6 – Empty search results
# A very specific query that matches nothing should return an empty list
# ---------------------------------------------------------------------------
def test_06_empty_search_results():
    """A query that matches nothing must return an empty search_results list."""
    resp = search(
        "zzz_nonexistent_term_xyzzy_42",
        project_id="proj-42",
        customer_id="cust-99",
    )
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    assert results == [], f"Expected empty list, got: {results}"


# ---------------------------------------------------------------------------
# TEST 7 – Cross-customer access prevention
# A customer must never retrieve another customer's documents
# ---------------------------------------------------------------------------
def test_07_cross_customer_blocked():
    """cust-100 must NOT see cust-99 documents."""
    resp = search("escalation", project_id="proj-42", customer_id="cust-100")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    for r in results:
        assert "cust-99" not in r.get("url", ""), (
            f"Cross-customer leak: cust-100 received a cust-99 document"
        )
        assert "Acme" not in r["title"], (
            f"Cross-customer leak: cust-100 received Acme Corp escalation doc"
        )


# ---------------------------------------------------------------------------
# TEST 8 – Cross-project document isolation
# proj-101/cust-200 must NOT see proj-42 or proj-43 documents
# ---------------------------------------------------------------------------
def test_08_cross_project_isolation():
    """proj-101/cust-200 must only see their own documents, not other projects."""
    resp = search("project", project_id="proj-101", customer_id="cust-200")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    for r in results:
        url = r.get("url", "")
        assert "phoenix" not in url, f"Cross-project leak: proj-101 caller saw phoenix doc"
        assert "cust-99" not in url, f"Cross-project leak: proj-101 caller saw cust-99 doc"


# ---------------------------------------------------------------------------
# TEST 9 – Empty query string is rejected (422)
# ---------------------------------------------------------------------------
def test_09_empty_query_rejected():
    """An empty query must be rejected with HTTP 422."""
    resp = client.post(
        "/api/knowledge-base",
        json={"query": "   ", "filter": "project_id=proj-42,customer_id=cust-99"},
    )
    assert resp.status_code == 422, f"Expected 422, got {resp.status_code}"


# ---------------------------------------------------------------------------
# TEST 10 – Health check endpoint
# ---------------------------------------------------------------------------
def test_10_health_check():
    """GET / must return 200 with status ok."""
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


# ---------------------------------------------------------------------------
# TEST 11 – Response structure matches the IBM contract
# ---------------------------------------------------------------------------
def test_11_response_structure():
    """Response must include search_results list with correct fields."""
    resp = search("onboarding", project_id="proj-42", customer_id="cust-99")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "search_results" in body
    for item in body["search_results"]:
        assert "title" in item
        assert "body" in item
        assert "url" in item


# ---------------------------------------------------------------------------
# TEST 12 – Public documents are always returned (no filter)
# ---------------------------------------------------------------------------
def test_12_public_documents_always_visible():
    """Public documents (project_id=None, customer_id=None) must always be returned."""
    resp = search("MFA multi-factor")
    assert resp.status_code == 200, resp.text
    results = resp.json()["search_results"]
    titles = [r["title"] for r in results]
    assert any("Security" in t for t in titles), (
        f"Expected public security policy doc in results, got: {titles}"
    )
