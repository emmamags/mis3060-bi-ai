# HW7 — Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

## Structure
| Path | Contents |
|---|---|
| `design_plan.md` | Part A: audience and question, wireframes, visual choices, interaction plan, prototypes, formatting measure |
| `design/page1_wireframe.png`, `design/page2_wireframe.png` | Hand-drawn wireframes |
| `design/prototypes/` | Claude's three prototype charts for the flows-vs-market split |
| `scripts/00_make_extract.py` | Builds `data/growth_extract.csv` (75 rows: year × tier × region) from the CSVs with pandas |
| `data/growth_extract.csv`, `data/README.md` | The extract and its data dictionary (balances vs. flows, caveats) |
| `dashboard/hw07.pbix` | Power BI report: Page 1 Growth Drivers, Page 2 Segment Detail (drill-through) |
| `dashboard/page1.png`, `dashboard/page2.png` | Screenshots (Page 2 after drilling through on Retail) |
| `scripts/01_reconcile_kpis.py` | Part D: reconciles 2024 KPIs with pandas and runs the extract check |
| `reports/powerbi_values.csv`, `reports/kpi_reconciliation.csv` | Power BI values from DAX query view, and the reconciliation (28/28 match) |
| `reports/powerbi_values_TEMPLATE.csv` | Blank template used to fill in `powerbi_values.csv` |
| `claude/design_critique.md`, `claude/before.png`, `claude/after.png` | Part E: Claude's critique, my decisions, before/after |
| `claude/powerbi_build_guide.md` | Claude's working notes for building the report (DAX and steps) |
| `executive_summary.md` | Part F: executive summary and audit table |

## How to run
From the `hw07` folder (with the `.venv` activated):

    python scripts/00_make_extract.py
    python scripts/01_reconcile_kpis.py

Both scripts read the Wildcat Capital CSVs from the `hw05` folder next to `hw07` (or from a folder passed as the first argument).

## Notes on the starting model (ICE12)
- I checked the existing measures against my HW6 versions. `Ending AUM`, `Net Flows` (via `Deposit` and `Withdraws`) and `Total Fees` matched.
- ICE12's `AUM-Weighted Alpha` averaged every month and included suspect rows. I renamed it `AUM-Weighted Alpha (ICE12)` and added the HW6 version (last snapshot only, `is_return_suspect` and blank alphas excluded), which reconciles with pandas.
- Added the missing HW6 measures (Ending AUM LY, AUM YoY %, Ending Clients, Avg AUM per Client, Fee Yield (bps), Organic Growth Rate, Alpha Signal, Top 10 Client Share) and marked `dim_date` as the date table.
- `Market Change` and `AUM Change` return blank when there is no prior year (2020), matching the extract. The assignment's formula alone gave a 2020 Market Change of $8.08bn, because a blank Ending AUM LY is treated as 0.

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
Claude Code read the script alongside the HW6 script, `00_make_extract.py`, the outputs and the hw05 CSVs, and ran its own read-only pandas checks. **It found no bug that gives a wrong answer for 2024.** It confirmed that the 0.05 extract tolerance is justified, that Net Flows uses only Deposits and Withdrawals, that the `is_return_suspect` filter works, and that region comes from the fact table's `advisor_id` as in the model. The weak spots were in what the extract check *didn't* check.

**Fixed:**
1. **The extract check could print PASS without checking anything.** It looped over groups found in the extract, so missing 2024 rows or a missing tier or region would be silently skipped. It now loops over every expected tier and region, checks that there are 15 rows for 2024, and reports a missing slice as MISMATCH.
2. **An unknown tier or region name would crash** (`.iloc[0]` IndexError) instead of reporting a mismatch. Lookups now return NaN, which is reported as MISMATCH.
3. **Missing checks added:** the firm totals (all 15 rows summed against `Firm (2024)`), the balance columns `ending_aum` and `ending_aum_ly` (an equal error in both would cancel out inside `market_change`), and Retail `ending_aum` against the Page 2 Ending AUM.
4. **Duplicate rows in `powerbi_values.csv`** are now reported as a warning.
5. The script prints a note when the extract check passes but reconciliation rows failed, since the extract is compared with pandas, not Power BI.

After the fixes: still **28/28 match**, and the extract check covers 21 comparisons, all OK.

**Noted, not changed:**
- **Avg AUM per Client was exported rounded to cents** (382677.55). The DAX query grid applied the measure's display format, unlike the ratios, which I exported with `FORMAT`. It passes because the gap (about $0.005) is under the 0.01 currency tolerance.
- **Blank vs 0 edge cases:** pandas returns 0 for a slice with no transactions where DAX returns BLANK, and Claude Code thought DAX would turn a blank LY into a number. I had already changed `Market Change` to return BLANK when there is no prior year, so the two sides agree. Neither case occurs in 2024.
- **Fee Yield** assumes 12 snapshot months (true for 2024; same as HW6), and its 0.0001 tolerance is strict for basis points (kept from HW6; actual gap about 5e-13).
- `float()` would fail on formatted values like `$1,234.56`, but the values come unformatted from DAX query view. Passing a different data folder doesn't rebuild the extract; run `00_make_extract.py` with the same folder first.

## Part D1–D2 — Reconciliation
Power BI values were read in **DAX query view** (four `EVALUATE` queries for 2024: firm cards, split by tier, split by region, Page 2 cards for Retail). Ratios were wrapped in `FORMAT(…, "0.000000000000")` because the results grid rounds them to the measure's display format. Claude transcribed the values from my query-result screenshots into `reports/powerbi_values.csv`, and I checked them against the screenshots.

`python scripts/01_reconcile_kpis.py` → **28 rows compared, 28 match, 0 mismatches** (`reports/kpi_reconciliation.csv`). Coverage, all for 2024:
- Page 1 cards at firm level: Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change, Organic Growth Rate
- Net Flows and Market Change for each tier (3) and each region (5)
- Page 2 cards for **Retail**: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal

Tolerance (same as Assignment 6): 0.01 for currency and counts, 0.0001 for ratios, exact match for `Alpha Signal`.

## Part D3 — Extract check
The script checks that `data/growth_extract.csv` has all 15 rows for 2024, then sums them to tier, to region and to the firm, and compares the sums with the reconciled rows. **PASS: all 21 comparisons match, difference $0.00:**
- Net Flows and Market Change for each of the 3 tiers and 5 regions (16)
- Firm Ending AUM, Ending AUM LY, Net Flows and Market Change (4)
- Retail Ending AUM against the Page 2 card (1)

## Part D4 — Filter audit

**Report level (all pages):** none.

**Page 1 — Growth Drivers**
| Filter / interaction | Where | Effect | Changes a number silently? |
|---|---|---|---|
| Year slicer, single select, 2024 | Slicer (visible) | Sets the year for every visual | No: visible on the page and named in the waterfall title |
| Year slicer visual filter: `year` excludes (Blank) | Visual-level filter on the slicer | Hides a blank tile from dates with no match in `dim_date` | No: only removes a meaningless tile; no measure is filtered |
| Region slicer, nothing selected (= all) | Slicer (visible) | Filters every visual when a region is picked | No: visible on the page |
| Page-level filters | — | None | — |
| Edited interaction: tier bar → 4 KPI cards = **None** | Edit interactions | Clicking a tier does not change the cards | No: cards stay firm totals for the slicer selection, as stated in the design plan |
| Edited interaction: region bar → 4 KPI cards = **None** | Edit interactions | Same as above | No |
| Tier bar ↔ region bar ↔ waterfall = **Filter** | Edit interactions | Clicking a bar filters the other charts | No: the selection is highlighted on the clicked chart |

**Page 2 — Segment Detail**
| Filter / interaction | Where | Effect | Changes a number silently? |
|---|---|---|---|
| Drill-through: `dim_client[client_tier]` (e.g. Retail), **Keep all filters = On** | Page-level (drill-through) | Shows one tier; year and region carry over from Page 1 | No: named in the dynamic subtitle ("Retail clients · 2024") |
| Top N = 10 by Ending AUM on `client_id` | Visual-level filter on the table | Table shows the 10 largest clients only | No: the table title says "Top 10 clients by Ending AUM"; no other visual is affected |
| Edited interactions | — | None (defaults) | — |
