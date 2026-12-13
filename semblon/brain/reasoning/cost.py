"""Connected-provider cost governance beside RSS/CPU limits."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone


# Flat Connected estimate until a provider reports a positive price.
# check_budget and record_spend must use the same figure or the cap never moves.
CONNECTED_REQUEST_USD = 0.01


@dataclass(frozen=True)
class CostDecision:
    allowed: bool
    reason: str | None = None


def charge_usd(provider_kind: str, reported_usd: float = 0.0) -> float:
    """Spend to reserve and to record for one provider call."""
    reported = float(reported_usd or 0.0)
    if reported > 0:
        return reported
    if provider_kind == "connected":
        return CONNECTED_REQUEST_USD
    return 0.0


def _day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def check_budget(
    conn: sqlite3.Connection,
    provider_name: str,
    *,
    max_requests_per_day: int,
    max_estimated_usd_per_day: float,
    estimated_usd: float,
    background: bool,
    max_background_usd_per_day: float,
) -> CostDecision:
    row = conn.execute(
        """SELECT requests, estimated_usd, background_usd FROM brain_ai_cost_ledger
           WHERE day_utc=? AND provider_name=?""",
        (_day(), provider_name),
    ).fetchone()
    requests = int(row[0]) if row else 0
    spent = float(row[1]) if row else 0.0
    bg = float(row[2]) if row else 0.0
    if requests + 1 > max_requests_per_day:
        return CostDecision(False, "daily request budget exhausted")
    if spent + estimated_usd > max_estimated_usd_per_day:
        return CostDecision(False, "daily estimated spend budget exhausted")
    if background and bg + estimated_usd > max_background_usd_per_day:
        return CostDecision(False, "background spend budget exhausted")
    return CostDecision(True, None)


def record_spend(
    conn: sqlite3.Connection,
    provider_name: str,
    *,
    tokens_in: int,
    tokens_out: int,
    images: int,
    estimated_usd: float,
    background: bool = False,
) -> None:
    day = _day()
    bg = estimated_usd if background else 0.0
    conn.execute(
        """INSERT INTO brain_ai_cost_ledger(
             day_utc, provider_name, requests, tokens_in, tokens_out, images,
             estimated_usd, background_usd)
           VALUES (?,?,1,?,?,?,?,?)
           ON CONFLICT(day_utc, provider_name) DO UPDATE SET
             requests = requests + 1,
             tokens_in = tokens_in + excluded.tokens_in,
             tokens_out = tokens_out + excluded.tokens_out,
             images = images + excluded.images,
             estimated_usd = estimated_usd + excluded.estimated_usd,
             background_usd = background_usd + excluded.background_usd""",
        (day, provider_name, tokens_in, tokens_out, images, estimated_usd, bg),
    )
