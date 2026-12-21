# Architecture: Every Component and How They Connect

Three small systems, each its own program on its own port, talking over real protocols (HTTP, SMTP), like the
separate servers of a real hospital. `python start_legacy.py` starts all three.

## 1. The big picture
```mermaid
flowchart LR
    subgraph OUTSIDE["Outside the hospital"]
        DESK["🏢 Insurer Desk · port 8070<br/>demo: plays the 6 insurers"]
    end
    subgraph HOSPITAL["Inside the hospital"]
        MAIL["📧 Nirmaya Mail · port 8025<br/>SMTP server (port 2525) + webmail"]
        HMS["💻 Nirmaya HMS · port 8061<br/>patients · claims · bills"]
        DB[("hms.db<br/>SQLite")]
        CLERK["👩‍💼 Billing clerk"]
    end

    HMS -- "claims + itemised bills<br/>(CSV export)" --> DESK
    DESK -- "settlement e-mails<br/>(SMTP)" --> MAIL
    MAIL -- "reads every e-mail and PDF" --> CLERK
    CLERK -- "retypes each settlement" --> HMS
    HMS --- DB
```
The only link between the mailbox and the HMS is a person: the billing clerk.

| System | Port | Folder | What it is |
|---|---|---|---|
| **Nirmaya HMS** | 8061 | `legacy_system/` | The hospital's billing system |
| **Nirmaya Mail** | 8025 (web), 2525 (SMTP) | `mail_portal/` | The hospital's e-mail server and webmail |
| **Insurer Desk** | 8070 | `demo/insurer_desk/` | Demo only: lets you play an insurer and send real settlement e-mails |

## 2. Nirmaya HMS (the billing system)
A Flask web app on a SQLite database, written in an old style on purpose (it's the hospital's legacy software).

| File | Job |
|---|---|
| `backend/app.py` | The web server: pages, the JSON API and two CSV exports |
| `backend/db.py` | The database: creates the tables, runs queries, saves a settlement |
| `frontend/patients.html` | Patient register; *Register New Patient* with an itemised bill creates a claim |
| `frontend/claims.html` | The Claims Register: every claim with billed, paid and status |
| `frontend/claim.html` | One claim: patient, itemised bill, and the settlement form the clerk types into |
| `frontend/hms.js`, `style.css` | Shared header and menu, the old-style look |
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
        text entered_by "the clerk's user ID"
    }
```

**A claim's status:**
```mermaid
stateDiagram-v2
    state "SUBMITTED" as S
    state "SETTLEMENT ENTERED" as E
    [*] --> S : patient registered with an insurer
    S --> E : a clerk types the settlement (claim page)
```

## 3. Nirmaya Mail (the hospital's e-mail)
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

## 4. A settlement's journey today
```mermaid
sequenceDiagram
    actor Staff as Front office
    participant HMS as Nirmaya HMS
    participant Desk as Insurer (Insurer Desk)
    participant Mail as Nirmaya Mail
    actor Clerk as Billing clerk

    Staff->>HMS: register the patient with an itemised bill
    HMS-->>Desk: the claim and its bill (claims export)
    Desk->>Desk: review the bill, cut some lines
    Desk->>Mail: settlement e-mail over SMTP (PDF, table or letter)
    Clerk->>Mail: open the e-mail and its PDF
    Clerk->>HMS: search for the patient (misspelt name, no claim number)
    Clerk->>HMS: type paid, deduction and reason
    Clerk->>Clerk: decide fair or unfair from memory
```

## 5. Demo tools (they play the outside world)
| File | Job |
|---|---|
| `demo/insurer_desk/` | The Insurer Desk: log in as an insurer (password `demo`), review a claim's bill, pick a reason, send the settlement e-mail over real SMTP |
| `demo/insurers/insurers.py` | The 6 insurers: who they are and how each writes its e-mail |
| `demo/insurers/documents.py`, `statements.py` | Build each insurer's PDF letters with `fpdf2` |
| `demo/insurers/policy.py` | Each insurer's policy: room-rent limit, co-pay, what each reason cuts from a bill |
| `demo/seed.py` | Resets the demo: 30 patients with claims and 21 settlement e-mails |

## 6. Tech stack
| Layer | Tools |
|---|---|
| Language | Python 3.11+ |
| Web servers | Flask |
| Database | SQLite |
| E-mail | aiosmtpd (SMTP server), smtplib (sending), Maildir |
| Data | pandas |
| PDFs | fpdf2 |
| Front ends | plain HTML, CSS, JavaScript (no build step) |

## 7. In a real hospital
| In this project | In a real hospital |
|---|---|
| SQLite `hms.db` | the HMS vendor's database (Oracle, SQL Server, MySQL...) |
| `/export/claims.csv` | the HMS's "Export to Excel" report, or a read-only database view |
| our SMTP server and Maildir | the hospital's mail server (Microsoft 365, Google Workspace) |
| the mailbox API | the Gmail API, Microsoft Graph, or IMAP |
| Insurer Desk | the insurers' own claim systems |
