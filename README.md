# Nirmaya HMS: Insurance Settlements by Hand
*An FDE training project · Nirmaya Multispeciality Hospital (a fictional hospital with a real problem)*

**Slides:** [hospital-insurance.netlify.app](https://hospital-insurance.netlify.app/#1)

This repository is a small hospital's IT setup **as it works today**: an old billing system (the HMS), the hospital's
e-mail, and the insurers who settle its claims. Run it, use it like the billing staff do, and find out why insurance
settlements cost the hospital days of work and lakhs of rupees every month.

New to the project? Read **[docs/PROBLEM.md](docs/PROBLEM.md)** first: what an FDE is, and the problem in detail.
Then **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** explains every component.

## The problem in one picture
```mermaid
flowchart LR
    H["🏥 Hospital HMS"] -- "1 · claim + itemised bill" --> I["🏢 6 insurers"]
    I -- "2 · settlement e-mails<br/>6 different formats" --> M["📧 Hospital mailbox"]
    M -- "3 · read every PDF" --> C["😓 Billing clerk"]
    C -- "4 · retype by hand" --> H
```
Insurers often pay **less than billed** and e-mail the reason. Every insurer writes those e-mails its own way: PDF
letters, tables, several patients in one e-mail, often with no claim number and a misspelt name. A clerk reads each one
and retypes it into the HMS.

| Problem | Effect |
|---|---|
| Slow | about **3 days of typing** every month |
| Error-prone | misspelt names lead to wrong matches; amounts get mistyped |
| Incomplete | only about **40 of 300** claims a month get checked |
| Money lost | **unfair cuts** (cuts the policy doesn't allow) are only challenged if someone notices them |

> **Example: Anjali Sharma (claim HSP-1011, insurer Arogya).** Billed ₹3,11,600, paid ₹2,33,200: cut ₹78,400 for
> *"Investigation charges disallowed"*. The e-mail spells her *"aanjali sharma"* and has no claim number.
> Her policy covers tests, so the cut is **unfair**, but only if someone finds the letter, matches it and checks it.

## The systems
| Portal | Address | What it is |
|---|---|---|
| **Nirmaya HMS** | http://127.0.0.1:8061 | The hospital's billing system: patients with itemised bills, the Claims Register, claim pages |
| **Nirmaya Mail** | http://127.0.0.1:8025 | The hospital's e-mail. Insurers send settlements to `billing@nirmaya-hospital.example` |
| **Insurer Desk** | http://127.0.0.1:8070 | A demo tool that plays the 6 insurers. Log in, review a claim's bill, send a settlement e-mail |

Insurer Desk logins (password `demo` for all): `suraksha` · `arogya` · `jeevan` · `kavach` · `swasthya` · `sanjeevani`.

## Run it
You need Python 3.11+. No API keys (`.env.example` is only a placeholder here).
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS / Linux: source .venv/bin/activate)
pip install -r requirements.txt
python demo/seed.py               # reset the demo: 30 patients with claims, 21 insurer e-mails in the mailbox
python start_legacy.py            # start the three systems (Ctrl+C stops them)
```

## Try it: be the billing clerk
1. **One claim by hand.** Nirmaya Mail → open an Arogya e-mail and its PDF → find the patient in the HMS (the name is
   misspelt and there is no claim number) → open the claim → type the amount paid, *work out* the deduction, type the
   reason, and decide yourself whether the cut is fair. Now imagine 300 of them a month.
2. **A brand-new claim.** HMS → *Patients* → *Register New Patient* (pick an insurer, fill in the itemised bill) →
   Insurer Desk: log in as that insurer, *Review bill*, pick a reason, send → the e-mail arrives in Nirmaya Mail.

## Folders
```
legacy_system/        Nirmaya HMS: the hospital's billing system
  backend/            app.py (pages, API, CSV exports) · db.py (SQLite database)
  frontend/           the HMS pages: patients, claims register, claim page
mail_portal/          Nirmaya Mail: SMTP server, mailbox API, webmail
demo/                 demo only: Insurer Desk, the 6 insurers' letter formats, seed.py (reset)
docs/                 PROBLEM · ARCHITECTURE · GLOSSARY
database/             hms.db, created on first run (not in git)
```
New words? See [docs/GLOSSARY.md](docs/GLOSSARY.md). The FDE's solution to this problem is the
*Final Client Integration* (the `fde-solution` branch).
