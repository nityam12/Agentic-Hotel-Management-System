"""ClaimTrail's pipeline: insurer e-mails + the HMS claims export -> every claim filled in -> integration/claimtrail/output/results.csv
Run: python integration/claimtrail/pipeline.py   (needs the systems running: python start_integration.py, and GEMINI_API_KEY).
The Claim Reconciliation tab (integration/backend/reconcile.py) calls run(). Incremental: pass the previous results and only the NEW e-mails; earlier results are kept.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import ai
import connectors
import llm
import rules

# Folder where ClaimTrail keeps its results, e-mail copies and memory.
OUT = Path(__file__).resolve().parent / "output"   # claimtrail/output: results, processed e-mails, copies
# The columns ClaimTrail fills in for every claim it settles.
FILLED = ["letter_file", "name_on_letter", "matched_by", "paid", "cut", "reason", "category", "result"]


# Has the AI read one e-mail and returns its settlements, or None if the AI failed (retried next run).
def read(email, log):
    """AI reads one e-mail -> its settlements, or None if the AI call failed (the e-mail is retried next run)."""
    try:
        return ai.read_email(email["text"]).settlements
    except Exception as e:
        log(f"  {email['file']}: AI could not read it ({type(e).__name__}: {str(e)[:80]}), will retry next run")


# Has the AI write an appeal letter for one unfair cut; blank if the AI failed.
def draft(row, log):
    """AI drafts the appeal letter; if the AI call fails, the claim is kept without a draft."""
    try:
        return ai.draft_appeal(row)
    except Exception as e:
        log(f"  {row['claim_id']}: appeal not drafted ({type(e).__name__}), write it by hand or run again")
        return ""


# The whole flow: AI reads the e-mails, rules match and decide, AI drafts appeals, results are saved.
def run(emails, out=OUT, log=print, previous=None):
    """emails = [{file, text}] (see connectors.fetch_emails); previous = the results of earlier runs (kept as they are).
    Returns (results, handled): `handled` = files of e-mails that are done (every claim in them filled in now or
    already settled). The rest are retried later."""
    if not llm.READY:
        raise RuntimeError(llm.NO_KEY)
    out.mkdir(parents=True, exist_ok=True)
    claims = connectors.fetch_claims()                  # what the hospital billed (HMS export), with each status
    # What earlier runs filled in, per claim. Example: {'HSP-1011': {'paid': 233200, 'result': 'UNFAIR_CUT', ...}}
    earlier = {} if previous is None else previous[previous.letter_file.notna()].set_index("claim_id").to_dict("index")

    # 1. AI: read every e-mail (16 at a time) -> structured settlements (pydantic), one per patient in the e-mail
    with ThreadPoolExecutor(16) as pool:
        read_all = list(pool.map(lambda e: read(e, log), emails))

    # 2. RULES: find each settlement's claim, skip claims already settled, work out the cut, decide fair or unfair
    filled, handled, skipped = {}, set(), 0
    for email, settlements in zip(emails, read_all):
        name, ok = email["file"], settlements is not None
        for s in settlements or []:
            i, how = rules.find_claim(s, claims)
            if i is None:
                log(f"  {name}: no claim found for '{s.patient_name}' (will retry next run)")
                ok = False
                continue
            claim_id, status = claims.at[i, "claim_id"], claims.at[i, "status"]
            if status != "SUBMITTED" or claim_id in earlier:   # never redo or overwrite a settled claim
                log(f"  {name}: {claim_id} is already settled ({status}), skipped")
                skipped += 1
                continue
            cut = claims.at[i, "amount_claimed"] - s.paid
            filled[claim_id] = {"letter_file": name, "name_on_letter": s.patient_name, "matched_by": how, "paid": s.paid,
                                "cut": cut, "reason": s.reason, "category": s.category, "result": rules.decide(cut, s.category)}
        if ok:
            handled.add(name)

    # 3. One table: every HMS claim, with what earlier runs and this run filled in
    found = pd.DataFrame.from_dict({**earlier, **filled}, orient="index", columns=FILLED)
    df = claims.merge(found, left_on="claim_id", right_index=True, how="left")
    df["new"] = df.claim_id.isin(filled)
    no_letter = (df.status != "SUBMITTED").map({True: "IN_HMS", False: "NO_LETTER"})  # IN_HMS: settled in HMS some other way
    df["result"] = df.result.fillna(no_letter)

    # 4. AI: draft an appeal letter for each NEW unfair cut (letters from earlier runs are kept)
    todo = df[df.new & (df.result == "UNFAIR_CUT")].to_dict("records")
    with ThreadPoolExecutor(8) as pool:
        drafts = dict(zip([r["claim_id"] for r in todo], pool.map(lambda r: draft(r, log), todo)))
    letters = {claim_id: r["appeal_letter"] for claim_id, r in earlier.items()} | drafts
    df["appeal_letter"] = df.claim_id.map(letters).fillna("")
    df.to_csv(out / "results.csv", index=False)

    # 5. Report in rupees
    unfair = df[df.result == "UNFAIR_CUT"]
    log(f"This run: {len(emails)} new e-mail(s), {len(filled)} claim(s) filled in, {skipped} already settled, "
        f"{len(emails) - len(handled)} e-mail(s) to retry.")
    log(f"All claims so far: cut Rs. {pd.to_numeric(df.cut).where(lambda c: c > rules.TOLERANCE).sum():,.0f}. "
        f"Worth appealing: Rs. {pd.to_numeric(unfair.cut).sum():,.0f} across {len(unfair)} claims.")
    return df, handled


# Runs ClaimTrail on every e-mail in the mailbox when this file is started directly.
if __name__ == "__main__":
    run(connectors.fetch_emails(OUT / "inbox"))   # every e-mail in the billing mailbox, a full run
    print(f"Saved {OUT / 'results.csv'}")
