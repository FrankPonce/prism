# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Cost and resource tracking: an append-only CSV ledger checked against a budget.

Ledger columns: timestamp, run_id, resource, quantity, unit, cost, currency, estimate, approved_by, note
- `cost` is what was actually spent (0 for free/local work; still log the quantity, e.g. CPU-hours,
  tokens, participant-hours, archive days).
- `estimate` is the ceiling agreed before the run. A run whose cost exceeds its estimate is an overrun
  and is reported, even if the total budget still holds.
- `approved_by` names the human who approved a paid run. An agent cannot approve its own spend.

Budget file (JSON): {"currency": "USD", "cap": 50, "warn_fraction": 0.8, "require_approval_above": 0}

Limits: the ledger only knows what is written into it. Reconcile it against the provider's own
billing after every paid run; the provider's record is authoritative.
"""
from __future__ import annotations

import csv
import os

from .common import Report, now_utc

COLUMNS = ("timestamp", "run_id", "resource", "quantity", "unit", "cost", "currency", "estimate",
           "approved_by", "note")
AGENT_NAMES = ("claude", "assistant", "agent", "codex", "gpt", "gemini", "astra", "auto")


class BudgetRefused(Exception):
    pass


def read_ledger(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _num(value, default=0.0) -> float:
    try:
        return float(value) if value not in (None, "") else default
    except ValueError:
        return float("nan")


def summarize(rows: list, budget: dict) -> Report:
    r = Report("cost")
    cap = float(budget.get("cap", 0))
    currency = budget.get("currency", "")
    warn_fraction = float(budget.get("warn_fraction", 0.8))
    threshold = float(budget.get("require_approval_above", 0))
    total, by_resource, by_run = 0.0, {}, {}
    for i, row in enumerate(rows, 2):
        where = f"row {i}"
        missing = [c for c in COLUMNS if c not in row]
        if missing:
            r.error("BAD_COLUMNS", f"missing columns {missing}", where)
            break
        cost = _num(row["cost"])
        if cost != cost:  # NaN
            r.error("BAD_NUMBER", f"cost {row['cost']!r} is not a number", where)
            continue
        if cost < 0:
            r.error("NEGATIVE_COST", "negative cost; record refunds as a note on the original row", where)
        if row.get("currency") and currency and row["currency"] != currency:
            r.error("CURRENCY_MISMATCH", f"{row['currency']} in a {currency} ledger", where)
        approver = (row.get("approved_by") or "").strip().lower()
        if cost > threshold:
            if not approver:
                r.error("UNAPPROVED_SPEND", f"{cost:g} spent with no named human approver", where)
            elif approver in AGENT_NAMES:
                r.error("SELF_APPROVED_SPEND", f"approver {approver!r} is an agent, not a human", where)
        est = _num(row.get("estimate"), default=-1)
        if est >= 0 and cost > est:
            r.warn("OVERRUN", f"run {row['run_id']} cost {cost:g} against an estimate of {est:g}", where)
        total += max(cost, 0)
        by_resource[row["resource"]] = by_resource.get(row["resource"], 0) + max(cost, 0)
        by_run[row["run_id"]] = by_run.get(row["run_id"], 0) + max(cost, 0)
    if cap and total > cap:
        r.error("OVER_CAP", f"total {total:.2f} {currency} exceeds the cap of {cap:.2f}")
    elif cap and total >= warn_fraction * cap:
        r.warn("NEAR_CAP", f"total {total:.2f} {currency} is at least {warn_fraction:.0%} of the cap")
    r.data = {"total": round(total, 6), "cap": cap, "remaining": round(cap - total, 6) if cap else None,
              "currency": currency, "by_resource": by_resource, "by_run": by_run, "rows": len(rows)}
    return r


def add_entry(path: str, budget: dict, run_id: str, resource: str, quantity: float, unit: str, cost: float,
              estimate: float | None = None, approved_by: str = "", note: str = "") -> dict:
    """Appends one row. Refuses (BudgetRefused) when the row would break the cap or lacks a human approver
    for paid work. The refusal is the point: the human raises the cap, not the agent."""
    rows = read_ledger(path)
    current = summarize(rows, budget).data["total"]
    cap = float(budget.get("cap", 0))
    if cost > float(budget.get("require_approval_above", 0)):
        if not approved_by.strip():
            raise BudgetRefused("paid work needs a named human approver (approved_by)")
        if approved_by.strip().lower() in AGENT_NAMES:
            raise BudgetRefused("an agent cannot approve spending")
    if cap and current + cost > cap:
        raise BudgetRefused(f"would bring the total to {current + cost:.2f}, above the cap of {cap:.2f}")
    row = {"timestamp": now_utc(), "run_id": run_id, "resource": resource, "quantity": f"{quantity:g}",
           "unit": unit, "cost": f"{cost:.4f}", "currency": budget.get("currency", ""),
           "estimate": "" if estimate is None else f"{estimate:.4f}", "approved_by": approved_by, "note": note}
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        if new:
            writer.writeheader()
        writer.writerow(row)
    return row
