# HW6 — DAX Measure Library: AUM & Performance

## Structure
| File | Contents |
|---|---|
| `powerbi/hw06.pbix` | Posted model + `_Measures` table (16 measures) + **Measures** report page |
| `powerbi/measures.md` | Part A: DAX, additivity pattern and meaning for each measure; Part C design answers |
| `scripts/01_reconcile_measures.py` | Part B: recomputes every measure in pandas and compares with Power BI |
| `scripts/02_design_questions.py` | Part C: pandas evidence for questions (a)–(d) |
| `reports/powerbi_values.csv` | Power BI values exported from DAX query view (`measure, slice, value`, 90 rows) |
| `reports/measure_reconciliation.csv` | Part B output: `measure, slice, powerbi_value, pandas_value, abs_diff, match` |
| `claude/model_metadata.md` | INFO.VIEW columns, relationships and measures |
| `claude/dax_session.md` | Prompt and Claude's full response for `AUM-Weighted Alpha` |
| `claude/verification.md` | How I tested and verified Claude's measure |

## How to run
From the `hw06` folder:

    python scripts/01_reconcile_measures.py
    python scripts/02_design_questions.py

Both scripts read the eight Wildcat Capital Clean CSVs from the `hw05` folder next to `hw06` (or from a folder passed as the first argument).

## Part B — Reconciliation
**90 rows, 90 match, 0 mismatches**, on the first run. Coverage: every measure at the grand total; measures 0, 1, 4, 6–10 by year; measures 1, 3, 4, 7–11 by client tier for 2024; measure 5 for December 2024. `AUM (naive SUM)` matches its pandas twin, which shows both tools make the same mistake when a balance is summed across months. Tolerance: 0.01 for currency and counts, 0.0001 for ratios, exact match for `Alpha Signal` text. The largest difference on any row was $0.0002 (on the $566bn naive SUM).

## Notes on the starting model
- **Power BI version:** Apporto's Power BI (July 2026) could not open the posted `Wildcat_Star_Model.pbix`, and installing an update was blocked there, so I worked in Power BI Desktop on my own laptop (newer version).
- **Date table:** `dim_date` was not marked as a date table in the posted file; I marked it on `date` before building time-intelligence measures.
- **Relationships:** the posted model has 12 relationships (11 fact → dimension plus `dim_security → dim_benchmark`), not the 11 stated in the guide. I left it unchanged.

## Claude Code findings
Claude Code reviewed both scripts, re-ran them (90/90 match, exit code 0) and confirmed the pandas side recomputes every measure independently and matches the DAX logic (last snapshot, time shifts, tier filter, weighting, tolerances). It found no wrong numbers, but three bugs that the clean data happens to hide, plus some unchecked assumptions.

**Bugs (fixed):**
1. **One-sided rows could count as matches** (`01`): a row present only in pandas, blank on both sides, returned `match = True`. It now fails if the row isn't on both sides.
2. **Alpha "(the measure)" in `02`(c)** didn't drop blank `active_alpha_ytd` values, unlike the DAX measure and script `01`. Added the `notna()` filter.
3. **Prior-month window** (`01`) could miss the last days of a longer previous month (e.g. Feb → Jan 30–31). The shift now runs to the end of the shifted month, like `DATEADD`.

**Checks added:**
- `validate="one_to_one"` on the fee/snapshot merge in `02`(b), plus a count of fee rows with no snapshot (0), which backs up the claim that the whole fee-yield gap comes from unbilled months.
- An assert that there is only one snapshot per client per date, which `02`(a) relies on.
- `DATE_MIN` / `DATE_MAX` are now read from `dim_date.csv` instead of hardcoded.

After the fixes, both scripts were re-run: still **90/90 match**, and every Part C number is unchanged.

**Noted, not changed:**
- `Fee Yield (bps)` uses the 0.0001 ratio tolerance, which is stricter than needed for basis points. I kept it on purpose; the actual gaps are about 1e-14.
- Organic Growth Rate on the Total slice divides five years of flows by one year's balance. pandas matches DAX, but I don't read it as a business figure (see Part C(d), which uses the by-tier 2024 values).
- Coverage could be extended (Total Fees, Net Flows and Ending Clients by year or tier). The tier filter on fees and transactions is already tested through Fee Yield and Organic Growth.
- Hardcoded 2024/2023 dates in `02`(d) and possible `KeyError`s on orphan client IDs: no orphans exist (verified in HW5), so I left these.