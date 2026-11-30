# Step-by-Step Guide
# Context-Aware Custom Knowledge Base — IBM watsonx Orchestrate

> A complete beginner-friendly walkthrough to build, run, and test a secure
> RAG system where the AI agent only sees documents you are authorised to access.

---

## What You Will Build

```
Your Browser (Webchat)
       |
       |  Sends: project_id=proj-42, customer_id=cust-99
       v
IBM watsonx Orchestrate Agent  (knowledge_agent)
       |
       |  Passes context variables to knowledge base
       v
Custom Knowledge Base  (project_knowledge_base)
       |
       |  Builds filter: "project_id=proj-42,customer_id=cust-99"
       v
Knowledge Connection  (custom_kb_connection)
       |
       |  HTTPS POST to your search service
       v
Python Search Service  (FastAPI on port 8000)
       |
       |  Checks: does this document belong to proj-42 AND cust-99?
       v
Filtered Results  → Agent generates answer with citations
```

---

## Prerequisites Checklist

Before starting, confirm you have:

- [ ] Windows 10 or 11
- [ ] Python 3.10 or higher — check: `python --version`
- [ ] Git installed — check: `git --version`
- [ ] ngrok installed — check: `ngrok version`
- [ ] IBM watsonx Orchestrate account (au-syd region or your region)
- [ ] IBM Cloud API key
- [ ] ngrok account + auth token

---

## PART 1 — First-Time Setup
### (Do this only once on a new machine)

---

### Step 1 — Open VS Code in the project folder

Open VS Code. Use **File → Open Folder** and select:

```
C:\Users\rohid\OneDrive\Desktop\Watsonx Knowledge Base\wxo-context-variables-in-knowledge-base
```

Then open the integrated terminal: **Terminal → New Terminal** (`Ctrl+`` `)

---

### Step 2 — Activate the Python virtual environment

Every terminal session must start with this command:

```powershell
.venv\Scripts\Activate.ps1
```

**Expected output:** your prompt changes to show `(.venv)` at the start.

**If you see an execution policy error**, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Then try again.

---

### Step 3 — Verify all packages are installed

```powershell
pip list | Select-String "fastapi|uvicorn|pydantic|ibm-watsonx"
```

**Expected output:** all four packages listed with version numbers.

If any are missing:

```powershell
pip install -r requirements.txt
```

---

### Step 4 — Configure the IBM ADK environment (first time only)

```powershell
orchestrate env add --name wxo-kb --url "https://api.au-syd.watson-orchestrate.cloud.ibm.com/instances/4c19c3dc-f6a3-4a76-81e6-ef6b046fb28d" --activate
```

> **Note:** Replace the URL with your own instance URL if different.
> Find it in: IBM Cloud → Resource list → watsonx Orchestrate → Credentials.

---

### Step 5 — Authenticate with IBM (run every session)

```powershell
orchestrate env activate wxo-kb --api-key YOUR_API_KEY_HERE
```

Replace `YOUR_API_KEY_HERE` with your actual IBM Cloud API key.

**Expected output:**
```
[INFO] - Environment 'wxo-kb' is now active
[INFO] - Active workspace: Global workspace
```

> **Security rule:** Never paste your API key into code files or commit it to Git.
> Only use it in terminal commands.

---

## PART 2 — Every Time You Run the Project
### (Run these steps each time you open a new terminal session)

---

### Step 6 — Start the Python search service

Open **Terminal 1** in VS Code. Run:

```powershell
.venv\Scripts\Activate.ps1
python custom-kb-service\main.py
```

**Expected output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

**Keep this terminal running.** Do not close it.

---

### Step 7 — Verify the service is working

Open **Terminal 2** in VS Code (`Ctrl+Shift+5` to split, or **Terminal → New Terminal**).

```powershell
$wc = [System.Net.WebClient]::new()
$wc.DownloadString("http://localhost:8000/")
```

**Expected output:**
```json
{"status":"ok","service":"watsonx-orchestrate-custom-kb"}
```

---

### Step 8 — Start the ngrok tunnel

In **Terminal 2**, run:

```powershell
ngrok http 8000
```

**Expected output:**
```
Forwarding   https://abc123.ngrok-free.app -> http://localhost:8000
```

> The `https://abc123.ngrok-free.app` URL is your **public tunnel URL**.
> Copy it — you will need it in Step 9.
>
> **Keep this terminal running.** Do not close it.

---

### Step 9 — Update the knowledge connection with the tunnel URL

> **Important:** ngrok gives a new URL each time you restart it.
> You must update the connection YAML and re-import whenever the URL changes.

Open `wxo-artifacts\connections\knowledge_connection.yaml` and change the `server_url` line:

```yaml
server_url: https://YOUR-NGROK-URL.ngrok-free.app/api/knowledge-base
```

Then in **Terminal 3** (new terminal, with `.venv` activated):

```powershell
.venv\Scripts\Activate.ps1
orchestrate env activate wxo-kb --api-key YOUR_API_KEY_HERE

orchestrate connections import --file wxo-artifacts\connections\knowledge_connection.yaml

orchestrate connections set-credentials `
  --app-id custom_kb_connection `
  --environment draft `
  --username kbuser `
  --password kbpass
```

**Expected output for import:**
```
[INFO] - Successfully created connection 'custom_kb_connection'
```

**Expected output for credentials:**
```
[INFO] - Credentials successfully set for 'draft' environment
```

> If the connection already exists from a previous session, delete it first:
> ```powershell
> orchestrate connections delete --app-id custom_kb_connection
> ```
> Then run the import again.

---

### Step 10 — Import the knowledge base

```powershell
orchestrate knowledge-bases import `
  --file wxo-artifacts\knowledge-base\custom-kb.yaml `
  --app-id custom_kb_connection
```

**Expected output:**
```
[INFO] - Successfully imported knowledge base 'project_knowledge_base'
```

---

### Step 11 — Verify the knowledge base is ready

```powershell
orchestrate knowledge-bases status --name project_knowledge_base
```

Look for the `Ready` column:

```
| Ready |
|-------|
| True  |
```

> If `Ready` shows `False`, wait 10 seconds and run the command again.
> If it stays `False`, see the **Troubleshooting** section at the end of this guide.

---

### Step 12 — Import the AI agent

```powershell
orchestrate agents import --file wxo-artifacts\agent\knowledge_agent.yaml
```

**Expected output:**
```
[INFO] - Agent 'knowledge_agent' imported successfully
[INFO] - Agent ID: 37bdbccc-8908-4e2c-9699-76dec45e8790
```

Verify it appears in the list:

```powershell
orchestrate agents list
```

Look for `knowledge_agent` in the Name column.

---

## PART 3 — Test the System

---

### Step 13 — Run the automated unit tests

```powershell
.venv\Scripts\pytest.exe tests\ -v
```

**Expected output:**
```
tests/test_search_service.py::test_01_authorised_project_access PASSED
tests/test_search_service.py::test_02_cross_project_blocked PASSED
tests/test_search_service.py::test_03_invalid_customer_id PASSED
tests/test_search_service.py::test_04_missing_project_id_returns_only_public PASSED
tests/test_search_service.py::test_05_missing_customer_id PASSED
tests/test_search_service.py::test_06_empty_search_results PASSED
tests/test_search_service.py::test_07_cross_customer_blocked PASSED
tests/test_search_service.py::test_08_cross_project_isolation PASSED
tests/test_search_service.py::test_09_empty_query_rejected PASSED
tests/test_search_service.py::test_10_health_check PASSED
tests/test_search_service.py::test_11_response_structure PASSED
tests/test_search_service.py::test_12_public_documents_always_visible PASSED

12 passed
```

All 12 must pass. If any fail, see the Troubleshooting section.

---

### Step 14 — Manual search test (PowerShell)

Test an authorised search directly:

```powershell
$wc = [System.Net.WebClient]::new()
$wc.Headers.Add("Content-Type", "application/json")
$wc.UploadString(
    "http://localhost:8000/api/knowledge-base",
    "POST",
    '{"query":"What are the project deliverables?","filter":"project_id=proj-42,customer_id=cust-99"}'
) | ConvertFrom-Json | ConvertTo-Json -Depth 5
```

**Expected output:** JSON with `search_results` array containing Acme Corp documents.

Test that cross-project access is blocked:

```powershell
$wc = [System.Net.WebClient]::new()
$wc.Headers.Add("Content-Type", "application/json")
$wc.UploadString(
    "http://localhost:8000/api/knowledge-base",
    "POST",
    '{"query":"Acme deliverables","filter":"project_id=proj-43,customer_id=cust-100"}'
) | ConvertFrom-Json | ConvertTo-Json -Depth 5
```

**Expected output:** `"search_results": []` — empty list, no leaked documents.

---

## PART 4 — Use the Webchat

---

### Step 15 — Get the values needed for the webchat page

You need two values from the IBM Cloud UI:

**Value 1 — Orchestration ID**
1. Go to [https://au-syd.watson-orchestrate.cloud.ibm.com](https://au-syd.watson-orchestrate.cloud.ibm.com)
2. Click **Settings** (gear icon, bottom-left)
3. Click **Channels**
4. Click **Web channel**
5. Copy the **Orchestration ID**

**Value 2 — CRN**
1. Go to [https://cloud.ibm.com](https://cloud.ibm.com)
2. Click **Resource list** (top-left hamburger menu)
3. Find your watsonx Orchestrate instance
4. Click on it
5. Copy the **CRN** field (it starts with `crn:v1:bluemix:...`)

---

### Step 16 — Fill in the webchat page

Open `custom-kb-service\embeded_agent.html` in VS Code.

Find this section and replace the two placeholder values:

```javascript
window.wxOConfiguration = {
    orchestrationID: "PASTE_YOUR_ORCHESTRATION_ID_HERE",
    hostURL: "https://au-syd.watson-orchestrate.cloud.ibm.com",
    crn: "PASTE_YOUR_CRN_HERE",
    chatOptions: {
        agentId: "37bdbccc-8908-4e2c-9699-76dec45e8790",  // already filled in
        onLoad: onChatLoad
    },
    ...
};
```

Save the file.

---

### Step 17 — Open the webchat in your browser

Double-click `custom-kb-service\embeded_agent.html` to open it in your browser,
or run:

```powershell
Start-Process "custom-kb-service\embeded_agent.html"
```

The IBM watsonx Orchestrate chat widget will appear.

**Try these questions:**

> "What are the deliverables for this project?"

The agent should reply with information from the Acme Corp documents only
(because the page sends `project_id=proj-42, customer_id=cust-99`).

> "Tell me about the onboarding process"

The agent should reply with information from the Project Phoenix onboarding guide.

---

### Step 18 — Understand what happens under the hood

When you type a message:

1. **Browser** runs `preSendHandler` → adds `project_id: "proj-42"` and `customer_id: "cust-99"` to the message context.
2. **watsonx Orchestrate** receives the message with the context variables.
3. **Agent** (`knowledge_agent`) reads the context — it has `context_access_enabled: true`.
4. **Knowledge base** (`project_knowledge_base`) substitutes the values into the filter: `project_id=proj-42,customer_id=cust-99`.
5. **Connection** (`custom_kb_connection`) sends an HTTP POST to your ngrok tunnel URL.
6. **Search service** (`main.py`) receives the request, parses the filter, and returns only matching documents.
7. **Agent** generates an answer based on the returned documents, with citations.

---

## PART 5 — Understand the Project Files

---

### File map

```
wxo-context-variables-in-knowledge-base/
│
├── custom-kb-service/
│   ├── main.py                  ← The FastAPI search service (the heart of the system)
│   ├── requirements.txt         ← Python packages needed to run the service
│   └── embeded_agent.html       ← The webchat page you open in your browser
│
├── wxo-artifacts/
│   ├── agent/
│   │   └── knowledge_agent.yaml ← Tells IBM what the agent does and which KB to use
│   ├── connections/
│   │   └── knowledge_connection.yaml  ← Tells IBM where your search service is
│   └── knowledge-base/
│       └── custom-kb.yaml       ← Tells IBM how to call your search service
│
├── tests/
│   └── test_search_service.py   ← 12 automated tests
│
├── requirements.txt             ← All Python packages (service + ADK + tests)
├── README.md                    ← Full technical reference
└── STEP_BY_STEP_GUIDE.md        ← This file
```

---

### What each YAML file does

**`knowledge_agent.yaml`** — the AI agent

```yaml
context_access_enabled: true      # Agent can read session context variables
context_variables:
  - project_id                    # Names must match exactly what the browser sends
  - customer_id
knowledge_bases:
  - project_knowledge_base        # Agent uses this KB when answering questions
```

**`custom-kb.yaml`** — the knowledge base

```yaml
input_schema:
  properties:
    project_id:                   # Receives the value from the agent context
      type: string
    customer_id:                  # Receives the value from the agent context
      type: string
index_config:
  - custom_search:
      filter: 'project_id={project_id},customer_id={customer_id}'
      # {project_id} and {customer_id} are replaced at runtime
      # This filter string is sent to your Python service
```

**`knowledge_connection.yaml`** — the connection

```yaml
server_url: https://YOUR-NGROK-URL/api/knowledge-base
# This is the URL IBM's servers call when searching
kind: basic   # HTTP Basic Authentication
```

---

### What `main.py` does (simplified)

```python
# 1. Receive the request from IBM
POST /api/knowledge-base
{
  "query": "What are the deliverables?",
  "filter": "project_id=proj-42,customer_id=cust-99"
}

# 2. Parse the filter
project_id = "proj-42"
customer_id = "cust-99"

# 3. For each document, check:
#    - Does doc.project_id == "proj-42"?  → YES → keep
#    - Does doc.customer_id == "cust-99"? → YES → keep
#    - If NO to either → discard (access denied)

# 4. Return only matching documents
{
  "search_results": [
    { "title": "Acme Project Deliverables", "body": "...", "url": "..." }
  ]
}
```

---

## PART 6 — Troubleshooting

---

### Problem: `.venv\Scripts\Activate.ps1` gives a security error

**Cause:** PowerShell execution policy blocks scripts.

**Fix:**
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```
Run once, then try activating again.

---

### Problem: `orchestrate` command not found

**Cause:** Virtual environment is not activated, or ADK is not installed.

**Fix:**
```powershell
.venv\Scripts\Activate.ps1
orchestrate --version
```
If still not found:
```powershell
pip install ibm-watsonx-orchestrate==2.20.0
```

---

### Problem: `The token found for environment 'wxo-kb' is missing or expired`

**Cause:** IBM authentication tokens expire after a few hours.

**Fix:** Re-authenticate:
```powershell
orchestrate env activate wxo-kb --api-key YOUR_API_KEY_HERE
```

---

### Problem: Knowledge base status shows `Ready: False`

**Cause:** One of these:
1. The search service is not running (check Terminal 1)
2. The ngrok tunnel has expired (run `ngrok http 8000` again)
3. The `server_url` in `knowledge_connection.yaml` has the old ngrok URL

**Fix:**
1. Restart the service: `python custom-kb-service\main.py`
2. Restart ngrok: `ngrok http 8000` (copy the new URL)
3. Update `server_url` in `knowledge_connection.yaml`
4. Delete and re-import the connection:
   ```powershell
   orchestrate connections delete --app-id custom_kb_connection
   orchestrate connections import --file wxo-artifacts\connections\knowledge_connection.yaml
   orchestrate connections set-credentials --app-id custom_kb_connection --environment draft --username kbuser --password kbpass
   orchestrate knowledge-bases import --file wxo-artifacts\knowledge-base\custom-kb.yaml --app-id custom_kb_connection
   ```

---

### Problem: Search returns 0 results when it should return documents

**Cause:** The `project_id` or `customer_id` in the filter does not match any document.

**Check:** The sample documents use these exact values:
- `project_id=proj-42`, `customer_id=cust-99` → Acme Corp documents
- `project_id=proj-43`, `customer_id=cust-100` → Beta Corp documents
- `project_id=proj-101`, `customer_id=cust-200` → Alpha project documents
- No filter → public documents only

**Fix:** Use exactly `proj-42` and `cust-99` for testing.

---

### Problem: `Connection refused` when calling `localhost:8000`

**Cause:** The search service is not running.

**Fix:** Open a terminal and run:
```powershell
.venv\Scripts\Activate.ps1
python custom-kb-service\main.py
```

---

### Problem: Webchat page shows blank or loads forever

**Cause:** The `orchestrationID` or `crn` placeholder values have not been filled in.

**Fix:** Follow Step 15 and Step 16 to get and fill in the real values.

---

### Problem: Two Python processes fighting over port 8000

**Cause:** A previous session left a stale process running.

**Fix:**
```powershell
# Kill all Python processes using port 8000
$pids = (netstat -ano | Select-String ":8000 ").ToString().Trim().Split()[-1] | Sort-Object -Unique
foreach ($p in $pids) { taskkill /T /F /PID $p 2>$null }
# Then restart the service
python custom-kb-service\main.py
```

---

## PART 7 — Quick Reference Card

---

### Every-session startup checklist

```powershell
# Terminal 1 — search service
.venv\Scripts\Activate.ps1
python custom-kb-service\main.py

# Terminal 2 — ngrok tunnel
ngrok http 8000
# → copy the https://xxxx.ngrok-free.app URL

# Terminal 3 — IBM ADK (if starting fresh or token expired)
.venv\Scripts\Activate.ps1
orchestrate env activate wxo-kb --api-key YOUR_API_KEY
# → if ngrok URL changed, update connection_yaml and re-import
```

---

### Key ADK commands

| Task | Command |
|------|---------|
| Check auth status | `orchestrate env list` |
| Re-authenticate | `orchestrate env activate wxo-kb --api-key KEY` |
| List connections | `orchestrate connections list` |
| List knowledge bases | `orchestrate knowledge-bases list` |
| Check KB status | `orchestrate knowledge-bases status --name project_knowledge_base` |
| List agents | `orchestrate agents list` |
| Delete connection | `orchestrate connections delete --app-id custom_kb_connection` |
| Run tests | `.venv\Scripts\pytest.exe tests\ -v` |

---

### Sample documents (for testing)

| project_id | customer_id | Documents available |
|------------|-------------|---------------------|
| proj-42 | cust-99 | Acme Project Deliverables, Project Phoenix Onboarding, Acme Escalation Policy |
| proj-43 | cust-100 | Beta Project Deliverables |
| proj-101 | cust-200 | Project Alpha Architecture |
| (none) | (none) | General IT Security Policy (public) |

---

### Confirmed live values (this installation)

| Item | Value |
|------|-------|
| IBM instance region | au-syd (Sydney) |
| ADK version | 2.20.0 |
| Agent name | knowledge_agent |
| Agent ID | 37bdbccc-8908-4e2c-9699-76dec45e8790 |
| Knowledge base | project_knowledge_base |
| Connection app-id | custom_kb_connection |
| Search service port | 8000 |
| ngrok tunnel (current session) | https://motivator-waggle-clubhouse.ngrok-free.dev |

> The ngrok tunnel URL changes every time ngrok restarts.
> All other values are permanent.

---

*Guide version: 1.0 — Built with IBM watsonx Orchestrate ADK 2.20.0*
