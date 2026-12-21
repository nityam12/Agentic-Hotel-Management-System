# The Problem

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

## 4. See it for yourself
Run the systems (see the [README](../README.md)) and settle Anjali's claim by hand:

| Step | Where | What you do |
|---|---|---|
| 1 | Nirmaya Mail | find the Arogya e-mail about "aanjali sharma" and open its PDF |
| 2 | HMS → Patients | search for the patient: the name on the letter is misspelt, and there is no claim number |
| 3 | HMS → Claims Register | open her claim and compare the itemised bill with the letter |
| 4 | the claim page | type the amount paid, work out the deduction yourself, type the reason |
| 5 | in your head | decide whether the cut is fair: the HMS doesn't tell you |

Now imagine doing that for 300 claims a month, in six formats.

## 5. Questions an FDE asks next
| Question | Why it matters |
|---|---|
| Which part of this work is reading, and which part is deciding? | reading messy letters and making money decisions need different tools |
| Where does the data already live? | the HMS has the billed amounts; the mailbox has the letters. Can we read both without changing them? |
| What must never go wrong? | a settled claim must never be overwritten; staff must stay in control |
| How will we prove it works? | on the 30 sample claims: how many are right, how many rupees of unfair cuts are found |
| How do staff use it every day? | inside the HMS they already know, not in yet another tool |

Next: **[ARCHITECTURE.md](ARCHITECTURE.md)** shows every component of the hospital's systems.
