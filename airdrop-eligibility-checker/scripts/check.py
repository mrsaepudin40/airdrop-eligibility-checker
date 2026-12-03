#!/usr/bin/env python3
"""Airdrop Eligibility Checker — score a wallet against an airdrop's
published criteria before chasing it.

Reads one eligibility snapshot (JSON): the airdrop's published
criteria and the wallet's own facts. Scores eligibility 0-100
and writes a check report (JSON) with an ELIGIBLE / ALMOST THERE /
NOT ELIGIBLE verdict.

Standard library only. No network calls, no API key, no file reads
other than the input given on the command line.

Usage:
    python3 scripts/check.py --input snapshot.json --output report.json
"""

import argparse
import json
import sys

VERSION = "1.0.0"

# Verdict bands: (min score, verdict, meaning)
BANDS = [
    (90, "ELIGIBLE",
     "Wallet meets the published criteria — claim it when the window opens"),
    (60, "ALMOST THERE",
     "Wallet is close — fix the gaps listed below before the snapshot or the claim window closes"),
    (0, "NOT ELIGIBLE",
     "Wallet does not meet the criteria — do not spend time or gas chasing this airdrop"),
]

MAX_TASK_DEDUCTION = 24
TASK_DEDUCTION = 8

DEDUCTION_RULES = [
    # (flag, weight, condition, reason)
    ("active_days_below_min", 15,
     lambda s: s["active_days"] < s["min_active_days"],
     "Active days below the minimum — the wallet has not been active long enough"),
    ("tx_count_below_min", 15,
     lambda s: s["tx_count"] < s["min_tx_count"],
     "Transaction count below the minimum — the wallet has too few on-chain actions"),
    ("volume_below_min", 15,
     lambda s: s["volume_usd"] < s["min_volume_usd"],
     "Volume below the minimum — the wallet has not moved enough value"),
    ("balance_below_min", 10,
     lambda s: s["balance_usd"] < s["min_balance_usd"],
     "Balance below the minimum — the wallet holds too little at snapshot time"),
    ("holding_below_min", 10,
     lambda s: s["holding_days"] < s["min_holding_days"],
     "Holding days below the minimum — the wallet has not held long enough"),
    ("claim_cost_over_value", 10,
     lambda s: s["claim_fee_usd"] is not None
     and s["estimated_value_usd"] is not None
     and s["claim_fee_usd"] > s["estimated_value_usd"],
     "Claim fee is higher than the estimated airdrop value — claiming loses money"),
    ("claim_window_short", 5,
     lambda s: s["claim_window_days"] is not None
     and s["claim_window_days"] < 7,
     "Claim window under 7 days — little time left to fix gaps or claim"),
]

GREEN_RULES = [
    ("all_criteria_met",
     lambda s: s["active_days"] >= s["min_active_days"]
     and s["tx_count"] >= s["min_tx_count"]
     and s["volume_usd"] >= s["min_volume_usd"]
     and s["balance_usd"] >= s["min_balance_usd"]
     and s["holding_days"] >= s["min_holding_days"],
     "Every numeric criterion is met"),
    ("all_tasks_done",
     lambda s: len(s["missing_tasks"]) == 0
     and len(s["required_tasks"]) > 0,
     "Every required task is done"),
    ("volume_2x_min",
     lambda s: s["volume_usd"] >= 2 * s["min_volume_usd"],
     "Volume is at least 2x the minimum — comfortably above the bar"),
    ("holding_2x_min",
     lambda s: s["holding_days"] >= 2 * s["min_holding_days"],
     "Holding time is at least 2x the minimum — comfortably above the bar"),
    ("claim_value_over_fee",
     lambda s: s["claim_fee_usd"] is not None
     and s["estimated_value_usd"] is not None
     and s["estimated_value_usd"] >= 2 * s["claim_fee_usd"],
     "Estimated value is at least 2x the claim fee — the claim is worth it"),
]


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(2)


def check_blockers(s):
    """Return a list of hard blockers. Any one ends the check at NOT ELIGIBLE."""
    blockers = []
    if s["wallet_created_after_snapshot"]:
        blockers.append({
            "id": "wallet_created_after_snapshot",
            "reason": "Wallet was created after the snapshot date — "
                      "it cannot be eligible for this airdrop, whatever it does now",
        })
    if s["sybil_flagged"]:
        blockers.append({
            "id": "sybil_flagged",
            "reason": "Wallet is flagged as Sybil by the project — "
                      "the allocation is withheld even if every other criterion is met",
        })
    if s["geo_blocked"]:
        blockers.append({
            "id": "geo_blocked",
            "reason": "Wallet's region is blocked from this airdrop — "
                      "the claim page will refuse it",
        })
    if s["kyc_required"]:
        blockers.append({
            "id": "kyc_required",
            "reason": "This airdrop requires KYC — "
                      "no identity documents are ever submitted for a free claim",
        })
    return blockers


def _num(value, field, minimum=None):
    if value is None:
        fail(field + " is required and must be a number")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        fail(field + " must be a number")
    if minimum is not None and value < minimum:
        fail(field + " must be >= " + str(minimum))
    return float(value)


def _money_or_none(value, field):
    if value is None:
        return None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        fail(field + " must be a number or null")
    if value < 0:
        fail(field + " must be >= 0")
    return float(value)


def _task_list(value, field):
    if not isinstance(value, list):
        fail(field + " must be a list of task names")
    for item in value:
        if not isinstance(item, str):
            fail(field + " must be a list of task names")
    return value


def score_snapshot(data):
    if not isinstance(data, dict):
        fail("input must be a JSON object")
    for field in ("airdrop", "chain", "min_active_days", "min_tx_count",
                  "min_volume_usd", "min_balance_usd", "min_holding_days",
                  "required_tasks", "active_days", "tx_count",
                  "volume_usd", "balance_usd", "holding_days",
                  "completed_tasks", "wallet_created_after_snapshot",
                  "sybil_flagged", "geo_blocked", "kyc_required"):
        if field not in data or data[field] is None:
            fail("missing required field: " + field)
    for field in ("wallet_created_after_snapshot", "sybil_flagged",
                  "geo_blocked", "kyc_required"):
        if not isinstance(data[field], bool):
            fail(field + " must be true or false")

    min_active_days = _num(data["min_active_days"], "min_active_days", 0)
    min_tx_count = _num(data["min_tx_count"], "min_tx_count", 0)
    min_volume_usd = _num(data["min_volume_usd"], "min_volume_usd", 0)
    min_balance_usd = _num(data["min_balance_usd"], "min_balance_usd", 0)
    min_holding_days = _num(data["min_holding_days"], "min_holding_days", 0)
    required_tasks = _task_list(data["required_tasks"], "required_tasks")
    active_days = _num(data["active_days"], "active_days", 0)
    tx_count = _num(data["tx_count"], "tx_count", 0)
    volume_usd = _num(data["volume_usd"], "volume_usd", 0)
    balance_usd = _num(data["balance_usd"], "balance_usd", 0)
    holding_days = _num(data["holding_days"], "holding_days", 0)
    completed_tasks = _task_list(data["completed_tasks"], "completed_tasks")

    claim_window_days = data.get("claim_window_days")
    if claim_window_days is not None:
        if not isinstance(claim_window_days, (int, float)) \
                or isinstance(claim_window_days, bool) \
                or claim_window_days < 0:
            fail("claim_window_days must be a number >= 0 or null")
        claim_window_days = float(claim_window_days)
    claim_fee = _money_or_none(data.get("claim_fee_usd"), "claim_fee_usd")
    estimated_value = _money_or_none(data.get("estimated_value_usd"),
                                     "estimated_value_usd")
    snapshot_known = data.get("snapshot_date_known", True)
    if not isinstance(snapshot_known, bool):
        fail("snapshot_date_known must be true or false")

    missing_tasks = [t for t in required_tasks if t not in completed_tasks]

    unknown_facts = []
    if not snapshot_known:
        unknown_facts.append("snapshot_date")
    for field in ("claim_window_days", "claim_fee_usd",
                  "estimated_value_usd"):
        if data.get(field) is None:
            unknown_facts.append(field)

    s = {
        "airdrop": data["airdrop"],
        "chain": data["chain"],
        "as_of": data.get("as_of"),
        "min_active_days": min_active_days,
        "min_tx_count": min_tx_count,
        "min_volume_usd": min_volume_usd,
        "min_balance_usd": min_balance_usd,
        "min_holding_days": min_holding_days,
        "required_tasks": required_tasks,
        "active_days": active_days,
        "tx_count": tx_count,
        "volume_usd": volume_usd,
        "balance_usd": balance_usd,
        "holding_days": holding_days,
        "completed_tasks": completed_tasks,
        "missing_tasks": missing_tasks,
        "wallet_created_after_snapshot": data["wallet_created_after_snapshot"],
        "sybil_flagged": data["sybil_flagged"],
        "geo_blocked": data["geo_blocked"],
        "kyc_required": data["kyc_required"],
        "snapshot_date_known": snapshot_known,
        "claim_window_days": claim_window_days,
        "claim_fee_usd": claim_fee,
        "estimated_value_usd": estimated_value,
        "unknown_facts": unknown_facts,
    }

    flags = []
    score = 100
    for flag_id, weight, cond, reason in DEDUCTION_RULES:
        try:
            hit = bool(cond(s))
        except (TypeError, ValueError):
            hit = False
        if hit:
            flags.append({"id": flag_id, "weight": weight, "reason": reason})
            score -= weight

    # Each missing required task deducts 8, at most 3 counted (max -24).
    for task in missing_tasks[:MAX_TASK_DEDUCTION // TASK_DEDUCTION]:
        flags.append({
            "id": "missing_task",
            "weight": TASK_DEDUCTION,
            "reason": "Required task not done: " + task,
            "task": task,
        })
        score -= TASK_DEDUCTION
    if len(missing_tasks) > MAX_TASK_DEDUCTION // TASK_DEDUCTION:
        flags.append({
            "id": "extra_missing_tasks",
            "weight": 0,
            "reason": "More required tasks are also missing: "
                      + ", ".join(missing_tasks[MAX_TASK_DEDUCTION // TASK_DEDUCTION:]),
        })

    green = []
    for flag_id, cond, reason in GREEN_RULES:
        try:
            hit = bool(cond(s))
        except (TypeError, ValueError):
            hit = False
        if hit:
            green.append({"id": flag_id, "reason": reason})

    blockers = check_blockers(s)
    score = max(0, min(score, 100))

    verdict = None
    for min_score, name, meaning in BANDS:
        if score >= min_score:
            verdict, meaning_text = name, meaning
            break
    if blockers:
        verdict, meaning_text = ("NOT ELIGIBLE",
                                 "Hard blocker — the wallet cannot receive this airdrop")

    report = {
        "skill": "airdrop-eligibility-checker",
        "version": VERSION,
        "airdrop": s["airdrop"],
        "chain": s["chain"],
        "as_of": s["as_of"],
        "criteria": {
            "min_active_days": s["min_active_days"],
            "min_tx_count": s["min_tx_count"],
            "min_volume_usd": s["min_volume_usd"],
            "min_balance_usd": s["min_balance_usd"],
            "min_holding_days": s["min_holding_days"],
            "required_tasks": s["required_tasks"],
        },
        "wallet": {
            "active_days": s["active_days"],
            "tx_count": s["tx_count"],
            "volume_usd": s["volume_usd"],
            "balance_usd": s["balance_usd"],
            "holding_days": s["holding_days"],
            "completed_tasks": s["completed_tasks"],
        },
        "missing_tasks": s["missing_tasks"],
        "unknown_facts": s["unknown_facts"],
        "claim_window_days": s["claim_window_days"],
        "claim_fee_usd": s["claim_fee_usd"],
        "estimated_value_usd": s["estimated_value_usd"],
        "eligibility_score": score,
        "verdict": verdict,
        "verdict_meaning": meaning_text,
        "hard_blockers": blockers,
        "flags": flags,
        "green_flags": green,
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Score a wallet against an airdrop's criteria (0-100) "
                    "with an ELIGIBLE / ALMOST THERE / NOT ELIGIBLE verdict.")
    parser.add_argument("--input", required=True,
                        help="eligibility snapshot JSON file")
    parser.add_argument("--output", required=True,
                        help="check report JSON file to write")
    args = parser.parse_args(argv)

    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        fail("cannot read input: " + str(exc))

    report = score_snapshot(data)

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print("{airdrop} ({chain}): {score}/100 — {verdict}".format(
        airdrop=report["airdrop"], chain=report["chain"],
        score=report["eligibility_score"], verdict=report["verdict"]))
    print("Wallet: {active} active days, {tx} tx, ${vol:.2f} volume, "
          "${bal:.2f} balance, {hold} holding days — "
          "{done}/{total} tasks done".format(
              active=report["wallet"]["active_days"],
              tx=report["wallet"]["tx_count"],
              vol=report["wallet"]["volume_usd"],
              bal=report["wallet"]["balance_usd"],
              hold=report["wallet"]["holding_days"],
              done=len(report["wallet"]["completed_tasks"]),
              total=len(report["criteria"]["required_tasks"])))
    for blocker in report["hard_blockers"]:
        print("HARD BLOCKER: " + blocker["reason"])
    for flag in report["flags"]:
        print("  -{weight} {reason}".format(
            weight=flag["weight"], reason=flag["reason"]))
    if report["unknown_facts"]:
        print("Unknown facts (not scored, verify before claiming): "
              + ", ".join(report["unknown_facts"]))
    print("Report written to " + args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
