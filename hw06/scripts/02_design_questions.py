"""
HW6 Part C - pandas evidence for the four design questions.

Run from the hw06 folder:
    python scripts/02_design_questions.py

Reads the Wildcat Capital Clean CSVs from the hw05 folder (or a folder passed
as the first argument) and prints the numbers used in powerbi/measures.md.
"""
import sys
from pathlib import Path

import pandas as pd

HW06 = Path(__file__).resolve().parents[1]
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW06.parent / "hw05"

snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
txn = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA_DIR / "dim_client.csv")

# One snapshot per client per date: (a) takes one row per client, which equals
# [Ending AUM] (a SUM on that date) only if this holds
assert not snap.duplicated(["client_id", "snapshot_date"]).any(), "duplicate client snapshots"

last_date = snap["snapshot_date"].max()
last = snap[snap["snapshot_date"] == last_date]


def money(x):
    return f"${x:,.2f}"


# ------------------------------------------------------------------ (a)
print("=" * 70)
print("(a) Ending AUM vs SUMX ( VALUES ( client_id ), [Ending AUM] )")
ending = last["aum"].sum()
# SUMX evaluates [Ending AUM] once per client: each client's OWN last snapshot
per_client_last = snap.sort_values("snapshot_date").groupby("client_id").tail(1)
sumx = per_client_last["aum"].sum()
departed = per_client_last[per_client_last["snapshot_date"] < last_date]
departed = departed.merge(client[["client_id", "is_active"]], on="client_id")
print(f"  Ending AUM (last snapshot {last_date.date()}): {money(ending)}")
print(f"  SUMX over clients:                         {money(sumx)}")
print(f"  Difference:                                {money(sumx - ending)}")
print(f"  Clients whose last snapshot is before {last_date.date()}: {len(departed)}")
print(f"    their last balances add up to:           {money(departed['aum'].sum())}")
print(f"    year of their last snapshot:             "
      f"{departed['snapshot_date'].dt.year.value_counts().sort_index().to_dict()}")
print(f"    is_active in dim_client:                 {departed['is_active'].value_counts().to_dict()}")

# ------------------------------------------------------------------ (b)
print("=" * 70)
print("(b) 2024 Fee Yield (bps) vs ICE 9 Effective Fee Rate (bps)")
s24 = snap[snap["snapshot_date"].dt.year == 2024]
f24 = fees[fees["fee_date"].dt.year == 2024]
fee_yield = f24["amount"].sum() * 12 * 10000 / s24["aum"].sum()
eff_rate = f24["amount"].sum() * 12 * 10000 / f24["aum_basis"].sum()
print(f"  Fee Yield (bps)           = fees x 12 x 10,000 / snapshot aum: {fee_yield:.4f}")
print(f"  Effective Fee Rate (bps)  = fees x 12 x 10,000 / aum_basis:    {eff_rate:.4f}")

# Match every 2024 client-month snapshot to its fee row
m = s24.merge(f24, left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"],
              how="outer", indicator=True, validate="one_to_one")
billed = m[m["_merge"] == "both"]
unbilled = m[m["_merge"] == "left_only"]
fee_only = m[m["_merge"] == "right_only"]
print(f"  2024 fee rows with NO matching snapshot: {len(fee_only):,} (must be 0 for billed-only = Effective Fee Rate)")
print(f"  2024 snapshot rows: {len(s24):,}   2024 fee rows: {len(f24):,}")
print(f"  Snapshot months with NO fee row: {len(unbilled):,} "
      f"({unbilled['client_id'].nunique():,} clients)")
print(f"  aum in those unbilled months: {money(unbilled['aum'].sum())} "
      f"= {unbilled['aum'].sum() / s24['aum'].sum():.2%} of the summed 2024 aum")
print(f"  Where a fee row exists, max |aum_basis - aum|: {(billed['aum_basis'] - billed['aum']).abs().max():.2f}")
print(f"  Fee Yield recomputed on billed months only: "
      f"{f24['amount'].sum() * 12 * 10000 / billed['aum'].sum():.4f}  (= Effective Fee Rate)")
unbilled_status = client.set_index("client_id").loc[unbilled["client_id"].unique(), "is_active"]
print(f"  Unbilled clients by is_active: {unbilled_status.value_counts().to_dict()}")
print(f"  Unbilled months per client: "
      f"{unbilled.groupby('client_id').size().value_counts().sort_index().to_dict()}")
all_m = snap.merge(fees, left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"],
                   how="left", indicator=True)
print(f"  All years: snapshot months without a fee row: {(all_m['_merge'] == 'left_only').sum():,}")

# ------------------------------------------------------------------ (c)
print("=" * 70)
print(f"(c) Alpha at the last snapshot ({last_date.date()})")
ok = last[(last["is_return_suspect"] != 1) & last["active_alpha_ytd"].notna()]
sus = last[last["is_return_suspect"] == 1]
w_ex = (ok["aum"] * ok["active_alpha_ytd"]).sum() / ok["aum"].sum()
w_in = (last["aum"] * last["active_alpha_ytd"]).sum() / last["aum"].sum()
print(f"  AUM-weighted, suspects excluded (the measure): {w_ex:.4%}")
print(f"  Simple mean, same rows:                        {ok['active_alpha_ytd'].mean():.4%}")
print(f"  AUM-weighted, suspects INCLUDED:               {w_in:.4%}")
print(f"  Simple mean, suspects included:                {last['active_alpha_ytd'].mean():.4%}")
print(f"  Suspect rows: {len(sus)}, aum {money(sus['aum'].sum())}, "
      f"alpha min {sus['active_alpha_ytd'].min():.2%} / max {sus['active_alpha_ytd'].max():.2%}")
ytd = (s24[s24["is_return_suspect"] != 1]
       .groupby(s24["snapshot_date"].dt.month)["active_alpha_ytd"].mean())
print("  2024 mean active_alpha_ytd by month (non-suspect) - it builds up during the year:")
print("   ", {k: f"{v:.2%}" for k, v in ytd.items()})

# ------------------------------------------------------------------ (d)
print("=" * 70)
print("(d) 2024 by client tier: organic growth vs AUM growth")
tiers = client[["client_id", "client_tier"]]
t24 = txn[txn["txn_date"].dt.year == 2024].merge(tiers, on="client_id")
s_t = snap.merge(tiers, on="client_id")
for tier in sorted(tiers["client_tier"].unique()):
    g = t24[t24["client_tier"] == tier]
    dep = g.loc[g["txn_type"] == "Deposit", "amount"].sum()
    wd = g.loc[g["txn_type"] == "Withdrawal", "amount"].sum()
    st = s_t[s_t["client_tier"] == tier]
    end24 = st.loc[st["snapshot_date"] == "2024-12-01", "aum"].sum()
    end23 = st.loc[st["snapshot_date"] == "2023-12-01", "aum"].sum()
    print(f"  {tier:<6} net flows {money(dep - wd):>18}   AUM change {money(end24 - end23):>20}   "
          f"organic {(dep - wd) / end23:7.2%}   YoY {(end24 - end23) / end23:7.2%}   "
          f"non-flow share of growth {1 - (dep - wd) / (end24 - end23):6.1%}")
    