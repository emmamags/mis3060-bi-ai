# HW7 — Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

## Structure
*(to finish in Step 11)*

## How to run
From the `hw07` folder (with the `.venv` activated):

    python scripts/00_make_extract.py
    python scripts/01_reconcile_kpis.py

Both scripts read the Wildcat Capital CSVs from the `hw05` folder next to `hw07` (or from a folder passed as the first argument).

## Claude Code findings

### `scripts/00_make_extract.py`
Claude Code ran the script and confirmed it works. It wrote 75 rows. Ending AUM for every year and total net flows match HW6 `measure_reconciliation.csv`. `market_change = ending_aum − ending_aum_ly − net_flows` holds on every row, and the 2020 blanks are correct. It confirmed that region is joined through the fact table's `advisor_id`, as in the Power BI model, and that every slice ends on a December snapshot.

**Risks in the results (documented, not changed):** the extract must match the Power BI `Market Change` measure, so I kept the assignment's definition and documented these effects in `data/README.md`.
- **New clients' opening balances fall into Market Change** (the largest effect). Clients join without a Deposit transaction: 310 clients in 2021 ($1.06bn) and 343 in 2022 ($1.13bn). My earlier caveat only covered clients who left; I added this one. I checked 2024: **no clients joined or left between Dec 2023 and Dec 2024**, so the 2024 split, which is what the dashboard shows, is not affected.
- Departed clients: 175 clients ($400M) left during 2023, which shows as a 2023 market loss. This was already noted.
- **Snapshot timing:** the "December" snapshot is dated 1 December, not year-end, so December flows count this year but show up in next year's balance. I corrected the wording in `data/README.md` and the script docstring.
- Post-departure flows and Advisory Fee transactions sit in Market Change. These are small and noted.

**Code changes I made:**
1. Added an assert that every year × tier × region has an `ending_aum`, so a missing slice now fails instead of leaving a blank.
2. Added asserts that the snapshot years are consecutive (the prior-year lookup relies on `year + 1`) and that no transaction falls in a year without snapshots (it would otherwise be dropped silently).
3. Added an assert that each client keeps one advisor, which backs up the "one region per client" claim in `data/README.md`.
4. Replaced the `globals()` loop with a plain `attach()` function.

**Noted, not changed:** `DataFrame.map` needs pandas ≥ 2.1, and the course `.venv` meets that. The grid comes from the dimension tables, but the new `ending_aum` assert catches any empty slice.

After the changes, I re-ran the script: the output is unchanged (2024 Ending AUM $12,729,572,078.86, Market Change $2,007,087,286.60).

### `scripts/01_reconcile_kpis.py`
*(Step 8)*

## Part D3 — Extract check
*(Step 8)*

## Part D4 — Filter audit
*(Step 8)*
