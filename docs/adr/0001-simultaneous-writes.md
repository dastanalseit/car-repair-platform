# ADR-01. Keeping records correct when two requests arrive at once

Status: accepted for the MVP. Date: December 2026.

**Issue.** A customer can press the button twice, or a specialist can accept a request while the customer cancels it. A check in Python followed by a write is not safe, because both calls can pass the check. Linked requirements: FR-07, FR-09, BR-01, BR-07, NFR-04, S2.

**Criteria.** Exactly one valid result in 20 of 20 trials; the rule holds even if some code forgets to check it; little extra code.

| Option | Correct in the PoC | Holds if code forgets | Extra work |
|---|---|---|---|
| Check in Python only | No, 0 of 40 | No | None |
| UNIQUE constraint on review.request_id | Yes, 40 of 40 | Yes, the database enforces it | One error to translate into 409 |
| Lock the request row (SELECT FOR UPDATE) | Yes, 40 of 40 in both experiments | No, every code path has to take the lock | A transaction around each change |
| SERIALIZABLE transactions | Not tested | Yes | Failed transactions have to be retried |

**Decision.** Reviews use the UNIQUE constraint. Status changes use the row lock, because "one row per request" cannot describe a valid change of status.

**Trade-offs and consequences.** The review code no longer locks the request, which changes docs/database-design.md. This is safe because Completed is final and the owner never changes, so nothing can become invalid between the check and the insert. If I later add a way to reopen completed requests, the lock has to come back. All status changes must go through change_status(), and SQLite cannot be used in tests, since it has no row locks.
