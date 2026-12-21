# Architecture: Every Component and How They Connect

Three small systems, each its own program on its own port, talking over real protocols (HTTP, SMTP), like the
separate servers of a real hospital. `python start_integration.py` starts all three.

## 1. The big picture
```mermaid
flowchart LR
    subgraph OUTSIDE["Outside the hospital"]
        DESK["🏢 Insurer Desk · port 8070<br/>demo: plays the 6 insurers"]
    end
    subgraph HOSPITAL["Inside the hospital"]
        MAIL["📧 Nirmaya Mail · port 8025<br/>SMTP server (port 2525) + webmail"]
        subgraph HMS["💻 Nirmaya HMS · port 8061"]
            OLD["Legacy HMS<br/>patients · claims · bills"]
            TAB["NEW · Claim Reconciliation tab<br/>reconcile.py"]
            CT["NEW · ClaimTrail<br/>connectors · ai · rules · pipeline"]
            DB[("hms.db<br/>SQLite")]
        end
    end
    AI["🤖 Gemini<br/>(OpenAI as backup)"]

    OLD -- "claims + itemised bills<br/>(CSV export)" --> DESK
    DESK -- "settlement e-mails<br/>(SMTP)" --> MAIL
    TAB --> CT
    CT -- "read claims (CSV export)" --> OLD
    CT -- "read new e-mails<br/>(mailbox API)" --> MAIL
    CT <-- "read letters, draft appeals" --> AI
    TAB -- "Post: write results" --> DB
    OLD --- DB
```
Everything marked **NEW** is the solution. Everything else is the hospital's existing setup, unchanged.

| System | Port | Folder | What it is |
|---|---|---|---|
| **Nirmaya HMS** | 8061 | `integration/` | The hospital's billing system, plus the new tab and ClaimTrail |
| **Nirmaya Mail** | 8025 (web), 2525 (SMTP) | `mail_portal/` | The hospital's e-mail server and webmail |
| **Insurer Desk** | 8070 | `demo/insurer_desk/` | Demo only: lets you play an insurer and send real settlement e-mails |

## 2. Nirmaya HMS (the legacy billing system)
A Flask web app on a SQLite database. Its code is the same as in the legacy system (the `main` branch).

| File | Job |
|---|---|
| `backend/app.py` | The web server: pages, the JSON API and two CSV exports. **NEW:** 2 lines plug in the tab |
| `backend/db.py` | The database: creates the tables, runs queries, saves a settlement |
| `frontend/patients.html` | Patient register; *Register New Patient* with an itemised bill creates a claim |
| `frontend/claims.html` | The Claims Register: every claim with billed, paid and status |
| `frontend/claim.html` | One claim: patient, itemised bill, and the settlement form a clerk types into. **NEW:** a box with ClaimTrail's result, the letter and the appeal draft |
| `frontend/hms.js`, `style.css` | Shared header and menu (**NEW:** one menu link), the old-style look (**NEW:** result colours) |
| `frontend/index.html`, `login.html` | The hospital's home page and the staff login |

**Its API** (what the pages and other systems call):

| Address | What it does |
|---|---|
| `GET /api/patients` · `POST /api/patients` | list patients · register a patient (an insured one also gets a claim) |
| `GET /api/claims` · `GET /api/claims/<id>` | list claims · one claim with its patient and bill |
| `POST /api/claims/<id>/settlement` | save what the insurer paid (the clerk's form) |
| `GET /export/claims.csv` · `GET /export/bill_items.csv` | read-only exports, like "Export to Excel" |

**The database** (`database/hms.db`):
```mermaid
erDiagram
    patients ||--o{ claims : "has"
    claims ||--|{ bill_items : "itemised in"
    claims ||--o| settlements : "settled by"
    patients {
        text uhid PK "NMH260110"
        text name
        text insurer
    }
    claims {
        text claim_id PK "HSP-1011"
        text uhid FK
        int billed
        text status
    }
    bill_items {
        text claim_id FK
        text head "Room rent, Implants..."
        int amount
    }
    settlements {
        text claim_id PK
        int paid
        int deduction
        text reason
        text result "filled by the new tab"
        text appeal "filled by the new tab"
    }
```

**A claim's status:**
```mermaid
stateDiagram-v2
    state "SUBMITTED" as S
    state "SETTLEMENT ENTERED" as E
    state "AUTO-RECONCILED" as A
    [*] --> S : patient registered with an insurer
    S --> E : a clerk types the settlement (claim page)
    S --> A : staff press Post (Claim Reconciliation tab)
```

## 3. The Claim Reconciliation tab (NEW)
| File | Job |
|---|---|
| `backend/reconcile.py` | The tab's API, added to the HMS server as a Flask blueprint |
| `frontend/reconcile.html` + `reconcile.js` | The page: *Import* button, results table with filters, *Post* button |

| Address | What it does |
|---|---|
| `POST /api/reconcile` | fetch the new e-mails, run ClaimTrail, return the results (nothing is saved in the HMS yet) |
| `POST /api/reconcile/post` | write the results into claims still SUBMITTED; settled claims are never overwritten |
| `GET /letters/<file>` | open the original PDF or e-mail a result was read from |

## 4. ClaimTrail: the AI components (NEW)
Folder `integration/claimtrail/`. Each file has one job:

| File | Job | AI? |
|---|---|---|
| `connectors.py` | **Fetch**: the claims from the HMS export, the new e-mails from the mailbox API, the text inside each PDF (`pypdf`). Read-only | no |
| `llm.py` | **The AI model**: Gemini, then a backup Gemini, then OpenAI (Pydantic AI's `FallbackModel`). Loads the keys from `.env` with `python-dotenv`. Waits and retries when the AI service is busy | sets it up |
| `ai.py` | **Read**: the `Settlement` / `Email` Pydantic models and the reader agent that fills them in from any e-mail. **Appeal**: the writer agent | **yes** |
| `rules.py` | **Match** a settlement to its claim (claim number, or billed amount + a similar name) and **decide** paid in full / fair cut / unfair cut | no |
| `pipeline.py` | **The whole flow**: fetch → read (16 e-mails at a time) → match → decide → appeal drafts → `output/results.csv` | calls `ai.py` |

**What happens when staff click Import, then Post:**
```mermaid
sequenceDiagram
    actor Staff
    participant Tab as Claim Reconciliation tab
    participant Server as HMS server (reconcile.py)
    participant CT as ClaimTrail (pipeline.py)
    participant Mail as Nirmaya Mail
    participant AI as Gemini
    participant DB as hms.db

    Staff->>Tab: Import from billing mailbox
    Tab->>Server: POST /api/reconcile
    Server->>CT: run on the new e-mails
    CT->>Server: GET /export/claims.csv (what was billed)
    CT->>Mail: GET /api/messages, each new e-mail and its PDFs
    CT->>AI: read each e-mail
    AI-->>CT: Settlement rows (one per patient)
    CT->>CT: match to a claim, work out the cut, fair or unfair
    CT->>AI: draft an appeal for each new unfair cut
    CT-->>Server: results (saved in output/results.csv)
    Server-->>Tab: results table
    Staff->>Tab: check the rows, then Post to Claims Register
    Tab->>Server: POST /api/reconcile/post
    Server->>DB: save settlements (claims still SUBMITTED only)
```

**What ClaimTrail remembers** (`integration/claimtrail/output/`, cleared by `demo/seed.py`):

| File | What it holds |
|---|---|
| `processed.json` | the e-mails already handled, so the next import reads only new ones |
| `results.csv` | every claim's result so far; each import adds to it |
| `inbox/` | a copy of each letter (PDF, or the e-mail body as HTML), for the *open letter* links |

## 5. Nirmaya Mail (the hospital's e-mail)
| File | Job |
|---|---|
| `backend/server.py` | An **SMTP server** (port 2525) that accepts mail for `billing@nirmaya-hospital.example`, plus the webmail and the **mailbox API** (port 8025) |
| `backend/store.py` | Stores each e-mail as one file in a **Maildir** folder (`mail_portal/storage/maildir/`) |
| `frontend/mail.html`, `mail.css` | The webmail page staff use to read e-mails and open PDFs |

| Address | What it does |
|---|---|
| `GET /api/messages` | list e-mails: sender, subject, date, attachment names |
| `GET /api/messages/<id>` | one e-mail with its body (`?peek=1` reads it without marking it as read) |
| `GET /api/messages/<id>/attachments/<name>` | download a PDF |

## 6. Demo tools (not part of the solution)
| File | Job |
|---|---|
| `demo/insurer_desk/` | The Insurer Desk: log in as an insurer (password `demo`), review a claim's bill, pick a reason, send the settlement e-mail over real SMTP |
| `demo/insurers/insurers.py` | The 6 insurers: who they are and how each writes its e-mail |
| `demo/insurers/documents.py`, `statements.py` | Build each insurer's PDF letters with `fpdf2` |
| `demo/insurers/policy.py` | Each insurer's policy: room-rent limit, co-pay, what each reason cuts from a bill |
| `demo/seed.py` | Resets the demo: 30 patients with claims, 21 settlement e-mails, ClaimTrail's memory cleared |

## 7. Tech stack
| Layer | Tools |
|---|---|
| Language | Python 3.11+ |
| Web servers | Flask |
| Database | SQLite |
| E-mail | aiosmtpd (SMTP server), smtplib (sending), Maildir |
| Data | pandas |
| PDFs | fpdf2 (create), pypdf (read text) |
| AI | Pydantic AI agents on Gemini (`gemini-3-flash-preview`, then `gemini-3.5-flash-lite`), OpenAI as backup |
| Secrets | `.env` file loaded with python-dotenv |
| Front ends | plain HTML, CSS, JavaScript (no build step) |

## 8. In a real hospital
| In this project | In a real hospital |
|---|---|
| SQLite `hms.db` | the HMS vendor's database (Oracle, SQL Server, MySQL...) |
| `/export/claims.csv` | the HMS's "Export to Excel" report, or a read-only database view |
| our SMTP server and Maildir | the hospital's mail server (Microsoft 365, Google Workspace) |
| the mailbox API | the Gmail API, Microsoft Graph, or IMAP |
| the new tab | a vendor plug-in, or a small intranet app that writes back through the HMS's API |
| Insurer Desk | the insurers' own claim systems |
