---
name: airdrop-eligibility-checker
description: Check a wallet against an airdrop's published criteria before chasing it — active days, transaction count, volume, balance, holding time, and required tasks — with an ELIGIBLE, ALMOST THERE, or NOT ELIGIBLE verdict. No network, no API key.
summary: Read an airdrop's published criteria against a wallet's own facts, score eligibility 0 to 100, and say plainly whether to claim, fix the gaps first, or skip the airdrop entirely.
version: 1.0.0
tags:
  - airdrop
  - eligibility
  - snapshot
  - criteria check
  - wallet
  - sybil
  - KYC
  - claim
  - crypto
  - onchain
keywords:
  - airdrop eligibility check
  - airdrop criteria
  - airdrop snapshot date
  - wallet eligible airdrop
  - sybil flagged wallet
  - airdrop KYC required
  - airdrop claim value
use_cases:
  - Check whether a wallet qualifies for an airdrop before spending time on it
  - Find exactly which criteria a wallet is missing so the gaps can be fixed
  - Spot a wallet created after the snapshot date before any work is wasted
  - Catch a Sybil flag, a geo block, or a KYC requirement before claiming
  - Decide whether a claim is worth the fee against the estimated value
docs_url: https://github.com/mrsaepudin40/airdrop-eligibility-checker
---

# Airdrop Eligibility Checker

Check a wallet against an airdrop's published criteria before
chasing it: the active days, the transaction count, the
volume, the balance, the holding time, and the required
tasks — scored 0 to 100, with a verdict of ELIGIBLE,
ALMOST THERE, or NOT ELIGIBLE.

Use this skill when the user asks whether a wallet qualifies
for an airdrop, which criteria a wallet is missing, whether
it is worth doing the tasks for an airdrop, whether a wallet
created after the snapshot can still qualify, or whether a
claim is worth the fee.

Do NOT use it to screen a free mint for scams (that is the
free-mint-scam-screen's job), to check whether claiming a
reward is worth the gas (that is the claim-cost-checker's
job), to check a token's holder spread (that is the
holder-distribution-checker's job), or to predict an
airdrop's value. An ELIGIBLE verdict is not a guarantee: a
project can change its criteria, flag a wallet late, or
close the claim window, and facts the snapshot does not
list cannot be scored.

## What this skill does NOT do

This skill never claims, signs, approves, or pays anything
on its own. Every state-changing action — a claim, an
approval, a task transaction — needs the user's explicit
instruction for that exact airdrop, wallet, and time. A
check report is not an instruction to claim. A NOT ELIGIBLE
verdict is not an instruction to buy, farm, or use another
wallet.

It never fetches the airdrop criteria itself and never
checks a wallet on its own. The facts in the snapshot —
the criteria from the project's own announcement and the
wallet's own activity — are gathered by the agent from the
project's announcement and the wallet's own records; the
checker only scores the facts in the input file. It never
submits identity documents: an airdrop that requires KYC is
a hard blocker, not a step to complete.

## Requirements

Python 3, a terminal, and read and write access to the working
files. No network calls, no API key, nothing to install. The
checker is `scripts/check.py`, standard library only,
self-contained. The eligibility facts in the input are
gathered by the agent from the project's announcement and
the wallet; the checker only does the scoring on the numbers
in the input file.

## Workflow

### 1. Gather the eligibility snapshot

Ask for the airdrop name, the chain, and the project's own
announcement, then read the published criteria from that
announcement — the minimum active days, transactions,
volume, balance, holding time, and required tasks — and the
wallet's own facts, and build one JSON object in the format
in `reference/eligibility-rules.md`:

- `airdrop`, `chain`: the airdrop name and chain, as the
  project publishes them.
- `min_active_days`, `min_tx_count`, `min_volume_usd`,
  `min_balance_usd`, `min_holding_days`: the published
  minimums. When the announcement does not publish a
  minimum for one of these, put `0` — never invent a
  threshold.
- `required_tasks`: the required off-chain tasks as a list
  of short names, e.g. `["join_discord", "follow_x",
  "swap_once"]` — an empty list when the airdrop has no
  required tasks.
- `active_days`, `tx_count`, `volume_usd`, `balance_usd`,
  `holding_days`: the wallet's own facts.
- `completed_tasks`: the required tasks the wallet has
  actually done.
- `wallet_created_after_snapshot`: `true` only when the
  wallet was created after the project's snapshot date.
- `sybil_flagged`: `true` only when the project flags the
  wallet as Sybil.
- `geo_blocked`: `true` only when the wallet's region is
  blocked from this airdrop.
- `kyc_required`: `true` only when the airdrop requires KYC.
- `snapshot_date_known`: `false` when the snapshot date is
  not published.
- `claim_window_days`, `claim_fee_usd`,
  `estimated_value_usd`: the claim window, fee, and
  estimated value (`null` when unknown — never guess a
  value).

A missing fact scores as no deduction — never as met — and
is listed in the report under `unknown_facts`. When the user
has no real snapshot yet, offer
`examples/sample-eligible.json` as a test first, and say
clearly that it is invented sample data, not a real wallet.

Refuse a snapshot that is not JSON, or that lacks `airdrop`,
`chain`, `min_active_days`, `min_tx_count`,
`min_volume_usd`, `min_balance_usd`, `min_holding_days`,
`required_tasks`, `active_days`, `tx_count`, `volume_usd`,
`balance_usd`, `holding_days`, `completed_tasks`,
`wallet_created_after_snapshot`, `sybil_flagged`,
`geo_blocked`, or `kyc_required`. Never invent a criterion,
a wallet fact, a snapshot date, or an estimated value.

### 2. Run the checker

Run the checker from the skill folder. It writes a check
report and prints the verdict.

```bash
python3 scripts/check.py --input snapshot.json --output report.json
```

The checker reads only the input file given on the command
line. It makes no network calls and reads no other file. If
it exits with an error, report the error exactly and do not
hand-write a check report to replace it.

### 3. Present the check and get the go-ahead

Report the check before any claim:

- The verdict: ELIGIBLE, ALMOST THERE, or NOT ELIGIBLE,
  with the eligibility score.
- Every hard blocker, when there is one: a wallet created
  after the snapshot, a Sybil flag, a geo block, or a KYC
  requirement.
- Every gap, with its deduction and reason, so the user
  sees exactly which criteria are missing — and, for
  ALMOST THERE, which gaps can still be fixed.
- The missing tasks by name, so the user knows what is left
  to do.
- The green flags, when there are any, so the user sees
  what checked out.
- The unknown facts, when there are any, so the user knows
  which criteria were not scored and must be verified
  before claiming.

A NOT ELIGIBLE verdict means do not spend time or gas on
that airdrop with that wallet — a wallet born after the
snapshot, a Sybil flag, a geo block, or a KYC requirement
cannot be fixed by doing more tasks. An ALMOST THERE
verdict means the gaps are fixable: do the missing tasks,
add the missing activity, and re-check before the snapshot
or the claim window closes. An ELIGIBLE verdict still means
re-check the claim window and fee right before claiming —
criteria, windows, and fees move. Get the user's explicit
go-ahead before any claim, even for a report that says
ELIGIBLE.

### 4. Claim and verify

After the user's explicit instruction to claim, claim only
the airdrop, wallet, and chain the user named. Then read
the wallet back and confirm the tokens arrived in the
amount the project promised. When the claim is short, late,
or missing, stop, report the reason, and do not retry by
changing the inputs. Never mark an airdrop received from
the attempt alone.

## Files

- `SKILL.md` — this workflow.
- `scripts/check.py` — the complete checker in dependency-free
  Python 3. Run it as shown above. It takes `--input` and
  `--output`.
- `reference/eligibility-rules.md` — the snapshot schema, the
  deduction weights, the hard blockers, and the verdict
  bands.
- `examples/sample-eligible.json` — an invented Lumen
  Airdrop wallet on Base: 45 active days, 22 tx, $350
  volume, $120 balance, 90 holding days, all 3 tasks done.
  Its check report is in
  `examples/sample-report-eligible.json`.
- `examples/sample-almost.json` — an invented Nova Airdrop
  wallet on Arbitrum: 25 active days (min 30), $420 volume
  (min $500), 2 of 3 tasks done. Its check report is in
  `examples/sample-report-almost.json`.
- `examples/sample-not-eligible.json` — an invented Astra
  Airdrop wallet on Solana: created after the snapshot,
  Sybil-flagged, KYC required, most criteria missed. Its
  check report is in
  `examples/sample-report-not-eligible.json`.

## Provenance

Built from proven airdrop practice: never chase an airdrop
with a wallet born after the snapshot date; never do tasks
for an airdrop that requires KYC; never spend gas claiming
less than the fee costs; and check the published criteria
first, because the gap list — not the hype — decides
whether the wallet qualifies. The rules come from real
airdrop experience: the announcement lists the minimums,
but the wallet's own activity, the snapshot date, and the
Sybil flag are what actually decide eligibility.
