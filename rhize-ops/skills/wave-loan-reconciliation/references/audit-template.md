# Private monthly audit template

Copy into the private accounting project; never fill this distributable copy with live
data. Keep original evidence immutable, and keep derived registers separately labeled.
Use decimal strings/integer cents. Blank = unknown; `0.00` = evidenced zero. All example
identifiers and amounts below are synthetic and must never select a live transaction.

## Run scope

- Business/provider identity, currency, month and exact bank/loan accounts:
- Authorized actions and scope; excluded/deletion/message/tax-workpaper actions:
- Applied checkpoint and existing annual adjustments:
- Source queries, date coverage, pagination completion, unavailable evidence:
- Original evidence paths, SHA-256, period, generation date, corrections/supersession:
- Report basis, date range, account filters; protected counts and balances before edits:

## Monthly queue

| Row | Bank date | Exact bank account | Description | Cash | Loan identity | Principal | Interest | Fees/category | Evidence + balance control | Exception/status |
| --- | --- | --- | --- | ---: | --- | ---: | ---: | --- | --- | --- |
| demo-A | 2030-04-12 | Synthetic bank A | Synthetic lender debit | 120.00 | Synthetic loan A | 90.00 | 28.00 | 2.00 / evidenced fee category | Paid record A; principal 990.00 → 900.00, no other movements | PREPARED |
| demo-B | 2030-04-12 | Synthetic bank A | Abbreviated synthetic debit | 80.00 | Unknown | | | | Bank row only | HELD: identity/allocation unknown |

`demo-A`: 12000 = 9000 + 2800 + 200 cents. Preserve 120.00 cash; transfer only 90.00
principal. A later notice scheduled for 120.00 is not itself proof of another payment.

## Per-payment checkpoint — persist before Save

- Register key: provider business + original bank transaction ID (synthetic example:
  `demo-business / demo-bank-tx-A`; a local row number is never a provider ID).
- Evidence-backed loan identity; exact destination provider account; authorization:
- Fresh observed date/time, UI target and raw before-readback path:
- Before: cash/currency, bank date, account, description, provenance, categories/split
  amounts, linked counterpart IDs/accounts/amounts and relevant unrelated fields:
- Proposed: principal transfer/category/account, interest, supported fees/categories;
  cents equality checked:
- State: PREPARED → SAVE_PENDING → SAVED_READBACK_PENDING → VERIFIED, or HELD.
  Persist SAVE_PENDING before invoking Save. A crash may leave this state even after a
  successful save; never use its name to infer that Save did not happen.
- Attempt/action timestamp; observed response, interruption or timeout:
- Reopened original exact ID and persisted values/categories; raw after-readback:
- Principal counterpart IDs/accounts/amounts after save; old full counterpart absent:
- Result, verification timestamp, unresolved check and next safe action:

Keep attempt history; update one canonical result per original provider ID. A new attempt
must not add another payment to totals. Do not mark VERIFIED with only a success toast,
list row, local proposal or unverified counterpart.

## Resume decisions — synthetic exercises

| Observed state for demo-bank-tx-A after interruption | Decision |
| --- | --- |
| Cash 120.00, principal 90.00, interest 28.00, fee 2.00 persisted; one 90.00 counterpart | Verify/log; no Save |
| Entire original before state and linked state positively verified unchanged | Refresh evidence/authorization; prepare checkpoint for one supported attempt |
| Detail unreadable, different split, wrong account or incomplete counterpart proof | Pending/held; no Save |
| New 90.00 counterpart plus old 120.00 counterpart remains | Hold; inspect exact relationship; no blind deletion |
| Two queue rows reference the same provider ID with different splits | Hold conflict; never count/apply twice |
| Two early payments have only a combined 50.00 interest control | Leave individual interest blank; no equal spread |

## Closeout

- Frozen supported source set = unique verified provider-ID set; held rows unchanged:
- Counts and cash/principal/interest/fees totals by loan and month; pending IDs/checks:
- Actual ledger posting multisets versus verified splits, original cash payments and
  counterpart relationships; protected counts/balances before/after:
- Lender opening + evidenced advances/refinances − principal ± documented adjustments
  = closing; current Wave principal; explained remaining gap and unresolved evidence:
- Basis/period/account scopes match? Cash Basis (Paid), Cash Only and Accrual are distinct.
- Old export archive path/hash; actual new Wave CSV path/hash/scope; derived table and
  accessibility capture paths labeled separately; required exports still missing:
- Original evidence hashes unchanged; prior tax adjustment checked before any refresh:
- Supported edits status; reconciliation status; access recovery status; next action:

Example partial outcome: verified supported rows; remaining allocations unknown; historical
gap explained but record-dependent; extra transfer pair retained; reconciliation open.
An accessibility capture with an export timeout remains a capture, never a downloaded CSV.
