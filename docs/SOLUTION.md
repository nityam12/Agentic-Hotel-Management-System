# The Problem and the Solution

## 1. What is an FDE?
A **Forward Deployed Engineer (FDE)** is an engineer who works *at the client*, not far away in a product team.

| An FDE... | Instead of... |
|---|---|
| goes to the client and watches how the work is really done | guessing the problem from a meeting |
| finds the one problem that costs the most time or money | building a long list of features |
| builds the **smallest fix that works** | a big new system |
| fits it **inside the systems the client already has** | asking the client to replace their software |
| proves it with numbers (rupees, hours, accuracy) | "it looks good" |

In this project you play the FDE. The client is **Nirmaya Multispeciality Hospital** (fictional).

## 2. The client's world
```mermaid
flowchart LR
    H["🏥 Hospital<br/>treats an insured patient"] -- "1 · claim + itemised bill" --> I["🏢 Insurer"]
    I -- "2 · settlement e-mail<br/>'we paid ₹X, cut ₹Y because...'" --> M["📧 Hospital mailbox"]
    M -- "3 · a clerk reads it" --> C["👩‍💼 Billing clerk"]
    C -- "4 · retypes it by hand" --> HMS["💻 HMS<br/>billing system"]
```
1. When an insured patient is treated, the hospital sends the **insurer** a **claim** with the **itemised bill**
   (room rent, doctor fees, tests, medicines, ...).
2. The insurer pays, often **less than billed**, and e-mails a **settlement**: how much it paid and why it cut the rest.
3. A clerk opens each e-mail and its PDF, finds the patient, and types the amount paid, the cut and the reason
   into the HMS.

## 3. The problem statement
> Insurers settle claims by e-mail in six different formats. The hospital's staff retype every settlement into the
> HMS by hand, so it is slow, full of mistakes, and most unfair cuts are never noticed or challenged.

**Why the e-mails are hard to handle:** every insurer writes them its own way.

| Insurer | How it sends a settlement | What makes it hard |
|---|---|---|
| Suraksha Health | PDF letter with a details box | name written surname first: "SHARMA ANJALI" |
| Arogya Plus TPA | PDF typed letter | **no claim number**, name often misspelt: "aanjali sharma" |
| Jeevan Raksha | letter typed in the e-mail body | no claim number, initial + surname: "A. Sharma" |
| Kavach General | PDF remittance note, one row per patient | several patients in one e-mail |
| Swasthya Bharat TPA | table in the e-mail body | several patients in one e-mail |
| Sanjeevani General | PDF statement, a small table per patient | several patients in one e-mail |

**What it costs the hospital:**

| Problem | Effect |
|---|---|
| Slow | about **3 days of typing** every month |
| Error-prone | misspelt names lead to wrong matches; amounts get mistyped |
| Incomplete | only about **40 of 300** claims a month get checked |
| Money lost | an unfair cut is only challenged if someone notices it |

**Fair or unfair?** Some cuts are allowed by the policy. Others are worth an appeal.

| Fair cut (the policy allows it) | Unfair cut (worth an appeal) |
|---|---|
| Room rent above the policy's daily limit | Investigation charges (tests) disallowed |
| Non-payable items (gloves, masks) | Implant cost not payable |
| Co-pay (the patient's share, e.g. 10%) | Treatment "not medically justified", excess charges, documents "not submitted" |

**The running example: Anjali Sharma, claim HSP-1011, insurer Arogya.** Billed ₹3,11,600, paid ₹2,33,200: a cut of
₹78,400 for *"Investigation charges disallowed"*. The e-mail spells her name "aanjali sharma" and has no claim number.
Her policy covers tests, so the cut is **unfair**, but only if someone finds the letter, matches it and checks it.

## 4. The solution: ClaimTrail
The FDE does not replace the HMS. ClaimTrail is **one new tab inside the same HMS**, *Claim Reconciliation*, with
one rule: **AI reads, code decides.**

```mermaid
flowchart LR
    A["📧 New e-mails<br/>in the mailbox"] --> B["1 · FETCH<br/>code"]
    B --> C["2 · READ<br/>🤖 AI"]
    C --> D["3 · MATCH<br/>code"]
    D --> E["4 · DECIDE<br/>code"]
    E --> F["5 · APPEAL DRAFT<br/>🤖 AI"]
    F --> G["👩‍💼 Staff check"]
    G --> H["6 · POST<br/>into the HMS"]
```

| Step | Who does it | What happens | Anjali's claim |
|---|---|---|---|
| 1 · Fetch | code | download the e-mails not processed yet, and the text of their PDFs | the Arogya e-mail and its PDF |
| 2 · Read | **AI** | turn each e-mail, whatever its format, into the same clean rows, one per patient | name "aanjali sharma", billed 311600, paid 233200, reason "Investigation charges disallowed", category OTHER |
| 3 · Match | code | find the claim: by claim number, or the same billed amount + a similar name | HSP-1011 (amount 3,11,600 + similar name) |
| 4 · Decide | code | cut = billed − paid; room limit / non-covered items / co-pay = fair, anything else = unfair | cut ₹78,400 → **Unfair cut** |
| 5 · Appeal | **AI** | draft a short appeal letter for each unfair cut | a letter asking Arogya to pay ₹78,400 |
| 6 · Post | staff press a button | write the results into the HMS, status AUTO-RECONCILED | the claim is filled in |

**Why AI only for reading?** Reading six messy formats is what AI is good at. Money decisions must be the same every
time and easy to check, so they are plain rules in code. If the AI misreads the billed amount or the name, no claim
matches, so nothing is saved and the e-mail is tried again next time. And staff check every row before *Post*.

**The shape the AI must fill in** (a Pydantic model, so the answer is always checked):

| Field | Type | Anjali's value |
|---|---|---|
| `claim_no` | text or none | none |
| `patient_name` | text | aanjali sharma |
| `billed` | number | 311600 |
| `paid` | number | 233200 |
| `reason` | text | Investigation charges disallowed |
| `category` | ROOM_LIMIT · NOT_COVERED_ITEMS · PATIENT_SHARE · OTHER | OTHER |

## 5. Safe by design
| Rule | How |
|---|---|
| The HMS is not replaced | same code as before, plus one tab and a few marked lines |
| Read-only until a person says so | ClaimTrail only reads the HMS export and the mailbox; it writes only when staff press *Post* |
| Never overwrite people's work | a claim already settled (by a clerk or earlier) is skipped |
| Only new e-mails | e-mails already processed are skipped; one the AI could not read is tried again next time |
| E-mails stay unread for staff | ClaimTrail reads them without marking them as read |
| Keys stay secret | the AI key lives in a git-ignored `.env` file, loaded with `python-dotenv`, never printed |

## 6. The result (30 sample claims, 21 e-mails, 6 insurers)
| Measure | Result |
|---|---|
| Claims correct | **30 / 30** (every insurer 5 / 5) |
| Unfair cuts found | **5 of 5: ₹1,99,800**, each with a drafted appeal letter |
| False alarms (appeal for a fair cut) | **0** |
| Total cut across the month | ₹2,57,000 |
| Time | about 2 minutes, instead of about 3 days |

Next: **[ARCHITECTURE.md](ARCHITECTURE.md)** shows every component and how they connect.
