"""Shared preparation and metrics for the dashboard and batch analysis."""
from __future__ import annotations
import pandas as pd
import numpy as np

REQUIRED = [
    "hotel", "is_canceled", "arrival_date_year", "arrival_date_month",
    "arrival_date_day_of_month", "stays_in_weekend_nights",
    "stays_in_week_nights", "adr", "lead_time", "market_segment",
]
NUMERIC = [c for c in REQUIRED if c not in ("hotel", "arrival_date_month", "market_segment")]
BANDS = ["0–6", "7–29", "30–89", "90+"]

def prepare(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    raw = raw.rename(columns=lambda c: str(c).strip().lower())
    missing = sorted(set(REQUIRED) - set(raw.columns))
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    if raw.columns.duplicated().any():
        raise ValueError("Duplicate column names in CSV.")
    d = raw[REQUIRED].copy()
    for c in NUMERIC:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    for c in ("hotel", "arrival_date_month", "market_segment"):
        d[c] = d[c].astype("string").str.strip().replace("", pd.NA)
    d = d.dropna().copy()
    valid = np.isfinite(d[NUMERIC]).all(axis=1)
    integers = [c for c in NUMERIC if c != "adr"]
    valid &= (d[integers] % 1 == 0).all(axis=1)
    d = d.loc[valid].copy()
    d["arrival_date"] = pd.to_datetime(
        d.arrival_date_year.astype(int).astype(str) + " " +
        d.arrival_date_month + " " + d.arrival_date_day_of_month.astype(int).astype(str),
        format="%Y %B %d", errors="coerce")
    d["nights"] = d.stays_in_weekend_nights + d.stays_in_week_nights
    d = d.loc[
        d.arrival_date.notna() & d.is_canceled.isin([0, 1]) &
        d.stays_in_weekend_nights.ge(0) & d.stays_in_week_nights.ge(0) &
        d.nights.gt(0) & d.adr.ge(0) & d.lead_time.ge(0)
    ].copy()
    d["month"] = d.arrival_date.dt.to_period("M").astype(str)
    d["year"] = d.arrival_date.dt.year
    d["room_nights"] = (d.nights * (1 - d.is_canceled)).astype(int)
    d["estimated_revenue"] = d.adr * d.room_nights
    d["lead_band"] = pd.cut(d.lead_time, [-1, 6, 29, 89, np.inf], labels=BANDS).astype("string")
    d["is_canceled"] = d.is_canceled.astype(int)
    return d.reset_index(drop=True), {
        "original_records": len(raw), "cleaned_records": len(d),
        "excluded_records": len(raw) - len(d),
    }

def summarize(d: pd.DataFrame, groups: list[str] | None = None) -> pd.DataFrame:
    if groups:
        out = d.groupby(groups, observed=True, dropna=False).agg(
            bookings=("is_canceled", "size"), cancellations=("is_canceled", "sum"),
            room_nights=("room_nights", "sum"), estimated_revenue=("estimated_revenue", "sum"),
        ).reset_index()
    else:
        out = pd.DataFrame([{
            "bookings": len(d), "cancellations": int(d.is_canceled.sum()),
            "room_nights": int(d.room_nights.sum()), "estimated_revenue": float(d.estimated_revenue.sum()),
        }])
    out["non_canceled"] = out.bookings - out.cancellations
    out["cancellation_pct"] = 100 * out.cancellations / out.bookings.replace(0, np.nan)
    out["realized_adr"] = out.estimated_revenue / out.room_nights.replace(0, np.nan)
    return out

def recommendations(d: pd.DataFrame) -> list[tuple[str, str]]:
    """Descriptive, data-dependent hypotheses; not causal or optimized prices."""
    if d.empty:
        return []
    monthly = summarize(d, ["month"]).sort_values("room_nights", ascending=False)
    notes = []
    if len(monthly) >= 2:
        high, low = monthly.iloc[0], monthly.iloc[-1]
        if high.room_nights > low.room_nights:
            notes.append(("Demand and pricing",
                f"{high.month} had {high.room_nights:,.0f} non-canceled booked nights versus "
                f"{low.room_nights:,.0f} in {low.month}. Test rate adjustments in high-volume periods "
                "and targeted offers in low-volume periods. Check partial months and capacity before acting."))
    lead = summarize(d, ["lead_band"])
    eligible = lead.loc[lead.bookings >= 30].sort_values("cancellation_pct", ascending=False)
    if not eligible.empty:
        row = eligible.iloc[0]
        notes.append(("Cancellation management",
            f"The {row.lead_band}-day lead-time group has the highest cancellation rate among "
            f"groups with ≥30 bookings ({row.cancellation_pct:.1f}%, n={row.bookings:,}). "
            "Review reminders or deposit policies and test customer response."))
    return notes
