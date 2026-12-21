# ClaimTrail: AI Claim Reconciliation for a Hospital
*An FDE training project · Nirmaya Multispeciality Hospital (a fictional hospital with a real problem)*

**Slides:** [hospital-insurance.netlify.app](https://hospital-insurance.netlify.app/#1)

Insurers e-mail the hospital to say how much they paid for each patient, and why they paid less. Every insurer writes
those e-mails differently, so a clerk used to **read every letter and retype it** into the hospital's billing system
(HMS). ClaimTrail adds **one new tab** to that same HMS: it reads the e-mails with AI, matches them to the right
claims, decides which cuts are fair and which are worth an appeal, and fills in the register after a staff check.

| | Before (by hand) | After (ClaimTrail) |
|---|---|---|
| Time for a month of settlements | about 3 days of typing | about 2 minutes |
| Claims checked | ~40 of 300 | all of them |
| Correct on the 30 sample claims | depends on the clerk | **30 / 30** |
| Unfair cuts found | whatever someone noticed | **5 of 5, ₹1,99,800**, each with a drafted appeal letter |

New to the project? Read **[docs/SOLUTION.md](docs/SOLUTION.md)** first: what an FDE is, the problem, and the solution
in simple words. Then **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** explains every component.

## How it works
```mermaid
flowchart LR
    M["📧 Insurer e-mails<br/>PDFs, tables, letters"] --> F["1 · FETCH<br/>new e-mails only<br/>(code)"]
    F --> R["2 · READ<br/>AI turns each e-mail<br/>into clean rows"]
    R --> X["3 · MATCH<br/>find the claim<br/>(code)"]
    X --> D["4 · DECIDE<br/>fair or unfair cut<br/>(code)"]
    D --> S["👩‍💼 Staff check"]
    S --> P["5 · POST<br/>into the HMS"]
```
**AI reads, code decides.** The AI only turns messy e-mails into the same clean shape, one row per patient. Every rupee
decision (which claim, how much was cut, fair or unfair) is a plain rule you can read in `rules.py`.

## Built on top of the legacy HMS
The hospital's HMS is not replaced. Its code is the same as in the legacy system (the `main` branch, or the
*Legacy System* zip); the solution adds a few marked lines:

| File | What changed |
|---|---|
| `integration/backend/app.py` | 2 lines: plug in the new tab's API |
| `integration/frontend/hms.js` | 1 menu link: *Claim Reconciliation* |
| `integration/frontend/claims.html`, `claim.html`, `style.css` | a hint, a result box on the claim page, result colours |
| **New:** `integration/backend/reconcile.py`, `frontend/reconcile.html` + `.js` | the new tab |
| **New:** `integration/claimtrail/` | the AI components |

See it yourself in the git repository: `git diff main fde-solution --stat -M`

## Run it
You need Python 3.11+ and a free [Gemini API key](https://aistudio.google.com/apikey).
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS / Linux: source .venv/bin/activate)
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and put your key in it (`.env` is private: never commit or share it):
```bash
copy .env.example .env            # Windows   (macOS / Linux: cp .env.example .env)
```
```
GEMINI_API_KEY=your-key-here
OPENAI_API_KEY=                   # optional backup
```
Then:
```bash
python demo/seed.py              # reset the demo: 30 patients with claims, 21 insurer e-mails in the mailbox
python start_integration.py      # start the three systems (Ctrl+C stops them)
```

| Portal | Address | What it is |
|---|---|---|
| **Nirmaya HMS** | http://127.0.0.1:8061 | The hospital's billing system, with the new *Claim Reconciliation* tab |
| **Nirmaya Mail** | http://127.0.0.1:8025 | The hospital's e-mail, where insurers send settlements |
| **Insurer Desk** | http://127.0.0.1:8070 | A demo tool that plays the 6 insurers (log in as `arogya`, `kavach`, ... password `demo`) |

## Try it
1. **The whole month:** HMS → *Claim Reconciliation* → **Import from billing mailbox** → check the results →
   **Post to Claims Register**. The claims show **AUTO-RECONCILED**; each unfair one has an appeal letter on its page.
2. **A brand-new claim:** HMS → *Patients* → *Register New Patient* (pick an insurer, fill in the bill) → Insurer Desk:
   log in as that insurer, *Review bill*, pick a reason, send → **Import** again: only the new e-mail is read.
3. **One letter, step by step:** open [`notebooks/pdf_to_structured_data.ipynb`](notebooks/pdf_to_structured_data.ipynb):
   a PDF letter → text → a Pydantic model → an AI agent fills it in.

Run the AI without the web page: `python integration/claimtrail/pipeline.py` (the three systems must be running).

## Folders
```
integration/          the HMS (same code as main's legacy_system/) + the new tab
  backend/            app.py, db.py (unchanged HMS) · reconcile.py (NEW: the tab's API)
  frontend/           the HMS pages · reconcile.html + reconcile.js (NEW: the tab)
  claimtrail/         NEW, the AI components: connectors · llm · ai · rules · pipeline
mail_portal/          Nirmaya Mail: SMTP server, mailbox API, webmail (unchanged)
demo/                 demo only: Insurer Desk, the 6 insurers' letter formats, seed.py (reset)
notebooks/            pdf_to_structured_data.ipynb: the AI idea on one letter
docs/                 SOLUTION · ARCHITECTURE · GLOSSARY
database/             hms.db, created on first run (not in git)
```
New words? See [docs/GLOSSARY.md](docs/GLOSSARY.md). The hospital before ClaimTrail is the legacy system
(the `main` branch, or the *Legacy System* zip).
