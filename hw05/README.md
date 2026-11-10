# HW5 — Wildcat Capital Star Schema in Power BI

## Structure
| File | Contents |
|---|---|
| `star_design.md` | Parts A (keys), B (grain), C (measures), E (relationships and design) and F (reflection) |
| `02_keys_and_grain.py` | Python script that proves the keys, foreign keys and grain in code |
| `powerbi/hw05.pbix` | Power BI model (Part D), about 21 MB |
| `powerbi/model_view.png` | Model view screenshot: 8 tables, 13 relationships (12 active, 1 inactive) |
| `*.csv` | The eight Wildcat Capital Clean tables used for the model |

## How to run
From the `hw05` folder in VS Code:

    python 02_keys_and_grain.py .

The script checks that:
- every primary key (and `dim_date[date]`) is unique and never blank (Part A)
- every foreign key value exists in the table it points to, with zero orphans (Part A)
- the fact dates match `dim_date[date]`, not `date_id` (Parts A and E c)
- which transaction types have a blank `security_id` (Part E a)
- each fact table's grain is unique, with no exact duplicate rows (Part B)

It prints a RESULT line and exits with code 1 if any key or duplicate check fails.

## Power BI model checks
- Row counts reconcile with the handout for all 8 tables (count cards on the report page).
- One blank ticker row appears for `fact_transactions` amount; these are the Deposit, Withdrawal and Advisory Fee rows with no security, which is expected.
- An advisor slicer filters all three fact tables.
- While building the row-count cards, a leftover selection on the advisor card filtered every fact table to about 4% of its rows; deleting and rebuilding that card fixed it.

## Data note
`dim_client[zip_code]` is stored as Text in Power BI, but some zip codes already lost their leading zero in the source CSV (e.g. `3897`).

## Claude Code findings
Claude Code reviewed `02_keys_and_grain.py` and re-ran it. All 8 primary key checks, all 13 foreign key checks and the grain conclusions were confirmed correct; no bug changed any result. Improvements it suggested (items 1–5 applied, script re-run, all checks pass):
1. **Transaction duplicates explained:** the 1,238 rows sharing client, date, type and security are separate events, not double-loaded data (0 exact duplicates ignoring the ID in all three fact tables), so the grain is one row per transaction.
2. **Advisor check is weaker than it looks:** fact and client advisors agree 100%, but 2,410 transactions (131 clients, all inactive) are flagged `is_post_departure_txn`, so agreement does not prove the advisor is correct. Part E(b) was reworded. The join now keeps every fact row and validates one row per client.
3. **Benchmark finding stated:** benchmark 8 appears only in snapshots, 2, 4, 5 and 7 only in securities, and 1 and 3 in both, so the two routes to `dim_benchmark` mean different things (supports Part E d).
4. **Script now fails loudly:** key and duplicate checks feed a failure counter, and the script exits with code 1 if any fail.
5. **`dim_date[date]` checked like the other keys:** uniqueness, blanks and PASS/FAIL.
6. Noted, no code change: adding `fee_type` to the fee grain test cannot change the result; it shows `fee_type` describes a row and is not part of the grain.
7. Noted, done in Power BI: `security_id` reads as decimal because of the blanks; it was set to Whole Number in Power Query.