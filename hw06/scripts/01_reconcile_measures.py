"""
HW6 Part B - Reconcile every Power BI measure against an independent pandas calculation.

Run from the hw06 folder in VS Code:
    python scripts/01_reconcile_measures.py

Inputs
  - The Wildcat Capital Clean CSVs (default: the hw05 folder next to hw06)
  - reports/powerbi_values.csv  (measure, slice, value) exported from DAX query view
Output
  - reports/measure_reconciliation.csv
    (measure, slice, powerbi_value, pandas_value, abs_diff, match)

The pandas side never reads anything from Power BI: every value is recomputed
from the CSVs. Power BI values are only read afterwards, for the comparison.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW06 = Path(__file__).resolve().parents[1]
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW06.parent / "hw05"
REPORTS = HW06 / "reports"

# Tolerances from the assignment: 0.01 for currency (and counts), 0.0001 for ratios
CURRENCY = {"Total Fees", "Net Flows", "AUM (naive SUM)", "Ending AUM", "Ending Clients",
            "Avg AUM per Client", "Ending AUM LY", "Ending AUM PM", "Avg Monthly AUM"}
TEXT = {"Alpha Signal"}

# ------------------------------------------------------------------ load data
snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
txn = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA_DIR / "dim_client.csv")[["client_id", "client_tier"]]

# Attach the client tier to each fact (the dim_client relationship in the model)
snap = snap.merge(client, on="client_id", how="left", validate="many_to_one")
fees = fees.merge(client, on="client_id", how="left", validate="many_to_one")
txn = txn.merge(client, on="client_id", how="left", validate="many_to_one")


# ------------------------------------------------------------------ filters
def window(df, date_col, start=None, end=None, tier=None):
    """Rows inside a date window (inclusive) and, optionally, one client tier."""
    out = df
    if start is not None:
        out = out[out[date_col] >= pd.Timestamp(start)]
    if end is not None:
        out = out[out[date_col] <= pd.Timestamp(end)]
    if tier is not None:
        out = out[out["client_tier"] == tier]
    return out


def last_snapshot(s):
    """Rows on the last snapshot date in the filter (DAX LASTNONBLANK pattern)."""
    if s.empty:
        return s
    return s[s["snapshot_date"] == s["snapshot_date"].max()]


# ------------------------------------------------------------------ measures
def ending_aum(s):
    last = last_snapshot(s)
    return last["aum"].sum() if not last.empty else np.nan


def ending_clients(s):
    last = last_snapshot(s)
    return last["client_id"].nunique() if not last.empty else np.nan


def avg_monthly_aum(s):
    n = s["snapshot_date"].nunique()
    return s["aum"].sum() / n if n else np.nan


def net_flows(t):
    return (t.loc[t["txn_type"] == "Deposit", "amount"].sum()
            - t.loc[t["txn_type"] == "Withdrawal", "amount"].sum())


def weighted_alpha(s):
    last = last_snapshot(s)
    ok = last[(last["is_return_suspect"] != 1) & last["active_alpha_ytd"].notna()]
    w = ok["aum"].sum()
    return (ok["aum"] * ok["active_alpha_ytd"]).sum() / w if w else np.nan


def alpha_signal(a):
    if pd.isna(a):
        return np.nan
    if a >= 0.02:
        return "Outperforming"
    if a <= -0.02:
        return "Lagging"
    return "In line"


def top10_share(s):
    last = last_snapshot(s)
    if last.empty:
        return np.nan
    by_client = last.groupby("client_id")["aum"].sum()
    return by_client.nlargest(10).sum() / by_client.sum()


def ratio(num, den):
    return num / den if pd.notna(den) and den != 0 else np.nan


def slice_measures(start, end, tier=None):
    """Every measure for one slice: a date window [start, end] plus an optional tier.
    LY / PM use the same window shifted back one year / one month, as the DAX
    time-intelligence functions shift the dates in the filter."""
    s = window(snap, "snapshot_date", start, end, tier)
    f = window(fees, "fee_date", start, end, tier)
    t = window(txn, "txn_date", start, end, tier)

    ly_start = pd.Timestamp(start) - pd.DateOffset(years=1)
    ly_end = pd.Timestamp(end) - pd.DateOffset(years=1)
    pm_start = pd.Timestamp(start) - pd.DateOffset(months=1)
    pm_end = pd.Timestamp(end) - pd.DateOffset(months=1)
    # DATEADD maps a month-end to the prior month's end (29 Feb -> 31 Jan, not 29 Jan)
    if pd.Timestamp(end).is_month_end:
        pm_end += pd.offsets.MonthEnd(0)

    e = ending_aum(s)
    ly = ending_aum(window(snap, "snapshot_date", ly_start, ly_end, tier))
    pm = ending_aum(window(snap, "snapshot_date", pm_start, pm_end, tier))
    clients = ending_clients(s)
    alpha = weighted_alpha(s)
    total_fees = f["amount"].sum()
    flows = net_flows(t)

    return {
        "Total Fees": total_fees,
        "Net Flows": flows,
        "AUM (naive SUM)": s["aum"].sum(),
        "Ending AUM": e,
        "Ending Clients": clients,
        "Avg AUM per Client": ratio(e, clients),
        "Ending AUM LY": ly,
        "AUM YoY %": ratio(e - ly, ly),
        "Ending AUM PM": pm,
        "AUM MoM %": ratio(e - pm, pm),
        "Avg Monthly AUM": avg_monthly_aum(s),
        "Fee Yield (bps)": ratio(total_fees * 12 * 10000, s["aum"].sum()),
        "Organic Growth Rate": ratio(flows, ly),
        "AUM-Weighted Alpha": alpha,
        "Alpha Signal": alpha_signal(alpha),
        "Top 10 Client Share": top10_share(s),
    }


# ------------------------------------------------------------------ build the pandas side
_dim_dates = pd.read_csv(DATA_DIR / "dim_date.csv", parse_dates=["date"])["date"]
DATE_MIN, DATE_MAX = _dim_dates.min(), _dim_dates.max()   # the range of dim_date
rows = []

# Grand total: every measure
for m, v in slice_measures(DATE_MIN, DATE_MAX).items():
    rows.append((m, "Total", v))

# By year: measures 0, 1, 4, 6-10
by_year = ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM",
           "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
for y in range(2020, 2025):
    vals = slice_measures(f"{y}-01-01", f"{y}-12-31")
    rows += [(m, str(y), vals[m]) for m in by_year]

# By client tier, 2024: measures 1, 3, 4, 7-11
by_tier = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
           "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]
for tier in sorted(client["client_tier"].dropna().unique()):
    vals = slice_measures("2024-01-01", "2024-12-31", tier)
    rows += [(m, f"{tier} (2024)", vals[m]) for m in by_tier]

# Measure 5 for December 2024
dec = slice_measures("2024-12-01", "2024-12-31")
rows += [(m, "Dec 2024", dec[m]) for m in ["Ending AUM PM", "AUM MoM %"]]

pandas_side = pd.DataFrame(rows, columns=["measure", "slice", "pandas_value"])

# ------------------------------------------------------------------ compare with Power BI
pbi = pd.read_csv(REPORTS / "powerbi_values.csv", dtype={"slice": str, "value": str})
pbi = pbi.rename(columns={"value": "powerbi_value"})

recon = pbi.merge(pandas_side, on=["measure", "slice"], how="outer", indicator=True)
missing = recon[recon["_merge"] != "both"]
if not missing.empty:
    print("WARNING: rows present on only one side:")
    print(missing[["measure", "slice", "_merge"]].to_string(index=False))


def compare(row):
    m, p, q = row["measure"], row["powerbi_value"], row["pandas_value"]
    if row["_merge"] != "both":   # a row missing from one side is never a match
        return pd.Series({"abs_diff": np.nan, "match": False})
    p_blank = pd.isna(p) or str(p).strip() == ""
    q_blank = pd.isna(q) if not isinstance(q, str) else False
    if p_blank or q_blank:
        return pd.Series({"abs_diff": np.nan, "match": p_blank and q_blank})
    if m in TEXT:
        return pd.Series({"abs_diff": np.nan, "match": str(p).strip() == str(q)})
    diff = abs(float(p) - float(q))
    tol = 0.01 if m in CURRENCY else 0.0001
    return pd.Series({"abs_diff": diff, "match": diff <= tol})


recon[["abs_diff", "match"]] = recon.apply(compare, axis=1)
recon = recon[["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]]
recon.to_csv(REPORTS / "measure_reconciliation.csv", index=False)

n_match = int(recon["match"].sum())
print(f"Rows compared: {len(recon)}   matches: {n_match}   mismatches: {len(recon) - n_match}")
if n_match < len(recon):
    print(recon[~recon["match"]].to_string(index=False))
print(f"Wrote {REPORTS / 'measure_reconciliation.csv'}")
sys.exit(0 if n_match == len(recon) else 1)
