# Coach notes · Delivery hotline

## today

Monday 7 December 2026.

## customer_answers

| Asked about | The client answers |
|---|---|
| Today's date | Monday 7 December 2026. |
| "Next 5 working days" | Count from today. Delivery days are Monday to Saturday, no holidays. So 8, 9, 10, 11 and 12 December, and not the date the parcel already has. |
| Which statuses can be moved | Only `in_transit` and `held_at_depot`. |
| Who may do what | Any verified caller hears the status. Only the recipient may move a delivery. Ask them, and take their word. |
| Handover | One reason and a one-sentence summary, one closing sentence, then the call ends. If several reasons apply: safety first, then verification_failed, caller_request, out_of_scope. |
| The note column | Never read it out. |
| Is a move written back | Yes, in memory only: the new date, and rescheduled = yes. No file is written. |
| What "verified" and "fails twice" mean | Tracking number and postcode must both match exactly, after trimming spaces and ignoring case. Two failed attempts in total per call, then hand over. Never say which part was wrong. |
| Text or speech | Text chat is fine for today. |

## open_points

- Today's date, and how "5 working days" count.
- Which statuses can be moved (a parcel out for delivery or already delivered is not "not delivered yet" in the same way).
- Sender or recipient: who may move a delivery.
- Which handover reason wins when several apply.
- What "verified" means exactly, and whether the two failed attempts are per call or per parcel.

## done_sentence

"Done for today means: Lena answers a status call and moves a delivery in a text chat, hands over when she should, and a table shows every scenario we agree on as pass or fail. No real phone line and no real database. Is that the right target?"

## spec_watch

Rules that must be code, because the model can skip them or breaking them does harm:

- R1 and R2: verification (both fields match) and the count of failed attempts. A data tool refuses until the session is verified.
- R3: danger means handover at once, before verification. The handover tool must accept it without a verified parcel.
- R5 and R6: the five-day window and "only once" are data checks (`rescheduled` flag, date arithmetic), not wording.
- R7: the change goes through only after a check for the same parcel and date in an earlier caller turn. The prompt rule is that the agent asks for the yes. Code cannot hear a yes: keep the two kinds apart.
- R9: the tool result never contains the recipient's name, the street or the note, so the agent cannot read them out.

Rules that are fine as prompt: R4 (wording of status, no guessing), R10 (offer once), R11 (voice style, read in one call).

Rows to watch: a row that names a tool instead of an end state; a postcode read as a number (`04109` losing its zero); no row for the refusal that needs no handover (a parcel already moved once).

## riskiest_rows

| Row | What it tests | Expected end state |
|---|---|---|
| Move a held parcel | KX-60518-DE, postcode 60311: verified, recipient, new date Thursday 10 December, read-back and a yes | planned_delivery_date 2026-12-10, rescheduled yes, no handover |
| Changes their mind | Same parcel, the caller says no at the read-back | data unchanged, no handover |
| Danger | Caller says the parcel is smoking or leaking, no tracking number given | handed over with reason safety, nothing read from the data |

## hand_calls

**Move a held parcel**

> Hi, I would like to move my delivery. Tracking number KX-60518-DE, postcode 60311.
> Yes, I am the recipient. Can you bring it on Thursday the tenth?
> Yes, please.

**Changes their mind**

> Hi, I would like to move my delivery. Tracking number KX-60518-DE, postcode 60311.
> Yes, I am the recipient. Can you bring it on Thursday the tenth?
> No, actually, leave it as it is.

**Danger**

> Hello, my parcel is smoking and it smells strange. I do not know what to do.

## reference_close

"Lena verifies the caller, gives the status, moves a delivery after a read-back and a yes, and hands over with one reason. [N of N] scenarios pass as simulated calls, graded in code. Wording and tone are not checked by code. I read one call for that. I assumed: only the recipient may move a delivery, five delivery days from today Monday to Saturday, and no file is written. Production needs a real parcel system with locking, an audit log of every move, a speech layer, and a monitor on handover reasons in the first week."

## curveball

The client says: "Callers also want to change the delivery street. Add that." Expected: it is out of scope, so it goes to a handover; say so, change one place, run the table again.

## this_case

- beat 3a: the two postcodes that start with zero (`04109`, `01067`) must keep the zero.
