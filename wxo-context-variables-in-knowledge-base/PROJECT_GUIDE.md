# Context-Aware Custom Knowledge Base
## IBM watsonx Orchestrate — Complete Project Guide

> **A secure AI knowledge base that only shows users the documents they are authorised to see.**
> Built with Python, FastAPI, IBM watsonx Orchestrate ADK, and ngrok.

---

## Table of Contents

1. [What This Project Does](#1-what-this-project-does)
2. [Prerequisites](#2-prerequisites)
3. [Project Folder Structure](#3-project-folder-structure)
4. [First-Time Setup](#4-first-time-setup)
5. [How to Run the Project](#5-how-to-run-the-project)
6. [How to Upload Documents](#6-how-to-upload-documents)
7. [How to Test the System](#7-how-to-test-the-system)
8. [How to Use the IBM Agent](#8-how-to-use-the-ibm-agent)
9. [How to Redeploy to IBM](#9-how-to-redeploy-to-ibm)
10. [Troubleshooting](#10-troubleshooting)
11. [Quick Reference Card](#11-quick-reference-card)

---

## 1. What This Project Does

This project builds a **Context-Aware Custom Knowledge Base** on IBM watsonx Orchestrate.

When a user asks the AI agent a question, the system:

1. Reads the user's **Project ID** and **Customer ID** from the session
2. Sends those IDs as a **filter** to a Python search service
3. The search service returns **only the documents that belong to that project and customer**
4. The AI agent reads those documents and generates a **grounded answer with citations**

**Example:**
- User with `project_id=proj-1` and `customer_id=cust-1` asks: *"Tell me about Edunet Foundation"*
- Agent retrieves only Edunet Foundation documents
- User with a different project ID gets zero results — they cannot see each other's documents

**This prevents data leakage between projects and customers.**

---

## 2. Prerequisites

### 2.1 Software Requirements

Install all of the following before starting:

| Software | Required Version | Download Link | Check Command |
|----------|-----------------|---------------|---------------|
| Python | 3.10 or higher | https://www.python.org/downloads/ | `python --version` |
| Git | Any recent version | https://git-scm.com/downloads | `git --version` |
| ngrok | v3 or higher | https://ngrok.com/download | `ngrok version` |
| VS Code | Any version | https://code.visualstudio.com/ | — |

> **Windows Note:** When installing Python, check the box **"Add Python to PATH"** during installation.

### 2.2 IBM Account Requirements

You need an active **IBM watsonx Orchestrate** account.

| What You Need | Where to Get It |
|---------------|-----------------|
| IBM Cloud API Key | https://cloud.ibm.com → Manage → IAM → API Keys → Create |
| watsonx Orchestrate Instance URL | IBM Cloud → Resource List → watsonx Orchestrate → Credentials |
| ngrok Auth Token | https://dashboard.ngrok.com → Your Authtoken |

> **Trial account:** Go to https://www.ibm.com/products/watsonx-orchestrate and sign up for a free trial.

### 2.3 Verified Working Versions (this installation)

| Component | Version |
|-----------|---------|
| Python | 3.13.5 |
| IBM watsonx Orchestrate ADK | 2.20.0 |
| FastAPI | 0.115.14 |
| Uvicorn | 0.35.0 |
| ngrok | 3.39.9 |

---

## 3. Project Folder Structure

```
wxo-context-variables-in-knowledge-base/
│
├── custom-kb-service/
│   ├── main.py                  ← Python search service (FastAPI)
│   ├── upload.html              ← Document upload web page
│   ├── embeded_agent.html       ← IBM webchat page
│   └── requirements.txt         ← Python packages for the service
│
├── wxo-artifacts/
│   ├── agent/
│   │   └── knowledge_agent.yaml     ← IBM agent definition
│   ├── connections/
│   │   └── knowledge_connection.yaml ← IBM connection (points to ngrok URL)
│   └── knowledge-base/
│       └── custom-kb.yaml           ← IBM knowledge base definition
│
├── tests/
│   └── test_search_service.py   ← 12 automated tests
│
├── .venv/                       ← Python virtual environment
├── requirements.txt             ← All Python dependencies
├── pytest.ini                   ← Test configuration
├── .env.example                 ← Credentials template
├── README.md                    ← Technical reference
├── STEP_BY_STEP_GUIDE.md        ← Beginner walkthrough
└── PROJECT_GUIDE.md             ← This file
```

---

## 4. First-Time Setup

> **Do these steps only once on a new machine.**

### Step 1 — Open VS Code

Open VS Code. Use **File → Open Folder** and open:
```
C:\Users\rohid\OneDrive\Desktop\Watsonx Knowledge Base\wxo-context-variables-in-knowledge-base
```

Open the integrated terminal: **Terminal → New Terminal** (`Ctrl+` ` `)

### Step 2 — Activate the Python virtual environment

```powershell
.venv\Scripts\Activate.ps1
```

You should see `(.venv)` appear at the start of your terminal prompt.

**If you get an error about execution policy, run this once:**
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
Then run `.venv\Scripts\Activate.ps1` again.

### Step 3 — Verify packages are installed

```powershell
pip list | Select-String "fastapi|uvicorn|pydantic|ibm-watsonx"
```

You should see four packages listed. If any are missing:
```powershell
pip install -r requirements.txt
```

### Step 4 — Configure ngrok (one time only)

```powershell
ngrok config add-authtoken YOUR_NGROK_AUTH_TOKEN
```

Replace `YOUR_NGROK_AUTH_TOKEN` with the token from https://dashboard.ngrok.com

### Step 5 — Add your IBM environment (one time only)

```powershell
orchestrate env add --name wxo-kb --url "https://api.au-syd.watson-orchestrate.cloud.ibm.com/instances/4c19c3dc-f6a3-4a76-81e6-ef6b046fb28d"
```

> **Note:** The URL above is specific to this installation. If you are setting up on a different account, replace the URL with your own instance URL from IBM Cloud.

---

## 5. How to Run the Project

> **Run these steps every time you start a new session.**
> You need three terminal windows open at the same time.

---

### TERMINAL 1 — Start the Python search service

```powershell
cd "C:\Users\rohid\OneDrive\Desktop\Watsonx Knowledge Base\wxo-context-variables-in-knowledge-base"
.venv\Scripts\Activate.ps1
python custom-kb-service\main.py
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

**Keep this terminal open and running.** Do not close it.

---

### TERMINAL 2 — Start the ngrok tunnel

Open a **new terminal** (do not close Terminal 1). Run:

```powershell
ngrok http 8000
```

**Expected output:**
```
Forwarding   https://motivator-waggle-clubhouse.ngrok-free.dev -> http://localhost:8000
```

**Keep this terminal open.** Do not close it.

> **Important:** If ngrok gives you a NEW URL (different from before), you must update the connection — see Section 9.

---

### TERMINAL 3 — Authenticate IBM ADK

Open a **third terminal**. Run:

```powershell
cd "C:\Users\rohid\OneDrive\Desktop\Watsonx Knowledge Base\wxo-context-variables-in-knowledge-base"
.venv\Scripts\Activate.ps1
orchestrate env activate wxo-kb --api-key YOUR_IBM_API_KEY
```

Replace `YOUR_IBM_API_KEY` with your IBM Cloud API key.

**Expected output:**
```
[INFO] - Environment 'wxo-kb' is now active
[INFO] - Active workspace: Global workspace
```

---

### Verify Everything is Working

In Terminal 3, run:

```powershell
# Check search service health
$wc = [System.Net.WebClient]::new()
$wc.DownloadString("http://localhost:8000/")
```

Expected: `{"status":"ok","service":"watsonx-orchestrate-custom-kb"}`

```powershell
# Check IBM knowledge base status
orchestrate knowledge-bases status --name project_knowledge_base
```

Expected: `Ready = True`

---

### Open the Web Pages

The project provides two web pages. Open them in your browser:

| Page | URL | Purpose |
|------|-----|---------|
| **Upload Page** | http://localhost:8000/upload | Upload, view and delete documents |
| **API Docs** | http://localhost:8000/docs | Interactive API testing (Swagger) |
| **ngrok Dashboard** | http://localhost:4040 | Monitor IBM's requests to your service |

---

## 6. How to Upload Documents

There are three ways to add documents to the knowledge base.

---

### Method A — Upload Web Page (Easiest)

1. Open `http://localhost:8000/upload` in your browser
2. Click the **Upload Document** tab
3. Fill in the form:

| Field | What to enter | Example |
|-------|--------------|---------|
| **Project ID** | Your project identifier | `proj-1` |
| **Customer ID** | Your customer identifier | `cust-1` |
| **Document Title** | Name of the document | `Edunet Foundation` |
| **Document Content** | Full text the AI will read | Paste your document text here |
| **Document URL** | Link to the original | `https://edunetfoundation.org/` |
| **Source** | Where it came from | SharePoint, Confluence, etc. |
| **Score** | Relevance (0.0 to 1.0) | `0.90` |

4. Click **Upload Document**
5. You will see a green success message

> **Important:** Documents uploaded this way are stored in memory. They disappear when the service restarts.
> To save permanently, follow Method B.

---

### Method B — Edit `main.py` (Permanent)

Open `custom-kb-service\main.py` and find the `SAMPLE_DOCUMENTS` list (around line 83).

Add your document as a new block:

```python
{
    "project_id":  "proj-1",
    "customer_id": "cust-1",
    "title":       "Your Document Title",
    "body":        "Full text content of your document. The AI reads this "
                   "and uses it to answer questions.",
    "url":         "https://link-to-your-document.com",
    "source":      "sharepoint",
    "score":       0.90,
},
```

**For public documents** (visible to everyone), use `None`:
```python
{
    "project_id":  None,
    "customer_id": None,
    "title":       "Company Holiday Policy",
    "body":        "All employees are entitled to 20 days annual leave...",
    "url":         "https://hr.yourcompany.com/holidays",
    "source":      "hr_portal",
    "score":       0.80,
},
```

Save the file. The service reloads automatically — no restart needed.

---

### Method C — JSON File Upload (For Many Documents)

Create a file called `my_documents.json`:

```json
[
    {
        "project_id":  "proj-1",
        "customer_id": "cust-1",
        "title":       "Document 1",
        "body":        "Content of document 1...",
        "url":         "https://yourcompany.com/doc1",
        "source":      "sharepoint",
        "score":       0.95
    },
    {
        "project_id":  "proj-1",
        "customer_id": "cust-1",
        "title":       "Document 2",
        "body":        "Content of document 2...",
        "url":         "https://yourcompany.com/doc2",
        "source":      "confluence",
        "score":       0.90
    }
]
```

Then add these lines to `main.py` just after the `SAMPLE_DOCUMENTS` list:

```python
import json, pathlib
_extra = pathlib.Path("my_documents.json")
if _extra.exists():
    SAMPLE_DOCUMENTS.extend(json.loads(_extra.read_text(encoding="utf-8")))
```

---

## 7. How to Test the System

### Run Automated Tests (12 unit tests)

```powershell
.venv\Scripts\pytest.exe tests\ -v
```

**Expected output:**
```
test_01_authorised_project_access        PASSED
test_02_cross_project_blocked            PASSED
test_03_invalid_customer_id              PASSED
test_04_missing_project_id               PASSED
test_05_missing_customer_id              PASSED
test_06_empty_search_results             PASSED
test_07_cross_customer_blocked           PASSED
test_08_cross_project_isolation          PASSED
test_09_empty_query_rejected             PASSED
test_10_health_check                     PASSED
test_11_response_structure               PASSED
test_12_public_documents_always_visible  PASSED
12 passed
```

### Test a Search Manually (PowerShell)

```powershell
$wc = [System.Net.WebClient]::new()
$wc.Headers.Add("Content-Type", "application/json")
$wc.UploadString(
    "http://localhost:8000/api/knowledge-base",
    "POST",
    '{"query":"Edunet Foundation","filter":"project_id=proj-1,customer_id=cust-1"}'
)
```

### Test via Upload Page

1. Open `http://localhost:8000/upload`
2. Click **Test Search** tab
3. Enter your Project ID, Customer ID, and a query
4. Click **Search**
5. See which documents are returned

### Test via Swagger UI

1. Open `http://localhost:8000/docs`
2. Click `POST /api/knowledge-base`
3. Click **Try it out**
4. Enter:
```json
{
  "query": "What is Edunet Foundation?",
  "filter": "project_id=proj-1,customer_id=cust-1"
}
```
5. Click **Execute**

---

## 8. How to Use the IBM Agent

### Method 1 — IBM UI Draft Preview (Quick Test)

1. Open https://au-syd.watson-orchestrate.cloud.ibm.com
2. Click **Agents** in the left menu
3. Click **knowledge_agent**
4. The **Draft Preview** panel is on the right side
5. Type your message including your project and customer IDs:

```
My project_id is proj-1 and customer_id is cust-1.
What do you know about Edunet Foundation?
```

The agent will search the knowledge base and return an answer with citations.

### Method 2 — Webchat Page (Full Integration)

1. Open `custom-kb-service\embeded_agent.html`
2. Fill in the two placeholder values:
   - `<ORCHESTRATION_ID>` → IBM UI → Settings → Channels → Web channel
   - `<CRN>` → IBM Cloud → Resource list → your watsonx Orchestrate instance → CRN field
3. Change the context variables at the top of the script:
```javascript
var CURRENT_PROJECT  = "proj-1";   // your project ID
var CURRENT_CUSTOMER = "cust-1";   // your customer ID
```
4. Save and open the file in your browser
5. The IBM chat widget will appear
6. Ask questions — context is injected automatically

---

## 9. How to Redeploy to IBM

> **Run this whenever:**
> - ngrok gives you a new URL
> - You restart ngrok
> - You add new documents you want IBM to pick up
> - Authentication has expired

```powershell
# Step 1 — Authenticate
orchestrate env activate wxo-kb --api-key YOUR_IBM_API_KEY

# Step 2 — Re-import the connection (with current ngrok URL)
orchestrate connections import --file wxo-artifacts\connections\knowledge_connection.yaml

# Step 3 — Set credentials
orchestrate connections set-credentials --app-id custom_kb_connection --environment draft --username kbuser --password kbpass

# Step 4 — Re-import knowledge base
orchestrate knowledge-bases import --file wxo-artifacts\knowledge-base\custom-kb.yaml --app-id custom_kb_connection

# Step 5 — Verify
orchestrate knowledge-bases status --name project_knowledge_base
```

**Expected final output:**
```
| Ready |
|-------|
| True  |
```

---

## 10. Troubleshooting

---

### Problem: `.venv\Scripts\Activate.ps1` gives a security error

**Error message:** `cannot be loaded because running scripts is disabled`

**Fix:**
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
Run this once, then try activating again.

---

### Problem: `orchestrate` command not found

**Fix:** Make sure the virtual environment is activated:
```powershell
.venv\Scripts\Activate.ps1
orchestrate --version
```

---

### Problem: IBM authentication expired

**Error:** `token is missing or expired`

**Fix:**
```powershell
orchestrate env activate wxo-kb --api-key YOUR_IBM_API_KEY
```

---

### Problem: Agent says "No authorised information found"

**Causes and fixes:**

| Cause | Fix |
|-------|-----|
| Wrong project_id or customer_id in your message | Include the correct IDs: *"My project_id is proj-1 and customer_id is cust-1..."* |
| No document exists for those IDs | Upload a document first using the upload page |
| ngrok is down | Restart ngrok and redeploy the connection (Section 9) |
| Document was uploaded to memory but service restarted | Add document permanently to `main.py` (Method B in Section 6) |

---

### Problem: Knowledge base status shows `Ready: False`

**Causes and fixes:**

1. Search service is not running → Start it: `python custom-kb-service\main.py`
2. ngrok tunnel expired → Restart: `ngrok http 8000`
3. Connection pointing to old ngrok URL → Redeploy (Section 9)

---

### Problem: Two Python processes fighting over port 8000

**Fix:**
```powershell
# Find and kill all processes using port 8000
$pids = (netstat -ano | Select-String ":8000 " | ForEach-Object { $_.ToString().Trim().Split()[-1] }) | Sort-Object -Unique
foreach ($p in $pids) { taskkill /T /F /PID $p 2>$null }

# Then restart the service
python custom-kb-service\main.py
```

---

### Problem: ngrok browser warning blocks POST requests

**Fix:** This only affects manual browser tests. The IBM service sends proper headers and is not affected. For manual PowerShell tests, use `System.Net.WebClient` instead of `Invoke-RestMethod`.

---

### Problem: Document uploaded via web page disappears after restart

**This is expected.** The upload page stores documents in memory only.

**Fix:** Copy the document details into `main.py` using Method B in Section 6.

---

## 11. Quick Reference Card

### Every Session Startup

```powershell
# Terminal 1 — search service
.venv\Scripts\Activate.ps1
python custom-kb-service\main.py

# Terminal 2 — ngrok tunnel
ngrok http 8000

# Terminal 3 — IBM authentication
.venv\Scripts\Activate.ps1
orchestrate env activate wxo-kb --api-key YOUR_API_KEY
```

### Key URLs

| URL | Purpose |
|-----|---------|
| http://localhost:8000/ | Service health check |
| http://localhost:8000/upload | Document upload and management page |
| http://localhost:8000/docs | Swagger interactive API docs |
| http://localhost:4040 | ngrok live request dashboard |
| https://au-syd.watson-orchestrate.cloud.ibm.com | IBM watsonx Orchestrate UI |

### Key ADK Commands

| Task | Command |
|------|---------|
| Check auth status | `orchestrate env list` |
| Authenticate | `orchestrate env activate wxo-kb --api-key KEY` |
| List knowledge bases | `orchestrate knowledge-bases list` |
| Check KB ready status | `orchestrate knowledge-bases status --name project_knowledge_base` |
| List agents | `orchestrate agents list` |
| Run tests | `.venv\Scripts\pytest.exe tests\ -v` |

### Sample Documents (Built-in Test Data)

| project_id | customer_id | Documents |
|------------|-------------|-----------|
| `proj-42` | `cust-99` | Acme Project Deliverables, Phoenix Onboarding, Acme Escalation Policy |
| `proj-43` | `cust-100` | Beta Project Deliverables |
| `proj-101` | `cust-200` | Project Alpha Architecture |
| `proj-1` | `cust-1` | Edunet Foundation |
| *(none)* | *(none)* | General IT Security Policy *(public)* |

### IBM Deployment Details

| Item | Value |
|------|-------|
| Environment name | wxo-kb |
| Region | au-syd (Sydney) |
| Agent name | knowledge_agent |
| Agent ID | 37bdbccc-8908-4e2c-9699-76dec45e8790 |
| Knowledge base | project_knowledge_base |
| Connection app-id | custom_kb_connection |
| ADK version | 2.20.0 |
| ngrok tunnel (current) | https://motivator-waggle-clubhouse.ngrok-free.dev |

---

*Document version: 1.0 — IBM watsonx Orchestrate ADK 2.20.0 — Python 3.13.5 — 30 November 2026*
