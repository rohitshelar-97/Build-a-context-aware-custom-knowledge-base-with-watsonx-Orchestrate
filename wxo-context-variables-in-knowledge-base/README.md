# Context-Aware Custom Knowledge Base — IBM watsonx Orchestrate

> Build a secure Retrieval-Augmented Generation (RAG) system that returns only the documents a specific project and customer are authorised to see.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Business Problem](#2-business-problem)
3. [Project Objectives](#3-project-objectives)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Folder Structure](#6-folder-structure)
7. [Prerequisites](#7-prerequisites)
8. [IBM Account Requirements](#8-ibm-account-requirements)
9. [Windows Setup — Step by Step](#9-windows-setup--step-by-step)
10. [Custom Search Service](#10-custom-search-service)
11. [Knowledge Base Configuration](#11-knowledge-base-configuration)
12. [Knowledge Connection Configuration](#12-knowledge-connection-configuration)
13. [ADK Setup and Authentication](#13-adk-setup-and-authentication)
14. [Import Connection and Set Credentials](#14-import-connection-and-set-credentials)
15. [Import and Verify Knowledge Base](#15-import-and-verify-knowledge-base)
16. [Agent Configuration and Import](#16-agent-configuration-and-import)
17. [Webchat Integration](#17-webchat-integration)
18. [Testing](#18-testing)
19. [Security Considerations](#19-security-considerations)
20. [Troubleshooting](#20-troubleshooting)
21. [Expected Results](#21-expected-results)
22. [References](#22-references)

---

## 1. Project Overview

This project implements a **context-aware custom knowledge base** for IBM watsonx Orchestrate.

It demonstrates how to integrate a custom Python search service with an AI agent so that:

- Every knowledge base query is **automatically scoped** to the caller's `project_id` and `customer_id`.
- Documents from other projects or customers are **never returned** to an unauthorised caller.
- The AI agent generates grounded answers **with citations** based only on authorised documents.

This is based on the official IBM developer tutorial:
[Context-Aware Custom Knowledge Base with watsonx Orchestrate](https://developer.ibm.com/tutorials/context-aware-custom-knowledge-base-watsonx-orchestrate/)

Official GitHub repository: [IBM/oic-i-agentic-ai-tutorials](https://github.com/IBM/oic-i-agentic-ai-tutorials)

---

## 2. Business Problem

Modern enterprises store sensitive information across projects, customers and business units. When AI agents access this information, there is a risk that:

- One customer's AI session retrieves another customer's documents.
- A user with access to one project can query documents from another project.

Standard keyword search and built-in IBM knowledge bases do not natively support per-request RBAC (Role-Based Access Control) filtering. This project solves that problem by passing session context variables directly into the retrieval call.

---

## 3. Project Objectives

1. Build a **custom Python search service** that filters documents by `project_id` and `customer_id`.
2. Configure a **custom knowledge base** in watsonx Orchestrate with dynamic filter expressions.
3. Create an **AI agent** that injects session context into every retrieval call.
4. Integrate a **webchat page** that passes session variables via the `pre:send` event.
5. Prove isolation with **automated tests** covering 12 scenarios.

---

## 4. Technology Stack

| Component | Technology | Version |
|---|---|---|
| AI Agent Platform | IBM watsonx Orchestrate | Cloud (SaaS) |
| ADK CLI | ibm-watsonx-orchestrate | 2.20.0 |
| Search Backend | Python + FastAPI | 3.13 / 0.115+ |
| ASGI Server | Uvicorn | 0.35+ |
| Data Validation | Pydantic | v2 |
| Testing | pytest + FastAPI TestClient | 9+ |
| Configuration | YAML | v1 schema |
| Webchat | HTML + JavaScript | — |
| Tunnel (local dev) | ngrok or localtunnel | — |

---

## 5. System Architecture

```
USER / BROWSER
      │
      │  Sends chat message
      ▼
WEBCHAT (embeded_agent.html)
      │
      │  pre:send event injects:
      │    project_id = "proj-42"
      │    customer_id = "cust-99"
      ▼
IBM WATSONX ORCHESTRATE AGENT
(knowledge_agent.yaml)
      │
      │  context_access_enabled: true
      │  context_variables: [project_id, customer_id]
      ▼
CUSTOM KNOWLEDGE BASE
(custom-kb.yaml)
      │
      │  input_schema: { project_id, customer_id }
      │  filter: "project_id={project_id},customer_id={customer_id}"
      ▼
KNOWLEDGE CONNECTION
(knowledge_connection.yaml)
      │
      │  server_url: https://<your-endpoint>/api/knowledge-base
      │  kind: basic  (HTTP Basic Auth)
      ▼
CUSTOM PYTHON SEARCH SERVICE
(custom-kb-service/main.py)
      │
      │  Parses filter string
      │  Applies RBAC: project_id match + customer_id match
      │  Returns only authorised documents
      ▼
FILTERED SEARCH RESULTS (JSON)
      │
      ▼
RAG RESPONSE WITH CITATIONS
```

### How context variables flow end-to-end

1. **Browser** → the `pre:send` handler adds `project_id` and `customer_id` to `event.message.context`.
2. **watsonx Orchestrate** → the agent has `context_access_enabled: true` and declares both variables in `context_variables`.
3. **Knowledge Base YAML** → `input_schema` declares the same variable names; the `filter` field uses `{project_id}` and `{customer_id}` as substitution placeholders.
4. **Connection** → posts the query and the resolved filter string to your search service.
5. **Search Service** → parses the filter, discards any document whose `project_id` or `customer_id` does not match, and returns the remainder.

---

## 6. Folder Structure

```
wxo-context-variables-in-knowledge-base/
│
├── .venv/                          ← Python virtual environment (not committed)
├── .env.example                    ← Environment variable template
├── gitignore.txt                   ← Rename to .gitignore
├── pytest.ini                      ← pytest configuration
│
├── custom-kb-service/
│   ├── main.py                     ← FastAPI search service (main deliverable)
│   ├── requirements.txt            ← Python dependencies
│   └── embeded_agent.html          ← Webchat integration page
│
├── wxo-artifacts/
│   ├── agent/
│   │   └── knowledge_agent.yaml    ← watsonx Orchestrate agent definition
│   ├── connections/
│   │   └── knowledge_connection.yaml  ← Knowledge connection definition
│   └── knowledge-base/
│       └── custom-kb.yaml          ← Custom knowledge base definition
│
└── tests/
    └── test_search_service.py      ← 12 automated tests
```

---

## 7. Prerequisites

### Software

| Software | Minimum Version | Check command |
|---|---|---|
| Python | 3.10+ | `python --version` |
| pip | 22+ | `pip --version` |
| Git | 2.x | `git --version` |
| IBM watsonx Orchestrate ADK | 2.20.0 | `.venv\Scripts\orchestrate --version` |

### Python packages (installed automatically)

- `fastapi>=0.115.0`
- `uvicorn[standard]>=0.35.0`
- `pydantic>=2.11.0`
- `python-dotenv>=1.0.0`
- `pytest>=9.0.0`
- `httpx>=0.28.0`

---

## 8. IBM Account Requirements

You need an active **IBM watsonx Orchestrate** instance. To get one:

1. Go to [https://www.ibm.com/products/watsonx-orchestrate](https://www.ibm.com/products/watsonx-orchestrate)
2. Sign up for a trial or purchase a subscription.
3. After provisioning, note:
   - **Instance URL** — e.g. `https://us-south.watson-orchestrate.cloud.ibm.com`
   - **CRN** — the Cloud Resource Name for your instance
   - **API key** — create one in IBM Cloud IAM

You will need to enter these when running `orchestrate env add` and `orchestrate login` in your terminal.

---

## 9. Windows Setup — Step by Step

### Step 1 — Open VS Code

Open VS Code in this project folder:

```powershell
code "C:\Users\rohid\OneDrive\Desktop\Watsonx Knowledge Base\wxo-context-variables-in-knowledge-base"
```

Then open the integrated terminal: **Terminal → New Terminal** (or `Ctrl+`\`).

---

### Step 2 — Verify Python

```powershell
python --version
```

Expected output: `Python 3.13.5` (or any 3.10+)

---

### Step 3 — Activate the virtual environment

The `.venv` was already created. Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

Expected output: your prompt now shows `(.venv)`.

> **Troubleshooting**: If you get a script execution policy error, run:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

---

### Step 4 — Install dependencies (already done — verify here)

```powershell
pip list | Select-String "fastapi|uvicorn|pydantic|ibm-watsonx"
```

You should see `fastapi`, `uvicorn`, `pydantic`, and `ibm-watsonx-orchestrate` listed.

---

### Step 5 — Start the custom search service

```powershell
python custom-kb-service\main.py
```

Expected output:

```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

### Step 6 — Test the service locally

Open a **second terminal** (keep the service running in the first).

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/" -Method GET
```

Expected:
```json
{ "status": "ok", "service": "watsonx-orchestrate-custom-kb" }
```

Test a search with filter:

```powershell
$body = '{"query":"deliverables","filter":"project_id=proj-42,customer_id=cust-99"}'
Invoke-RestMethod -Uri "http://localhost:8000/api/knowledge-base" -Method POST -ContentType "application/json" -Body $body
```

Expected: a `search_results` array containing the Acme project document.

---

### Step 7 — Run automated tests

```powershell
.venv\Scripts\pytest.exe tests\ -v
```

Expected: **12 passed**.

---

### Step 8 — Expose the service publicly (required for IBM to reach it)

IBM watsonx Orchestrate runs in the cloud. It **cannot reach `localhost`**. You must expose your service on a public HTTPS URL.

#### Option A — ngrok (recommended for development)

1. Download ngrok from [https://ngrok.com/download](https://ngrok.com/download)
2. Unzip and add to PATH, or run directly.
3. Start a tunnel:

```powershell
ngrok http 8000
```

ngrok shows a URL like `https://abc123.ngrok-free.app`. Note it.

#### Option B — localtunnel

```powershell
npx localtunnel --port 8000
```

Shows a URL like `https://xxxx.loca.lt`.

---

### Step 9 — Update the connection YAML

Edit `wxo-artifacts\connections\knowledge_connection.yaml` and replace `<YOUR_TUNNEL_URL>`:

```yaml
server_url: https://abc123.ngrok-free.app/api/knowledge-base
```

---

### Step 10 — Configure IBM ADK

```powershell
# Add your watsonx Orchestrate environment
orchestrate env add --name dev --url "https://us-south.watson-orchestrate.cloud.ibm.com"

# Activate it
orchestrate env activate dev

# Log in (you will be prompted for your API key)
orchestrate login
```

Verify connection:

```powershell
orchestrate env list
```

---

### Step 11 — Import the knowledge connection

```powershell
orchestrate connections import --file wxo-artifacts\connections\knowledge_connection.yaml
```

Set credentials (HTTP Basic Auth):

```powershell
orchestrate connections set-credentials --app-id custom_kb_connection --environment draft --kind basic --username YOUR_USERNAME --password YOUR_PASSWORD
```

> Replace `YOUR_USERNAME` and `YOUR_PASSWORD` with the credentials your search service expects.
> For the sample service (which currently performs no auth), you can use any placeholder values.

Verify:

```powershell
orchestrate connections list
```

---

### Step 12 — Import the knowledge base

```powershell
orchestrate knowledge-bases import --file wxo-artifacts\knowledge-base\custom-kb.yaml --app-id custom_kb_connection
```

Check status:

```powershell
orchestrate knowledge-bases status --name project_knowledge_base
```

Wait until status shows `ready`.

---

### Step 13 — Import the agent

```powershell
orchestrate agents import --file wxo-artifacts\agent\knowledge_agent.yaml
```

Verify:

```powershell
orchestrate agents list
```

---

### Step 14 — Configure the webchat page

Open `custom-kb-service\embeded_agent.html` and fill in:

```javascript
window.wxOConfiguration = {
    orchestrationID: "<your-orchestration-id>",
    hostURL: "https://us-south.watson-orchestrate.cloud.ibm.com",
    crn: "<your-crn>",
    chatOptions: {
        agentId: "<your-agent-id>",
        onLoad: onChatLoad
    },
    ...
};
```

Then open the file in a browser. It is a static HTML page — just double-click it or run:

```powershell
Start-Process "custom-kb-service\embeded_agent.html"
```

---

## 10. Custom Search Service

### File: `custom-kb-service/main.py`

The service exposes two endpoints:

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Health check |
| POST | `/api/knowledge-base` | Search with RBAC filter |

### Request schema

```json
{
  "query": "What are the project deliverables?",
  "filter": "project_id=proj-42,customer_id=cust-99"
}
```

The `filter` field is a **packed key=value string**. watsonx Orchestrate builds this string by substituting the `{project_id}` and `{customer_id}` placeholders defined in `custom-kb.yaml`.

### Response schema

```json
{
  "search_results": [
    {
      "title": "Acme Project Deliverables",
      "body": "Project deliverables include...",
      "url": "http://localhost:8000/documents/acme",
      "result_metadata": {
        "source": "sample_database",
        "score": 0.95
      }
    }
  ]
}
```

### Filtering logic

1. Parse the filter string into `project_id` and `customer_id`.
2. For each document in the store:
   - If the document has a `project_id` restriction that **does not match** the caller's → skip.
   - If the document has a `customer_id` restriction that **does not match** the caller's → skip.
   - Documents with `project_id = null` and `customer_id = null` are **public** and always returned.
3. Apply keyword matching on `query`.
4. Return matching documents.

---

## 11. Knowledge Base Configuration

### File: `wxo-artifacts/knowledge-base/custom-kb.yaml`

```yaml
conversational_search_tool:
  query_source: Agent          # The agent drives the search
  input_schema:                # These parameters come from agent context variables
    type: object
    properties:
      project_id:
        type: string
        default: ""
      customer_id:
        type: string
        default: ""
  index_config:
    - custom_search:
        filter: 'project_id={project_id},customer_id={customer_id}'
        # {project_id} and {customer_id} are replaced at runtime
        # with the values from the agent's context variables
        metadata:
          top_n: "10"           # Return up to 10 documents
        field_mapping:
          title: title          # Map service response "title" → KB title
          body: body            # Map service response "body"  → KB body
          url: url              # Map service response "url"   → KB url
          custom_fields:
            source: metadata.source
            score:  metadata.score
```

**What each property does:**

| Property | Purpose |
|---|---|
| `prioritize_built_in_index: false` | Use only the custom search, not IBM's built-in index |
| `query_source: Agent` | The agent decides when to call the knowledge base |
| `input_schema` | Declares parameters the agent will pass to the KB at call time |
| `generation.enabled: false` | The agent (not the KB) generates the final answer |
| `query_rewrite.enabled: true` | Rewrites the user query for better retrieval |
| `citations_shown: -1` | Show all citations (unlimited) |
| `filter` | The packed filter string sent to your service |
| `top_n` | Maximum number of results to retrieve |
| `field_mapping` | Maps your service's JSON fields to the KB's expected field names |

---

## 12. Knowledge Connection Configuration

### File: `wxo-artifacts/connections/knowledge_connection.yaml`

```yaml
app_id: custom_kb_connection    # Unique ID used in CLI commands
spec_version: v1
kind: connection
environments:
  draft:
    server_url: https://<YOUR_TUNNEL_URL>/api/knowledge-base
    kind: basic                 # HTTP Basic Authentication
    type: team                  # Shared across the team
    app_config:
      header:
        content-type: application/x-www-form-urlencoded
resource:
  component: knowledge          # This is a knowledge-type connection
  category: custom_service      # Points to a custom (non-IBM) backend
```

### Why IBM cannot reach `localhost`

IBM watsonx Orchestrate is a cloud service. When it calls your search service, it makes an **outbound HTTP request from IBM's servers**, not from your laptop. `localhost:8000` is only reachable from your machine, so IBM will get a "connection refused" error.

**Solution**: use ngrok or localtunnel (see Step 8 above) to create a public HTTPS URL that tunnels to your local service. For production, deploy your service to a cloud host (IBM Cloud Code Engine, AWS, Azure, etc.) and use its HTTPS URL.

---

## 13. ADK Setup and Authentication

The IBM watsonx Orchestrate ADK (`ibm-watsonx-orchestrate`) is the command-line tool used to import agents, knowledge bases, and connections into your watsonx Orchestrate instance.

### Add an environment

```powershell
orchestrate env add --name dev --url "https://us-south.watson-orchestrate.cloud.ibm.com"
```

> `--url` is your instance URL. Find it in the IBM Cloud dashboard.

### Activate the environment

```powershell
orchestrate env activate dev
```

### Log in

```powershell
orchestrate login
```

You will be prompted for your **API key**. This is obtained from IBM Cloud IAM:  
IBM Cloud → Manage → Access (IAM) → API keys → Create an IBM Cloud API key.

### Verify

```powershell
orchestrate env list
```

The active environment is shown with a `*`.

---

## 14. Import Connection and Set Credentials

### Import

```powershell
orchestrate connections import --file wxo-artifacts\connections\knowledge_connection.yaml
```

### Set credentials (HTTP Basic Auth)

```powershell
orchestrate connections set-credentials `
  --app-id custom_kb_connection `
  --environment draft `
  --kind basic `
  --username YOUR_USERNAME `
  --password YOUR_PASSWORD
```

> The sample service does not currently enforce credentials. For production, add authentication middleware (e.g. HTTP Basic, API key header, or OAuth2) to `main.py` and set matching credentials here.

### Verify

```powershell
orchestrate connections list
```

---

## 15. Import and Verify Knowledge Base

### Import

```powershell
orchestrate knowledge-bases import `
  --file wxo-artifacts\knowledge-base\custom-kb.yaml `
  --app-id custom_kb_connection
```

### Check status

```powershell
orchestrate knowledge-bases status --name project_knowledge_base
```

**Expected status**: `ready`

If the status is `failed`, check:
- Is the search service running?
- Is the tunnel URL correct in the connection YAML?
- Was the connection imported and credentials set correctly?
- Is the YAML syntax valid?

---

## 16. Agent Configuration and Import

### Import

```powershell
orchestrate agents import --file wxo-artifacts\agent\knowledge_agent.yaml
```

### Verify

```powershell
orchestrate agents list
```

The agent `knowledge_agent` should appear.

### Key agent properties explained

| Property | Value | Purpose |
|---|---|---|
| `context_access_enabled` | `true` | Allows the agent to read session context variables |
| `context_variables` | `[project_id, customer_id]` | Declares which context variables the agent uses |
| `knowledge_bases` | `[project_knowledge_base]` | The agent uses this KB for retrieval |
| `instructions` | `{project_id}`, `{customer_id}` | These placeholders are substituted at runtime |

The variable names in `context_variables` **must exactly match** the property names in the knowledge base `input_schema`. If they differ, the filter values will be empty and no filtering will occur.

---

## 17. Webchat Integration

### File: `custom-kb-service/embeded_agent.html`

#### How the `pre:send` event works

```javascript
function preSendHandler(event, instance) {
    event.message.context = {
        ...event.message.context,
        project_id: "proj-42",   // ← inject from your server session in production
        customer_id: "cust-99"
    };
}

function onChatLoad(instance) {
    instance.on('pre:send', preSendHandler);  // ← register the handler
}
```

**Step by step:**

1. The user types a message.
2. Before the message is sent to the agent, the `pre:send` event fires.
3. `preSendHandler` adds `project_id` and `customer_id` to `event.message.context`.
4. The agent receives these in its session context.
5. The agent declares them in `context_variables`, so watsonx Orchestrate makes them available.
6. The knowledge base `input_schema` picks them up as parameter values.
7. The `filter` expression substitutes them: `project_id=proj-42,customer_id=cust-99`.
8. This filter string is sent to your search service in the `KBRequest.filter` field.

#### Values you must replace before testing

| Placeholder | Where to find it |
|---|---|
| `<ORCHESTRATION_ID>` | watsonx Orchestrate → Settings → Channels → Web channel |
| `<CRN>` | IBM Cloud → Resource list → your watsonx Orchestrate service |
| `<AGENT_ID>` | watsonx Orchestrate → Agents → knowledge_agent → Agent ID |

#### Production note on security

In production, **never hardcode `project_id` and `customer_id` in browser JavaScript**. These values can be changed by any user using browser developer tools. Instead:

1. Authenticate the user on your server (using OIDC/OAuth2 or IAM).
2. Look up the user's authorised `project_id` and `customer_id` server-side.
3. Embed these values in the HTML page at render time (server-side templating), or return them in a JWT that the browser can decode but not forge.
4. The search service must still independently validate the values — it cannot trust the client.

---

## 18. Testing

### Run all automated tests

```powershell
.venv\Scripts\pytest.exe tests\ -v
```

### Test coverage (12 tests)

| Test | Scenario | Expected |
|---|---|---|
| 01 | Authorised access (proj-42/cust-99) | Acme documents returned |
| 02 | Cross-project attempt (proj-43 caller asking for proj-42 content) | Blocked |
| 03 | Invalid customer ID | No unauthorised docs returned |
| 04 | Missing project_id | Only public docs returned |
| 05 | Missing customer_id | Request processed, no cross-customer leak |
| 06 | Query with no matching text | Empty result list |
| 07 | Cross-customer attempt (cust-100 asking for cust-99 content) | Blocked |
| 08 | Cross-project isolation (proj-101/cust-200 caller) | Only their own docs |
| 09 | Empty query string | 422 Unprocessable Entity |
| 10 | Health check | 200 OK |
| 11 | Response structure | IBM contract fields present |
| 12 | Public document visibility | General policy doc always returned |

---

## 19. Security Considerations

### What this implementation provides

- Server-side RBAC filtering by `project_id` and `customer_id`.
- Complete isolation of project and customer document sets.
- No sensitive credentials in JavaScript or YAML.
- Logging that records filter presence without logging filter values.

### What you must add before production

| Gap | Recommendation |
|---|---|
| Search service has no authentication | Add HTTP Basic Auth or API key middleware to `main.py` |
| `project_id`/`customer_id` come from the browser | Derive from server-side authenticated session; validate on the backend |
| Sample data is in-memory | Replace with a real database; apply database-level row security |
| No HTTPS on the service itself | Deploy behind a reverse proxy with TLS (nginx, Caddy, etc.) |
| No rate limiting | Add rate limiting to prevent brute-force enumeration |
| Tunnel URL is public | Switch to a private cloud deployment for production |
| Credentials in `set-credentials` | Rotate regularly; use a secrets manager (IBM Secrets Manager, HashiCorp Vault) |

### Why server-side enforcement matters

The `project_id` and `customer_id` values reach the search service via the `filter` field in the HTTP request body. In theory, an attacker who could intercept or replay requests could modify these values. The search service **must** enforce access control independently — it cannot trust that only watsonx Orchestrate will call it. In production, every request to the search service should include a verifiable credential (signed token or mTLS certificate) that proves the caller's identity, and the service must validate it before applying filters.

---

## 20. Troubleshooting

### Python not found

```
'python' is not recognized
```

Install Python from [https://www.python.org/downloads/](https://www.python.org/downloads/). Check **Add Python to PATH** during installation.

---

### ADK not found after install

```
orchestrate : The term 'orchestrate' is not recognized
```

The ADK is installed in the virtual environment. Make sure you have activated it:

```powershell
.venv\Scripts\Activate.ps1
```

---

### IBM authentication failure

```
Error: Invalid API key
```

1. Check the API key was not accidentally truncated (copy it again from IBM Cloud IAM).
2. Ensure your watsonx Orchestrate instance is active (not expired trial).
3. Try logging out and back in: `orchestrate logout` then `orchestrate login`.

---

### Connection import fails — YAML syntax error

Run:

```powershell
python -c "import yaml; yaml.safe_load(open('wxo-artifacts/connections/knowledge_connection.yaml'))"
```

If it throws, the indentation or syntax is wrong. Use spaces, not tabs.

---

### Knowledge base status stays at `pending`

Causes:
1. The search service is not running → start `python custom-kb-service\main.py`.
2. The tunnel has expired → restart ngrok and update `server_url` in the connection YAML, then re-import the connection.
3. The credentials are wrong → re-run `orchestrate connections set-credentials`.

---

### Search returns no results when it should

1. Check that the filter string is being sent correctly: add `print(request.filter)` temporarily to `main.py`.
2. Verify the `project_id` and `customer_id` in the webchat match a document in `SAMPLE_DOCUMENTS`.
3. Confirm the agent's `context_variables` list spells the names identically to the KB `input_schema` properties.

---

### Webchat does not show the agent

Fill in `<ORCHESTRATION_ID>`, `<CRN>`, and `<AGENT_ID>` in `embeded_agent.html`. Open the browser developer console (F12) to see any JavaScript errors.

---

### Empty query rejected with 422

The service requires a non-empty `query`. This is intentional. Ensure the agent always sends a non-blank question.

---

## 21. Expected Results

After completing all stages you will have:

- A running FastAPI service at `http://localhost:8000` (and a public URL via ngrok).
- A custom knowledge base imported into watsonx Orchestrate with RBAC filtering.
- An AI agent that answers questions scoped to `project_id` and `customer_id`.
- A webchat page that injects session context into every message.
- 12 automated tests that all pass, proving access control works.

**Example interaction**:

> User: "What are the deliverables for this project?"
> (session context: project_id=proj-42, customer_id=cust-99)
>
> Agent: "According to the knowledge base, the project deliverables include requirement analysis, development, testing, and deployment. Milestone 1 is due at the end of Q1.
> Source: Acme Project Deliverables — http://localhost:8000/documents/acme"

---

## 22. References

- [Official IBM Tutorial](https://developer.ibm.com/tutorials/context-aware-custom-knowledge-base-watsonx-orchestrate/)
- [IBM/oic-i-agentic-ai-tutorials (GitHub)](https://github.com/IBM/oic-i-agentic-ai-tutorials)
- [watsonx Orchestrate ADK Documentation](https://developer.watson-orchestrate.ibm.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [IBM Cloud IAM API Keys](https://cloud.ibm.com/docs/account?topic=account-userapikey)
- [ngrok](https://ngrok.com/)
