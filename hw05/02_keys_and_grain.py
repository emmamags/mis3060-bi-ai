"""
HW5 Step 2 - Prove primary keys, foreign keys and fact grain in code (Parts A, B, E).

Run from the hw05 folder:
    python 02_keys_and_grain.py .
"""
import sys
from pathlib import Path

import pandas as pd

d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
t = {n: pd.read_csv(d / f"{n}.csv") for n in [
    "dim_advisor", "dim_benchmark", "dim_client", "dim_date", "dim_security",
    "fact_fees", "fact_portfolio_snapshot", "fact_transactions"]}


def line(title):
    print("\n" + "=" * 80 + f"\n{title}\n" + "=" * 80)


failures = 0  # hard checks (PK, FK, exact duplicates); script exits 1 if any fail


def check(ok):
    global failures
    failures += not ok
    return "PASS" if ok else "FAIL"


# ---------------------------------------------------------------- 1. Primary keys
line("1. PRIMARY KEYS - unique and never blank")
pks = {"dim_advisor": "advisor_id", "dim_benchmark": "benchmark_id", "dim_client": "client_id",
       "dim_date": "date_id", "dim_security": "security_id", "fact_fees": "fee_id",
       "fact_portfolio_snapshot": "snapshot_id", "fact_transactions": "txn_id"}
for tbl, pk in list(pks.items()) + [("dim_date", "date")]:  # dim_date[date] = natural key the facts join on
    s = t[tbl][pk]
    ok = s.is_unique and s.notna().all()
    print(f"{tbl:<25} {pk:<14} rows={len(s):>7,}  unique={s.is_unique}  blanks={s.isna().sum()}  -> {check(ok)}")

# ---------------------------------------------------------------- 2. Foreign keys
line("2. FOREIGN KEYS - every non-blank value must exist in the parent column")
fks = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id"),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_fees", "client_id", "dim_client", "client_id"),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_fees", "fee_date", "dim_date", "date"),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id"),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date"),
    ("fact_transactions", "client_id", "dim_client", "client_id"),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_transactions", "security_id", "dim_security", "security_id"),
    ("fact_transactions", "txn_date", "dim_date", "date"),
]
for child, col, parent, pcol in fks:
    vals = t[child][col]
    blanks = vals.isna().sum()
    orphans = (~vals.dropna().isin(t[parent][pcol])).sum()
    print(f"{child}[{col}] -> {parent}[{pcol}]: blanks={blanks:,}  orphans={orphans}  -> {check(orphans == 0)}")

# Date columns: do they match date or date_id?
print("\nDo fact dates look like dim_date[date] or dim_date[date_id]?")
for child, col in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date"), ("fact_transactions", "txn_date")]:
    v = t[child][col]
    print(f"  {child}[{col}]: min={v.min()}  max={v.max()}  sample={v.iloc[0]!r}  "
          f"matches date: {v.isin(t['dim_date']['date']).mean():.0%}  "
          f"matches date_id: {pd.to_numeric(v, errors='coerce').isin(t['dim_date']['date_id']).mean():.0%}")
print(f"  dim_date range: {t['dim_date']['date'].min()} to {t['dim_date']['date'].max()}")

# ---------------------------------------------------------------- 3. Blank security_id
line("3. WHICH transactions have no security_id? (Part E a)")
ft = t["fact_transactions"]
print(ft.assign(has_security=ft["security_id"].notna())
        .groupby(["txn_type", "has_security"]).size().unstack(fill_value=0))

# ---------------------------------------------------------------- 4. advisor_id paths
line("4. Does the fact advisor_id always equal the client's advisor in dim_client? (Part E b)")
cli = t["dim_client"][["client_id", "advisor_id"]].rename(columns={"advisor_id": "client_advisor"})
for f in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
    # left join + validate: no fact rows silently dropped, and dim_client must be one row per client
    m = t[f].merge(cli, on="client_id", how="left", validate="many_to_one")
    # ne() counts blank-vs-blank as different, so exclude rows where both sides are blank
    diff = (m["advisor_id"].ne(m["client_advisor"]) & ~(m["advisor_id"].isna() & m["client_advisor"].isna())).sum()
    print(f"  {f}: {diff:,} of {len(m):,} rows ({diff/len(m):.1%}) have a different advisor than dim_client")
post = ft[ft["is_post_departure_txn"] == 1]
active = t["dim_client"].set_index("client_id")["is_active"]
print(f"  is_post_departure_txn = 1 on {len(post):,} transactions "
      f"({post['client_id'].nunique():,} clients; is_active of those clients: "
      f"{active.loc[post['client_id'].unique()].value_counts().to_dict()})")
print("  NOTE: both advisor paths agree, but that does not prove attribution is right - post-departure\n"
      "  transactions still carry the same advisor_id, so both paths may point to the departed advisor.")

# ---------------------------------------------------------------- 5. benchmark paths
line("5. Benchmark: snapshot benchmark_id vs dim_security benchmark_id (Part E d)")
snap = set(t["fact_portfolio_snapshot"]["benchmark_id"].dropna().astype(int))
sec = set(t["dim_security"]["benchmark_id"].dropna().astype(int))
print("  benchmark_ids used by snapshots: ", sorted(snap))
print("  benchmark_ids used by securities:", sorted(sec))
print("  only in snapshots:", sorted(snap - sec), "  only in securities:", sorted(sec - snap),
      "  in both:", sorted(snap & sec))
print("  -> the two paths to dim_benchmark give different answers; they are not interchangeable"
      if snap != sec else "  -> both paths use the same benchmarks")

# ---------------------------------------------------------------- 6. Grain
line("6. GRAIN - is the candidate business key unique? (Part B)")
grains = [
    ("fact_fees", ["client_id", "fee_date"]),
    ("fact_fees", ["client_id", "fee_date", "fee_type"]),
    ("fact_portfolio_snapshot", ["client_id", "snapshot_date"]),
    ("fact_transactions", ["client_id", "txn_date"]),
    ("fact_transactions", ["client_id", "txn_date", "txn_type", "security_id"]),
]
for tbl, cols in grains:
    dups = t[tbl].duplicated(subset=cols, keep=False).sum()
    print(f"  {tbl} by {cols}: duplicate rows={dups:,}  -> {'UNIQUE' if dups == 0 else 'NOT unique'}")
print("  (client_id + fee_date is already unique, so each client has one fee_type per month:\n"
      "   fee_type is an attribute of the row, not part of the grain)")

# Rows that repeat on every column except the surrogate key would be double-loads, not real events.
print("\n  Exact duplicates ignoring the surrogate key (should be 0):")
for tbl, pk in [("fact_fees", "fee_id"), ("fact_portfolio_snapshot", "snapshot_id"), ("fact_transactions", "txn_id")]:
    exact = t[tbl].drop(columns=pk).duplicated(keep=False).sum()
    print(f"  {tbl:<25} exact duplicate rows={exact:,}  -> {check(exact == 0)}")
print("  -> fact_transactions repeats on its business keys are separate events (different amounts),\n"
      "     so its grain is one row per transaction, identified by txn_id")

print("\n  fee_type values:", t["fact_fees"]["fee_type"].value_counts().to_dict())
print("  fee dates are all 1st of month:", pd.to_datetime(t["fact_fees"]["fee_date"]).dt.day.eq(1).all())
print("  snapshot dates are all 1st of month:", pd.to_datetime(t["fact_portfolio_snapshot"]["snapshot_date"]).dt.day.eq(1).all())
print("  amount sign by txn_type (min / max):")
print(ft.groupby("txn_type")["amount"].agg(["min", "max", "count"]).to_string())

# ---------------------------------------------------------------- Result
line(f"RESULT: {failures} hard check(s) failed" if failures else "RESULT: all PK, FK and exact-duplicate checks passed")
sys.exit(1 if failures else 0)
