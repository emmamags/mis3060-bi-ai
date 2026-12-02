"""
HW7 Part D - Reconcile the dashboard KPIs (2024) against an independent pandas calculation,
and check the 2024 rows of data/growth_extract.csv against the tier and region results.

Extends HW6 scripts/01_reconcile_measures.py (same columns and tolerances).

Run from the hw07 folder in VS Code:
    python scripts/01_reconcile_kpis.py            # reads the CSVs in ../hw05
    python scripts/01_reconcile_kpis.py <data_dir>

Inputs
  - Wildcat Capital CSVs (default ../hw05)
  - reports/powerbi_values.csv   (measure, slice, value) read from Power BI
  - data/growth_extract.csv      (for the extract check)
Output
  - reports/kpi_reconciliation.csv (measure, slice, powerbi_value, pandas_value, abs_diff, match)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW07 = Path(__file__).resolve().parents[1]
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW07.parent / "hw05"
REPORTS = HW07 / "reports"
EXTRACT = HW07 / "data" / "growth_extract.csv"

YEAR = 2024
PAGE2_TIER = "Retail"   # <- the tier you drill through to for Page 2 (Retail, HNW or UHNW)

CURRENCY = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Ending Clients",
            "Avg AUM per Client"}
TEXT = {"Alpha Signal"}

# ------------------------------------------------------------------ load data
snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
txn = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA_DIR / "dim_client.csv")[["client_id", "client_tier"]]
advisor = pd.read_csv(DATA_DIR / "dim_advisor.csv")[["advisor_id", "region"]]


def attach(df):
    """Tier via dim_client, region via dim_advisor (the fact's own advisor_id), as in the model."""
    df = df.merge(client, on="client_id", how="left", validate="many_to_one")
    df = df.merge(advisor, on="advisor_id", how="left", validate="many_to_one")
    assert df["client_tier"].notna().all() and df["region"].notna().all(), "unmatched keys"
    return df


snap, fees, txn = attach(snap), attach(fees), attach(txn)


# ------------------------------------------------------------------ filters
def window(df, date_col, start, end, tier=None, region=None):
    out = df[(df[date_col] >= pd.Timestamp(start)) & (df[date_col] <= pd.Timestamp(end))]
    if tier is not None:
        out = out[out["client_tier"] == tier]
    if region is not None:
        out = out[out["region"] == region]
    return out


def last_snapshot(s):
    """Rows on the last snapshot date in the filter (DAX LASTNONBLANK pattern)."""
    return s if s.empty else s[s["snapshot_date"] == s["snapshot_date"].max()]


def ratio(num, den):
    return num / den if pd.notna(den) and den != 0 else np.nan


# ------------------------------------------------------------------ measures
def ending_aum(s):
    last = last_snapshot(s)
    return last["aum"].sum() if not last.empty else np.nan


def ending_clients(s):
    last = last_snapshot(s)
    return last["client_id"].nunique() if not last.empty else np.nan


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


def year_measures(year, tier=None, region=None):
    """Every dashboard measure for one calendar year plus optional tier / region filters.
    LY = the same window shifted back one year (SAMEPERIODLASTYEAR)."""
    start, end = f"{year}-01-01", f"{year}-12-31"
    s = window(snap, "snapshot_date", start, end, tier, region)
    f = window(fees, "fee_date", start, end, tier, region)
    t = window(txn, "txn_date", start, end, tier, region)
    s_ly = window(snap, "snapshot_date", f"{year-1}-01-01", f"{year-1}-12-31", tier, region)

    e, ly, flows = ending_aum(s), ending_aum(s_ly), net_flows(t)
    clients = ending_clients(s)
    alpha = weighted_alpha(s)
    market = e - ly - flows if pd.notna(e) and pd.notna(ly) else np.nan
    return {
        "Ending AUM": e,
        "Ending AUM LY": ly,
        "AUM YoY %": ratio(e - ly, ly),
        "Net Flows": flows,
        "Market Change": market,
        "Organic Growth Rate": ratio(flows, ly),
        "Ending Clients": clients,
        "Avg AUM per Client": ratio(e, clients),
        "Fee Yield (bps)": ratio(f["amount"].sum() * 12 * 10000, s["aum"].sum()),
        "AUM-Weighted Alpha": alpha,
        "Alpha Signal": alpha_signal(alpha),
    }


# ------------------------------------------------------------------ pandas side
rows = []
PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change",
               "Organic Growth Rate"]
SPLIT = ["Net Flows", "Market Change"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal"]

firm = year_measures(YEAR)
rows += [(m, f"Firm ({YEAR})", firm[m]) for m in PAGE1_CARDS]

tiers = sorted(client["client_tier"].unique())
regions = sorted(advisor["region"].unique())
for tier in tiers:
    v = year_measures(YEAR, tier=tier)
    rows += [(m, f"{tier} ({YEAR})", v[m]) for m in SPLIT]
for region in regions:
    v = year_measures(YEAR, region=region)
    rows += [(m, f"{region} ({YEAR})", v[m]) for m in SPLIT]

p2 = year_measures(YEAR, tier=PAGE2_TIER)
rows += [(m, f"Page 2: {PAGE2_TIER} ({YEAR})", p2[m]) for m in PAGE2_CARDS]

pandas_side = pd.DataFrame(rows, columns=["measure", "slice", "pandas_value"])

# ------------------------------------------------------------------ compare with Power BI
pbi = pd.read_csv(REPORTS / "powerbi_values.csv", dtype={"slice": str, "value": str})
pbi = pbi.rename(columns={"value": "powerbi_value"})
dups = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
if not dups.empty:
    print("WARNING: duplicate rows in powerbi_values.csv:")
    print(dups.to_string(index=False))
recon = pbi.merge(pandas_side, on=["measure", "slice"], how="outer", indicator=True)

missing = recon[recon["_merge"] != "both"]
if not missing.empty:
    print("WARNING: rows present on only one side:")
    print(missing[["measure", "slice", "_merge"]].to_string(index=False))


def compare(row):
    m, p, q = row["measure"], row["powerbi_value"], row["pandas_value"]
    if row["_merge"] != "both":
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
REPORTS.mkdir(exist_ok=True)
recon.to_csv(REPORTS / "kpi_reconciliation.csv", index=False)

n_match = int(recon["match"].sum())
print(f"Rows compared: {len(recon)}   matches: {n_match}   mismatches: {len(recon) - n_match}")
if n_match < len(recon):
    print(recon[~recon["match"]].to_string(index=False))
print(f"Wrote {REPORTS / 'kpi_reconciliation.csv'}")

# ------------------------------------------------------------------ Part D3: extract check
# The 2024 rows of data/growth_extract.csv, summed to tier, to region and to the firm, must equal
# the pandas rows above (which are the rows reconciled against Power BI). Every expected slice
# is checked; a missing slice is a MISMATCH, not a skip.
ext = pd.read_csv(EXTRACT)
ext = ext[ext["year"] == YEAR]
ext_ok = True


def pandas_value(measure, slice_name):
    hit = pandas_side.loc[(pandas_side["measure"] == measure) & (pandas_side["slice"] == slice_name),
                          "pandas_value"]
    return hit.iloc[0] if not hit.empty else np.nan


def check(label, extract_value, target, tol=0.05):
    global ext_ok
    diff = abs(extract_value - target) if pd.notna(extract_value) and pd.notna(target) else np.nan
    ok = pd.notna(diff) and diff <= tol   # extract is rounded to cents, summed over up to 15 rows
    ext_ok &= ok
    ev = f"{extract_value:>18,.2f}" if pd.notna(extract_value) else f"{'MISSING':>18}"
    print(f"  {label:<38} extract={ev}  recon={target:>18,.2f}  "
          f"diff={diff:.4f}  {'OK' if ok else 'MISMATCH'}")


print(f"\nExtract check ({YEAR}): growth_extract.csv summed vs kpi_reconciliation rows")
n_expected = len(tiers) * len(regions)
print(f"  rows for {YEAR}: {len(ext)} (expected {n_expected})")
ext_ok &= len(ext) == n_expected

for key, names in (("client_tier", tiers), ("region", regions)):
    sums = ext.groupby(key)[["net_flows", "market_change"]].sum()
    for name in names:                                   # every expected slice, even if absent
        for col, measure in (("net_flows", "Net Flows"), ("market_change", "Market Change")):
            got = sums.at[name, col] if name in sums.index else np.nan
            check(f"{measure} {name}", got, pandas_value(measure, f"{name} ({YEAR})"))

# Firm totals, including the balance columns (an equal error in both would cancel in market_change)
firm_slice = f"Firm ({YEAR})"
for col, measure in (("ending_aum", "Ending AUM"), ("ending_aum_ly", "Ending AUM LY"),
                     ("net_flows", "Net Flows"), ("market_change", "Market Change")):
    check(f"{measure} firm", ext[col].sum() if len(ext) else np.nan,
          pandas_value(measure, firm_slice), tol=0.10)

# Page 2 tier balance
check(f"Ending AUM {PAGE2_TIER}", ext.loc[ext["client_tier"] == PAGE2_TIER, "ending_aum"].sum(),
      pandas_value("Ending AUM", f"Page 2: {PAGE2_TIER} ({YEAR})"))

print("Extract check:", "PASS" if ext_ok else "FAIL")
if n_match < len(recon):
    print("Note: the extract check compares with pandas; see the reconciliation mismatches above.")

sys.exit(0 if (n_match == len(recon) and ext_ok) else 1)
