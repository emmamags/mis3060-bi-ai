## Part A — Keys

| Table | Type | Primary key | Foreign keys (column → table[column]) |
|---|---|---|---|
| dim_advisor | Dimension | `advisor_id` | No. Only its own `advisor_id` |
| dim_benchmark | Dimension | `benchmark_id` | No. Only its own `benchmark_id` |
| dim_client | Dimension | `client_id` | `advisor_id` → dim_advisor[advisor_id] |
| dim_date | Dimension | `date_id` | No. Only its own `date_id` |
| dim_security | Dimension | `security_id` | `benchmark_id` → dim_benchmark[benchmark_id] |
| fact_fees | Fact | `fee_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`fee_date` → dim_date[date] |
| fact_portfolio_snapshot | Fact | `snapshot_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`benchmark_id` → dim_benchmark[benchmark_id]<br>`snapshot_date` → dim_date[date] |
| fact_transactions | Fact | `txn_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`security_id` → dim_security[security_id]<br>`txn_date` → dim_date[date] |

**Key that can be blank:** `fact_transactions[security_id]` is blank on 101,528 rows, which are exactly the Deposit, Withdrawal and Advisory Fee transactions. Cash movements and fee debits involve no security, so a blank is correct and is not an orphan.

**Date keys:** the fact date columns hold calendar dates (e.g. 2020-01-01), so they match `dim_date[date]`, not `dim_date[date_id]` (a number from 1 to 1,827).

**Evidence:** `02_keys_and_grain.py` confirms all 8 primary keys are unique and non-blank, and all 13 foreign keys have zero orphans.
## Part B — Grain

- **fact_fees:** One row represents one fee charged to one client in one month (dated the 1st of the month).
- **fact_portfolio_snapshot:** One row represents one client's account snapshot (AUM, returns, cash) at the start of one month.
- **fact_transactions:** One row represents one individual transaction (buy, sell, dividend, deposit, withdrawal or advisory fee) by one client on one day; a client can have several on the same day, so only `txn_id` identifies a row.

**Evidence:** `02_keys_and_grain.py` shows `client_id + fee_date` and `client_id + snapshot_date` have no duplicates, while `fact_transactions` has duplicates even on client + date + type + security, so its grain is the single transaction.

## Part C — Measures

### Fact measures

| Table | Column | Type | What that means |
|---|---|---|---|
| fact_fees | `amount` | Additive | Fee dollars can be summed across clients, advisors and months to get total fees collected. |
| fact_fees | `aum_basis` | Semi-additive | The balance the fee was charged on; it can be summed across clients for one month (firm-wide billable AUM) but not across months, which would count the same money repeatedly. |
| fact_fees | `bps_charged` | Non-additive | A rate in basis points; summing rates is meaningless, so report an average weighted by `aum_basis` (total `amount` ÷ total `aum_basis`). |
| fact_portfolio_snapshot | `aum` | Semi-additive | A month-start balance; sum across clients within one month, but across months take the latest (or average) balance, never the sum. |
| fact_portfolio_snapshot | `return_ytd` | Non-additive | A cumulative year-to-date percentage; it cannot be summed across clients or months; average it weighted by `aum`, or take the latest month. |
| fact_portfolio_snapshot | `benchmark_return_ytd` | Non-additive | The benchmark's YTD percentage; never summed, only compared or averaged. |
| fact_portfolio_snapshot | `active_alpha_ytd` | Non-additive | Return minus benchmark return (a percentage difference); never summed, only averaged (AUM-weighted). |
| fact_portfolio_snapshot | `cash_pct` | Non-additive | A share of the portfolio held in cash; average it weighted by `aum`, never sum it. |
| fact_transactions | `amount` | Additive (within a `txn_type`) | Dollar amounts can be summed across clients and dates, but every amount is positive, so deposits, withdrawals, buys and fees must be filtered or signed by `txn_type` before totalling; a sum across all types is meaningless. |
| fact_transactions | `shares` | Semi-additive | Shares can be summed across clients and dates for one security, but not across different securities (100 shares of one stock + 100 of another means nothing); buys and sells must also be netted by `txn_type`. |
| fact_transactions | `price` | Non-additive | A per-share price; never summed; average it weighted by `shares` (total amount ÷ total shares). |

### Numeric columns that are not measures

| Table | Columns | Why |
|---|---|---|
| fact_fees | `fee_id`, `client_id`, `advisor_id` | Keys (identifiers) |
| fact_portfolio_snapshot | `snapshot_id`, `client_id`, `advisor_id`, `benchmark_id` | Keys |
| fact_portfolio_snapshot | `year`, `month` | Date parts (they repeat `snapshot_date`) |
| fact_portfolio_snapshot | `is_return_suspect` | 0/1 flag for filtering (it can be counted, but is not a business amount) |
| fact_transactions | `txn_id`, `client_id`, `advisor_id`, `security_id` | Keys |
| fact_transactions | `is_post_departure_txn` | 0/1 flag for filtering |

### Numeric dimension attributes that should never be summed

| Table | Columns | Why |
|---|---|---|
| dim_advisor | `years_experience`, `aum_target_mm` | Describe one advisor; summing through a fact repeats them once per fact row |
| dim_client | `age`, `zip_code`, `initial_aum` | Age is averaged, not summed; zip code is a label stored as a number; `initial_aum` is a one-time starting balance that would be counted once per fact row |
| dim_date | `date_id`, `year`, `quarter`, `month`, `week_of_year`, `is_month_end`, `is_quarter_end`, `is_year_end`, `is_trading_day` | Calendar labels and flags used to group and filter |
| dim_security | `expense_ratio_bps` | A fund's cost rate; average it, never sum it |
| dim_benchmark | `benchmark_id` | Key only |
## Part E — Relationships and design

### Relationships in the model

| # | From (many) | To (one) | Active? |
|---|---|---|---|
| 1 | fact_fees[client_id] | dim_client[client_id] | Yes |
| 2 | fact_fees[advisor_id] | dim_advisor[advisor_id] | Yes |
| 3 | fact_fees[fee_date] | dim_date[date] | Yes |
| 4 | fact_portfolio_snapshot[client_id] | dim_client[client_id] | Yes |
| 5 | fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | Yes |
| 6 | fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | Yes |
| 7 | fact_portfolio_snapshot[snapshot_date] | dim_date[date] | Yes |
| 8 | fact_transactions[client_id] | dim_client[client_id] | Yes |
| 9 | fact_transactions[advisor_id] | dim_advisor[advisor_id] | Yes |
| 10 | fact_transactions[security_id] | dim_security[security_id] | Yes |
| 11 | fact_transactions[txn_date] | dim_date[date] | Yes |
| 12 | dim_security[benchmark_id] | dim_benchmark[benchmark_id] | Yes |
| 13 | dim_client[advisor_id] | dim_advisor[advisor_id] | **No (inactive)** |

All relationships are many-to-one with single cross-filter direction (the dimension filters the fact). `dim_date` is marked as the date table on `date`. **Conformed dimensions:** `dim_client`, `dim_advisor` and `dim_date` are shared by all three fact tables, so one slicer on any of them filters fees, snapshots and transactions together.

### (a) Why do some transactions have no `security_id`?
101,528 transactions have a blank `security_id`, and they are exactly the Deposit, Withdrawal and Advisory Fee rows (Buy, Sell and Dividend always have one). These are cash movements and fee debits, which do not involve any stock or ETF, so there is no security to record; `shares` and `price` are blank on the same rows. This is not a defect: the blank is the correct value, and `02_keys_and_grain.py` shows zero orphan `security_id`s. In Power BI these rows appear as one blank ticker row, which is expected.

### (b) Which `advisor_id` relationship did I keep active, and why?
I kept the three direct fact → `dim_advisor` relationships active and made `dim_client` → `dim_advisor` inactive. Power BI allows only one active path between two tables, and with both active it reported an ambiguous path (e.g. `fact_fees → dim_client → dim_advisor` and `fact_fees → dim_advisor`). The direct path is better because each fact row carries its own `advisor_id`, so one advisor slicer filters all three facts directly. In this data both paths give the same advisor on 100% of rows, so the choice changes no totals. That does not prove the attribution is right, though: 2,410 transactions are flagged `is_post_departure_txn = 1` (all for inactive clients), and on those rows both paths still point to the advisor who had already left.

### (c) Which date column did I join on, and why?
I joined `fee_date`, `snapshot_date` and `txn_date` to `dim_date[date]`, not `dim_date[date_id]`. The fact tables store calendar dates (e.g. 2020-01-01), while `date_id` is a running number from 1 to 1,827, so joining to `date_id` would match nothing. My check showed 100% of fact dates match `dim_date[date]` and 0% match `date_id`. `date` is also unique, which is why it can be the one side of the relationship and the column used to mark the date table.

### (d) Star or snowflake?
Two relationships connect one dimension to another: `dim_client → dim_advisor` and `dim_security → dim_benchmark`, which makes those parts a snowflake. I kept `dim_security → dim_benchmark` active because it is the only way to see a traded security's benchmark, and it creates no ambiguous path. I kept `dim_client → dim_advisor` but inactive, because the facts already reach advisors directly (see b). So the model is a star with one active snowflake branch. One caution: `dim_benchmark` plays two roles. For snapshots it is the client portfolio's benchmark (only benchmarks 1, 3 and 8 are used), while for securities it is each security's benchmark, so a benchmark slicer means different things for the two facts.

## Part F — Reflection

### Question 1 — fact_transactions

**Business question:** Which 10 securities had the most dollars bought by clients in 2024?

**Single visual, no DAX?** Yes.

**Why:** A bar chart with `dim_security[ticker]` on the axis and Sum of `fact_transactions[amount]`, with visual filters `txn_type = Buy`, `dim_date[year] = 2024` and Top N = 10 by amount. Filtering to one `txn_type` makes `amount` safely additive, and `fact_transactions` joins directly to both `dim_security` and `dim_date`. Filters are point-and-click, so no DAX is needed.

### Question 2 — fact_fees

**Business question:** How much fee revenue came from each client tier (Retail, HNW, etc.), using the tier the client was in when the fee was charged?

**Single visual, no DAX?** No, not correctly.

**Why not:** A matrix of Sum of `fact_fees[amount]` by `dim_client[client_tier]` is easy to build, but `dim_client` stores only each client's *current* tier. If a client moved from Retail to HNW in 2023, all their fees since 2020 would be counted as HNW. The model has no history of tier changes, so no visual or DAX measure can recover it.

**Schema fix:** Keep tier history, either by making `dim_client` a Type 2 slowly changing dimension (a new row with valid-from / valid-to dates whenever the tier changes) or by recording `client_tier` on each `fact_fees` row at the time of the charge.

### Question 3 — fact_portfolio_snapshot

**Business question:** Which advisors are on track to reach their AUM target?

**Single visual, no DAX?** No.

**Why not:** It compares each advisor's *current* total AUM with `dim_advisor[aum_target_mm]`. `aum` is semi-additive, so without a filter Power BI sums all 60 monthly balances and overstates AUM about sixty-fold; getting the latest month per advisor needs a DAX measure. The target is also stored in millions while `aum` is in dollars, so the two cannot be compared directly.

**Schema fix:** Add an `is_latest_snapshot` flag to `fact_portfolio_snapshot` (1 on each client's most recent month), so a visual can filter to current AUM, and store the target in the same units as `aum` (dollars).

### Overall assessment

The model answers additive questions well: fee or transaction dollars can be sliced by client, advisor, security or date in one visual, and the conformed dimensions let one slicer filter all three facts. Its limits are balances (AUM needs a latest-period filter or DAX), signed and rate measures, and history, because `dim_client` only keeps current attributes.