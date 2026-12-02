"""
HW7 Part A5 - Build data/growth_extract.csv for prototyping the flows-vs-market split.

Run from the hw07 folder in VS Code:
    python scripts/00_make_extract.py            # reads the CSVs in ../hw05
    python scripts/00_make_extract.py <data_dir> # or from another folder

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).
Region = dim_advisor[region] of the advisor on each fact row, the same
fact -> dim_advisor relationship the Power BI model uses.

Columns
  year, client_tier, region
  ending_aum     BALANCE  sum of aum on the last snapshot of the year (dated 1 December)
  ending_aum_ly  BALANCE  ending_aum of the same tier x region one year earlier
                          (blank for the first year)
  net_flows      FLOW     Deposits - Withdrawals over the calendar year
                          (same definition as the Net Flows measure)
  market_change  FLOW     ending_aum - ending_aum_ly - net_flows (blank for the first year)

Built with pandas from the source CSVs only; nothing is read from Power BI.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW07 = Path(__file__).resolve().parents[1]
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW07.parent / "hw05"
OUT = HW07 / "data" / "growth_extract.csv"

# ------------------------------------------------------------------ load
snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
txn = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA_DIR / "dim_client.csv")[["client_id", "client_tier"]]
advisor = pd.read_csv(DATA_DIR / "dim_advisor.csv")[["advisor_id", "region"]]

def attach(df, name):
    """Tier from dim_client, region from dim_advisor via the fact's own advisor_id."""
    df = df.merge(client, on="client_id", how="left", validate="many_to_one")
    df = df.merge(advisor, on="advisor_id", how="left", validate="many_to_one")
    assert df["client_tier"].notna().all(), f"{name}: rows with no client tier"
    assert df["region"].notna().all(), f"{name}: rows with no region"
    return df


snap = attach(snap, "snap")
txn = attach(txn, "txn")

# Each client keeps one advisor (so one region) in every year: the data README relies on this
assert (snap.groupby("client_id")["advisor_id"].nunique() == 1).all(), "a client changed advisor"

assert not snap.duplicated(["client_id", "snapshot_date"]).any(), "duplicate client snapshots"

snap["year"] = snap["snapshot_date"].dt.year
txn["year"] = txn["txn_date"].dt.year
KEYS = ["year", "client_tier", "region"]

# ------------------------------------------------------------------ ending AUM (balance)
# Last snapshot date inside each year x tier x region, like LASTNONBLANK in DAX.
last_date = snap.groupby(KEYS)["snapshot_date"].transform("max")
last = snap[snap["snapshot_date"] == last_date]
assert (last["snapshot_date"].dt.month == 12).all(), "a slice has no December snapshot"
ending = last.groupby(KEYS, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})

# ------------------------------------------------------------------ net flows (flow)
signed = np.select([txn["txn_type"] == "Deposit", txn["txn_type"] == "Withdrawal"],
                   [txn["amount"], -txn["amount"]], 0.0)
flows = (txn.assign(net=signed).groupby(KEYS, as_index=False)["net"].sum()
         .rename(columns={"net": "net_flows"}))

# ------------------------------------------------------------------ full 75-row grid
years = sorted(snap["year"].unique())
assert years == list(range(years[0], years[-1] + 1)), "snapshot years are not consecutive"
assert set(txn["year"]) <= set(years), "transactions fall in a year with no snapshots"
grid = pd.MultiIndex.from_product(
    [years, sorted(client["client_tier"].unique()), sorted(advisor["region"].unique())],
    names=KEYS).to_frame(index=False)

out = (grid.merge(ending, on=KEYS, how="left", validate="one_to_one")
           .merge(flows, on=KEYS, how="left", validate="one_to_one"))
assert out["ending_aum"].notna().all(), "a year x tier x region has no snapshot"
out["net_flows"] = out["net_flows"].fillna(0.0)

# Prior-year balance of the same tier x region (blank for the first year)
prev = out[KEYS + ["ending_aum"]].assign(year=lambda d: d["year"] + 1)
out = out.merge(prev.rename(columns={"ending_aum": "ending_aum_ly"}), on=KEYS, how="left",
                validate="one_to_one")
out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]

out = out[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
out = out.sort_values(KEYS).reset_index(drop=True)
assert len(out) == 75, f"expected 75 rows, got {len(out)}"

OUT.parent.mkdir(exist_ok=True)
out.round(2).to_csv(OUT, index=False)
print(f"Wrote {OUT} ({len(out)} rows)")

# Quick firm-level check (sum of tiers x regions for each year)
firm = out.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum(min_count=1)
print(firm.map(lambda v: f"{v:,.2f}" if pd.notna(v) else ""))
