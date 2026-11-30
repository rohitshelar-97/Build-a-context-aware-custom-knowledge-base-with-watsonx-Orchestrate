"""
Custom Knowledge Base Search Service
Compatible with IBM watsonx Orchestrate custom knowledge base integration.

This service:
- Accepts POST /api/knowledge-base from watsonx Orchestrate
- Parses a packed filter string: "project_id=...,customer_id=..."
- Filters the in-memory document store to only authorised records
- Returns results in the KBResponse schema (search_results list)
- Accepts POST /api/documents/upload  to add new documents at runtime
- Accepts GET  /api/documents         to list all documents
- Accepts DELETE /api/documents/{title} to remove a document

Replace SAMPLE_DOCUMENTS with your real data source (see comments below).
"""

import logging
import os
import uvicorn

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path

# ---------------------------------------------------------------------------
# Logging – never log credentials or sensitive field values
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger("custom-kb-service")

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Custom Knowledge Base Service for watsonx Orchestrate",
    description=(
        "Custom search backend that conforms to the watsonx Orchestrate "
        "knowledge base integration specification. Applies per-request "
        "RBAC filtering using project_id and customer_id context variables."
    ),
    version="1.0.0",
)

# Allow the upload page (served from the same origin) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response Schemas
# These match the wire format expected by watsonx Orchestrate.
# ---------------------------------------------------------------------------

class KBRequest(BaseModel):
    """Payload sent by watsonx Orchestrate to the custom search service."""

    query: str = Field(..., description="The user's natural-language question.")
    filter: str | None = Field(
        None,
        description=(
            'Packed identity string set by the KB YAML filter field via '
            'context variable substitution. '
            'Example: "project_id=proj-42,customer_id=cust-99"'
        ),
    )


class KBResultMetadata(BaseModel):
    source: str | None = None
    score: float | None = None


class KBResult(BaseModel):
    result_metadata: KBResultMetadata | None = None
    title: str
    body: str
    url: str = ""


class KBResponse(BaseModel):
    search_results: list[KBResult]


# ---------------------------------------------------------------------------
# In-memory sample data store
# Replace this list with queries against your real data source.
# ---------------------------------------------------------------------------
SAMPLE_DOCUMENTS: list[dict] = [
    # --- proj-42 / cust-99 (Acme Corp) ---
    {
        "project_id": "proj-42",
        "customer_id": "cust-99",
        "title": "Acme Project Deliverables",
        "body": (
            "Project deliverables include requirement analysis, development, "
            "testing and deployment. Milestone 1 is due at the end of Q1."
        ),
        "url": "http://localhost:8000/documents/acme",
        "source": "sample_database",
        "score": 0.95,
    },
    {
        "project_id": "proj-42",
        "customer_id": "cust-99",
        "title": "Onboarding Guide – Project Phoenix",
        "body": (
            "Welcome to Project Phoenix. Set up your development environment "
            "using Python 3.11 and Docker. Access the repository at "
            "git.internal/phoenix."
        ),
        "url": "https://wiki.internal.example.com/phoenix/onboarding",
        "source": "sharepoint",
        "score": 0.92,
    },
    {
        "project_id": "proj-42",
        "customer_id": "cust-99",
        "title": "Customer Support Escalation Policy – Acme Corp",
        "body": (
            "For customer cust-99 (Acme Corp), Tier 3 escalations should be "
            "routed directly to the dedicated technical account manager."
        ),
        "url": "https://wiki.internal.example.com/customers/cust-99/escalation",
        "source": "servicenow",
        "score": 0.91,
    },
    # --- proj-43 / cust-100 (Beta Corp) ---
    {
        "project_id": "proj-43",
        "customer_id": "cust-100",
        "title": "Beta Project Deliverables",
        "body": (
            "Project deliverables include planning, development and quality "
            "assurance. Beta Corp requires weekly status reports."
        ),
        "url": "http://localhost:8000/documents/beta",
        "source": "sample_database",
        "score": 0.90,
    },
    {
        "project_id": "proj-101",
        "customer_id": "cust-200",
        "title": "Project Alpha Architecture & Guidelines",
        "body": (
            "Project Alpha utilises microservices deployed on Kubernetes "
            "with PostgreSQL database clusters."
        ),
        "url": "https://wiki.internal.example.com/alpha/guidelines",
        "source": "sharepoint",
        "score": 0.88,
    },
    # --- proj-1 / cust-1 (Edunet Foundation) ---
    {
        "project_id": "proj-1",
        "customer_id": "cust-1",
        "title": "Edunet Foundation",
        "body": (
            "In a world of growing complexity, our future rests on a foundation of adaptable knowledge. "
            "However, defining who needs how much of this knowledge and which specific aspect is challenging. "
            "Edunet Foundation has taken up this challenge and brought these areas to everyone; from high school "
            "to graduate students, to students in arts, commerce, and engineering and management empowering "
            "India's youth with market-ready, technology-driven skills to thrive in their careers."
        ),
        "url": "https://edunetfoundation.org/",
        "source": "manual_upload",
        "score": 0.90,
    },
    # --- Public (no project / customer restriction) ---
    {
        "project_id": None,
        "customer_id": None,
        "title": "General Company IT Security Policy",
        "body": (
            "All employees must use multi-factor authentication (MFA) and "
            "rotate access credentials every 90 days."
        ),
        "url": "https://wiki.internal.example.com/policies/security",
        "source": "sharepoint",
        "score": 0.75,
    },
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_filter_string(filter_str: str | None) -> dict[str, str]:
    """
    Parse a comma-separated key=value filter string.

    Example input : "project_id=proj-42,customer_id=cust-99"
    Example output: {"project_id": "proj-42", "customer_id": "cust-99"}
    """
    parsed: dict[str, str] = {}
    if not filter_str:
        return parsed
    for part in filter_str.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            parsed[k.strip()] = v.strip()
    return parsed


def _doc_matches_context(doc: dict, project_id: str | None, customer_id: str | None) -> bool:
    """
    Return True when doc is visible to the caller's context.

    Rules
    -----
    * If the doc has no project_id restriction (None) it is public → visible.
    * If the caller supplies a project_id it must match the doc's project_id.
    * Same logic applies to customer_id independently.
    * A doc whose project_id is set but customer_id is None is visible to any
      customer that has access to that project.
    """
    # Public documents (no restrictions) are always visible
    if doc["project_id"] is None and doc["customer_id"] is None:
        return True

    # If a project filter was requested, enforce it
    if project_id:
        if doc["project_id"] is not None and doc["project_id"] != project_id:
            return False

    # If a customer filter was requested, enforce it
    if customer_id:
        if doc["customer_id"] is not None and doc["customer_id"] != customer_id:
            return False

    return True


def _doc_matches_query(doc: dict, query_lower: str) -> bool:
    """Simple keyword matching – replace with real vector/FTS search in production."""
    if not query_lower:
        return True
    return (
        query_lower in doc["title"].lower()
        or query_lower in doc["body"].lower()
        or any(word in doc["body"].lower() for word in query_lower.split() if len(word) > 2)
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/", summary="Health check")
def health_check():
    """Returns 200 OK when the service is running."""
    return {"status": "ok", "service": "watsonx-orchestrate-custom-kb"}


@app.post(
    "/api/knowledge-base",
    response_model=KBResponse,
    summary="Search the knowledge base",
    description=(
        "Main search endpoint. watsonx Orchestrate posts a query and an optional "
        "filter string. This service applies RBAC filtering and returns only "
        "authorised documents."
    ),
)
def search_knowledge_base(request: KBRequest) -> KBResponse:
    """
    Search endpoint compatible with watsonx Orchestrate custom knowledge base.

    The 'filter' field contains a packed string like
        project_id=proj-42,customer_id=cust-99
    which is built by the KB YAML using context variable substitution:
        filter: 'project_id={project_id},customer_id={customer_id}'
    """
    # -- Parse the filter string ------------------------------------------------
    filter_params = parse_filter_string(request.filter)
    project_id: str | None = filter_params.get("project_id") or None
    customer_id: str | None = filter_params.get("customer_id") or None

    # Log at INFO level – do NOT log the actual ID values in production
    logger.info(
        "Search request received | has_project_filter=%s | has_customer_filter=%s | "
        "query_len=%d",
        project_id is not None,
        customer_id is not None,
        len(request.query),
    )

    # -- Security guard: reject completely blank queries -----------------------
    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Query must not be empty.",
        )

    query_lower = request.query.strip().lower()
    results: list[KBResult] = []

    # -- Filter documents -------------------------------------------------------
    # PRODUCTION NOTE: Replace the loop below with a real data source call.
    # Examples (shown in comments in the official IBM tutorial main.py):
    #   - Elasticsearch / OpenSearch
    #   - Relational DB via SQLAlchemy
    #   - Vector store (pgvector, Pinecone, Milvus, Weaviate …)
    for doc in SAMPLE_DOCUMENTS:
        if not _doc_matches_context(doc, project_id, customer_id):
            continue
        if not _doc_matches_query(doc, query_lower):
            continue

        results.append(
            KBResult(
                title=doc["title"],
                body=doc["body"],
                url=doc["url"],
                result_metadata=KBResultMetadata(
                    source=doc.get("source"),
                    score=doc.get("score"),
                ),
            )
        )

    logger.info("Returning %d result(s) for query.", len(results))
    return KBResponse(search_results=results)


# ---------------------------------------------------------------------------
# Document Management Endpoints
# ---------------------------------------------------------------------------

class UploadRequest(BaseModel):
    project_id:  str | None = Field(None,  description="Project ID. Leave blank for public documents.")
    customer_id: str | None = Field(None,  description="Customer ID. Leave blank for public documents.")
    title:       str        = Field(...,   description="Document title shown in AI citations.")
    body:        str        = Field(...,   description="Full text content the AI will read.")
    url:         str        = Field("",   description="Link to the original document (shown in citations).")
    source:      str        = Field("manual_upload", description="Where the document came from.")
    score:       float      = Field(0.90, description="Relevance score 0.0–1.0. Higher = shown first.")


@app.post("/api/documents/upload", summary="Upload a new document")
def upload_document(doc: UploadRequest):
    """Add a new document to the knowledge base at runtime."""
    # Prevent exact duplicate titles
    existing = [d for d in SAMPLE_DOCUMENTS if d["title"] == doc.title]
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"A document with the title '{doc.title}' already exists."
        )
    new_doc = {
        "project_id":  doc.project_id  or None,
        "customer_id": doc.customer_id or None,
        "title":       doc.title,
        "body":        doc.body,
        "url":         doc.url,
        "source":      doc.source,
        "score":       doc.score,
    }
    SAMPLE_DOCUMENTS.append(new_doc)
    logger.info("Document uploaded: title='%s' project=%s customer=%s",
                doc.title, doc.project_id, doc.customer_id)
    return {
        "message": "Document uploaded successfully.",
        "title":   doc.title,
        "total_documents": len(SAMPLE_DOCUMENTS),
    }


@app.get("/api/documents", summary="List all documents")
def list_documents():
    """Return all documents currently in the knowledge base."""
    return {
        "total": len(SAMPLE_DOCUMENTS),
        "documents": [
            {
                "title":       d["title"],
                "project_id":  d["project_id"],
                "customer_id": d["customer_id"],
                "source":      d.get("source"),
                "score":       d.get("score"),
                "url":         d.get("url", ""),
            }
            for d in SAMPLE_DOCUMENTS
        ]
    }


@app.delete("/api/documents/{title}", summary="Delete a document by title")
def delete_document(title: str):
    """Remove a document from the knowledge base by its exact title."""
    before = len(SAMPLE_DOCUMENTS)
    SAMPLE_DOCUMENTS[:] = [d for d in SAMPLE_DOCUMENTS if d["title"] != title]
    removed = before - len(SAMPLE_DOCUMENTS)
    if removed == 0:
        raise HTTPException(status_code=404, detail=f"No document found with title: {title}")
    logger.info("Document deleted: title='%s'", title)
    return {"message": f"Deleted '{title}'.", "total_documents": len(SAMPLE_DOCUMENTS)}


# Serve the upload page at /upload
@app.get("/upload", include_in_schema=False)
def serve_upload_page():
    page = Path(__file__).parent / "upload.html"
    return FileResponse(str(page))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.getenv("KB_SERVICE_PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
