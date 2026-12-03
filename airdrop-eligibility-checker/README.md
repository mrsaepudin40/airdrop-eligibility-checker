# Airdrop Eligibility Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py)
[![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/eligibility-rules.md)

Check a wallet against an airdrop's published criteria before
chasing it — active days, transaction count, volume, balance,
holding time, and required tasks — scored 0 to 100, with an
**ELIGIBLE**, **ALMOST THERE**, or **NOT ELIGIBLE** verdict.

No network calls. No API key. Python 3 standard library only.

## Quick start

```bash
python3 scripts/check.py --input snapshot.json --output report.json
```

Example output:

```
Astra Airdrop (Solana): 4/100 — NOT ELIGIBLE
Wallet: 5.0 active days, 2.0 tx, $0.00 volume, $0.00 balance, 3.0 holding days — 0/2 tasks done
HARD BLOCKER: Wallet was created after the snapshot date — it cannot be eligible for this airdrop, whatever it does now
HARD BLOCKER: Wallet is flagged as Sybil by the project — the allocation is withheld even if every other criterion is met
HARD BLOCKER: This airdrop requires KYC — no identity documents are ever submitted for a free claim
```

## How it works

1. Gather the eligibility facts (the project's published
   criteria + the wallet's own activity) into one JSON
   snapshot — see `reference/eligibility-rules.md` for the
   schema.
2. Run `scripts/check.py` on the snapshot. It scores the
   wallet's eligibility and writes a JSON report.
3. Read the verdict before any claim: **ELIGIBLE** (90–100),
   **ALMOST THERE** (60–89), or **NOT ELIGIBLE** (0–59, or
   any hard blocker).

Hard blockers — any one ends the check at NOT ELIGIBLE:

- Wallet created after the snapshot date
- Wallet flagged as Sybil by the project
- Wallet's region blocked from the airdrop
- Airdrop requires KYC

Deductions — score starts at 100:

| Deduction | Gap |
| --- | --- |
| −15 | Active days below the minimum |
| −15 | Transaction count below the minimum |
| −15 | Volume below the minimum |
| −10 | Balance below the minimum |
| −10 | Holding days below the minimum |
| −8 each (max −24) | Each required task not done |
| −10 | Claim fee higher than the estimated value |
| −5 | Claim window under 7 days |

## Examples

- `examples/sample-eligible.json` — Lumen Airdrop, Base:
  every criterion met, all 3 tasks done → **100/100,
  ELIGIBLE**. Report: `examples/sample-report-eligible.json`.
- `examples/sample-almost.json` — Nova Airdrop, Arbitrum:
  25/30 active days, $420/$500 volume, 1 task missing →
  **62/100, ALMOST THERE**. Report:
  `examples/sample-report-almost.json`.
- `examples/sample-not-eligible.json` — Astra Airdrop,
  Solana: created after snapshot, Sybil-flagged, KYC
  required, most criteria missed → **4/100, NOT ELIGIBLE**.
  Report: `examples/sample-report-not-eligible.json`.

## What it does NOT do

It never claims, signs, or pays anything. It never fetches
criteria or wallet facts — the snapshot is gathered by the
agent from the project's announcement and the wallet's own
records. It never submits identity documents: KYC is a hard
blocker. See `SKILL.md` for the full workflow.
