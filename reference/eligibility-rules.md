# Airdrop eligibility rules

How an eligibility snapshot is scored: the schema, the
deduction weights, the hard blockers, and the verdict bands.
The checker (`scripts/check.py`) implements exactly these
rules.

## Snapshot schema

One JSON object. Required: `airdrop`, `chain`,
`min_active_days`, `min_tx_count`, `min_volume_usd`,
`min_balance_usd`, `min_holding_days`, `required_tasks`,
`active_days`, `tx_count`, `volume_usd`, `balance_usd`,
`holding_days`, `completed_tasks`,
`wallet_created_after_snapshot`, `sybil_flagged`,
`geo_blocked`, `kyc_required`. Everything else is optional,
but a missing fact is listed in the report under
`unknown_facts` — never scored as met, never guessed.

The eligibility score starts at 100 and deductions subtract
from it, floored at 0. Missing required tasks deduct 8 each,
at most 3 counted (max −24); any further missing tasks are
listed with weight 0.

| Field | Type | Meaning |
| --- | --- | --- |
| `airdrop` | string | Airdrop name as published, e.g. `Lumen Airdrop` |
| `chain` | string | Chain the airdrop is on, e.g. `Base` |
| `as_of` | string | Date the snapshot was taken, e.g. `2026-12-03` |
| `min_active_days` | number (>= 0) | Minimum distinct active days the criteria require |
| `min_tx_count` | number (>= 0) | Minimum transactions the criteria require |
| `min_volume_usd` | number (>= 0) | Minimum volume in USD the criteria require |
| `min_balance_usd` | number (>= 0) | Minimum wallet balance in USD the criteria require |
| `min_holding_days` | number (>= 0) | Minimum holding days the criteria require |
| `required_tasks` | list of strings | Required off-chain tasks, e.g. `["join_discord", "follow_x"]` |
| `active_days` | number (>= 0) | The wallet's distinct active days |
| `tx_count` | number (>= 0) | The wallet's transaction count |
| `volume_usd` | number (>= 0) | The wallet's volume in USD |
| `balance_usd` | number (>= 0) | The wallet's current balance in USD |
| `holding_days` | number (>= 0) | The wallet's holding days |
| `completed_tasks` | list of strings | Required tasks the wallet has actually done |
| `wallet_created_after_snapshot` | boolean | `true` when the wallet was created after the snapshot date |
| `sybil_flagged` | boolean | `true` when the project flags the wallet as Sybil |
| `geo_blocked` | boolean | `true` when the wallet's region is blocked from this airdrop |
| `kyc_required` | boolean | `true` when the airdrop requires KYC |
| `snapshot_date_known` | boolean | `false` when the snapshot date is not published (default `true`) |
| `claim_window_days` | number (>= 0) or `null` | Days left in the claim window |
| `claim_fee_usd` | number (>= 0) or `null` | Gas/fee to claim, in USD |
| `estimated_value_usd` | number (>= 0) or `null` | Estimated value of the allocation, in USD |

## Hard blockers

Any one of these ends the check at NOT ELIGIBLE, whatever
the score:

1. **Wallet created after snapshot** —
   `wallet_created_after_snapshot` is `true`. A wallet born
   after the snapshot cannot be eligible, whatever it does
   now.
2. **Sybil flagged** — `sybil_flagged` is `true`. The
   allocation is withheld even if every other criterion is
   met.
3. **Geo blocked** — `geo_blocked` is `true`. The claim page
   will refuse the wallet's region.
4. **KYC required** — `kyc_required` is `true`. No identity
   documents are ever submitted for a free claim.

## Deduction weights

Score starts at 100 (higher = more eligible), floored at 0.
Weights subtract.

| Weight | Flag | Condition |
| --- | --- | --- |
| −15 | `active_days_below_min` | active days below the minimum |
| −15 | `tx_count_below_min` | transaction count below the minimum |
| −15 | `volume_below_min` | volume below the minimum |
| −10 | `balance_below_min` | balance below the minimum |
| −10 | `holding_below_min` | holding days below the minimum |
| −8 each | `missing_task` | each required task not done (max 3 counted, −24) |
| −10 | `claim_cost_over_value` | claim fee higher than the estimated value |
| −5 | `claim_window_short` | claim window under 7 days |

Green flags (no weight, shown for what checked out): every
numeric criterion met; every required task done; volume at
least 2x the minimum; holding time at least 2x the minimum;
estimated value at least 2x the claim fee.

## Verdict bands

| Score | Verdict | Meaning |
| --- | --- | --- |
| 90–100 | ELIGIBLE | Wallet meets the published criteria — claim it when the window opens |
| 60–89 | ALMOST THERE | Wallet is close — fix the gaps listed before the snapshot or the claim window closes |
| 0–59 | NOT ELIGIBLE | Wallet does not meet the criteria — do not spend time or gas chasing this airdrop |
| any hard blocker | NOT ELIGIBLE | Regardless of score |

## Worked examples

- **LUMEN airdrop** (sample-eligible): Base, 45 active days
  (min 30), 22 tx (min 10), $350 volume (min $100), $120
  balance (min $10), 90 holding days (min 30), all 3 tasks
  done, claim fee $0.50 vs $45 estimated value — no
  deductions, **100/100, ELIGIBLE**.
- **NOVA airdrop** (sample-almost): Arbitrum, 25 active days
  (min 30), 25 tx (min 20), $420 volume (min $500), $80
  balance (min $50), 75 holding days (min 60), 2 of 3 tasks
  done — −15 active days, −15 volume, −8 missing task
  (`follow_x`) — **62/100, ALMOST THERE**.
- **ASTRA airdrop** (sample-not-eligible): Solana, wallet
  created after the snapshot, Sybil-flagged, KYC required,
  5 active days (min 30), 2 tx (min 10), $0 volume (min
  $100), $0 balance (min $10), 3 holding days (min 30),
  0 of 2 tasks done, claim fee $2.00 vs $1.50 estimated value,
  claim window 5 days — −15 active days, −15 tx count,
  −15 volume, −10 balance, −10 holding, −16 missing tasks,
  −10 claim cost over value, −5 short claim window —
  **4/100, NOT ELIGIBLE**, with 3 hard blockers.
