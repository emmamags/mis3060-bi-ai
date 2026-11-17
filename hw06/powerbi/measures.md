# HW6 — Measure Library

All measures live in the `_Measures` table.

**Additivity patterns used:**
- **SUM**: additive values that can be summed across any dimension (fees, flows).
- **Last balance**: semi-additive balances taken at the last snapshot date in the filter (`LASTNONBLANK`), never summed across months.
- **Recompute-and-weight**: non-additive rates and ratios rebuilt from additive parts or weighted by `aum`, never summed or simply averaged.

---

## Part A — Measures

### Base: `Total Fees`
```DAX
Total Fees = SUM ( fact_fees[amount] )
```
- **Pattern:** SUM
- **Format:** Currency
- **Meaning:** Total advisory fees charged in the period; the firm's fee revenue.

### Base: `Net Flows`
```DAX
Net Flows =
CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
    - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
- **Pattern:** SUM (with direction applied by `txn_type`, because every `amount` is stored as positive)
- **Format:** Currency
- **Meaning:** New money clients brought in minus money they took out; net new assets.

### 0. `AUM (naive SUM)` — WRONG, kept only to show the trap
```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- **Pattern:** SUM applied to a balance (incorrect)
- **Format:** Currency
- **Meaning:** Adds every client's balance across every month ($566.68bn vs the true $12.73bn at the grand total). It is not a real amount of money and must never appear on a report.

### 1. `Ending AUM`
```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
- **Pattern:** Last balance
- **Format:** Currency
- **Meaning:** How much money Wildcat manages at the last snapshot in the selected period.

### 2. `Ending Clients`
```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
- **Pattern:** Last balance (a count at the last snapshot)
- **Format:** Whole number
- **Meaning:** How many clients Wildcat serves at the last snapshot in the period.

### 3. `Avg AUM per Client`
```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- **Pattern:** Recompute-and-weight (ratio of two last-balance measures)
- **Format:** Currency
- **Meaning:** The average account size at the last snapshot; shows whether the firm serves larger or smaller clients over time.

### 4. `Ending AUM LY` and `AUM YoY %`
```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- **Pattern:** Last balance, shifted one year; then recompute (growth ratio)
- **Format:** Currency; Percentage
- **Meaning:** The balance a year earlier, and how much total AUM grew from markets and new money combined.

### 5. `Ending AUM PM` and `AUM MoM %`
```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- **Pattern:** Last balance, shifted one month; then recompute (growth ratio)
- **Format:** Currency; Percentage
- **Meaning:** The balance a month earlier, and the month-over-month change in AUM (e.g. +4.25% in December 2024).

### 6. `Avg Monthly AUM`
```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
- **Pattern:** Recompute (total balance ÷ number of months)
- **Format:** Currency
- **Meaning:** The average balance the firm managed during the period, a fairer base than the ending balance for comparing against revenue earned all year.

### 7. `Fee Yield (bps)`
```DAX
Fee Yield (bps) =
DIVIDE (
    [Total Fees] * 12 * 10000,
    SUM ( fact_portfolio_snapshot[aum] )
)
```
- **Pattern:** Recompute-and-weight (additive fees ÷ AUM summed over the same months; combines two fact tables)
- **Format:** Decimal, 2 places (basis points)
- **Meaning:** Annual fees earned per dollar managed, about 43 bps; the firm's effective pricing.

### 8. `Organic Growth Rate`
```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- **Pattern:** Recompute (additive flows ÷ prior-year last balance)
- **Format:** Percentage
- **Meaning:** Growth from new client money only, excluding market gains, relative to last year's ending balance.

### 9. `AUM-Weighted Alpha` (Claude-assisted, Part D)
```DAX
AUM-Weighted Alpha =
VAR LastSnapDate =
    LASTNONBLANK (
        dim_date[Date],
        CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) )
    )
VAR ReliableRows =
    CALCULATETABLE (
        FILTER (
            fact_portfolio_snapshot,
            NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
        ),
        LastSnapDate,
        KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 )
    )
VAR WeightedAlpha =
    SUMX (
        ReliableRows,
        fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
    )
VAR WeightAUM =
    SUMX ( ReliableRows, fact_portfolio_snapshot[aum] )
RETURN
    DIVIDE ( WeightedAlpha, WeightAUM )
```
- **Pattern:** Recompute-and-weight (alpha weighted by `aum`, at the last snapshot only, suspect rows excluded)
- **Format:** Percentage
- **Meaning:** How much clients beat or trailed their benchmarks this year, counting each client by the size of their account.

### 10. `Alpha Signal`
```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( a ), BLANK (),
        a >= 0.02, "Outperforming",
        a <= -0.02, "Lagging",
        "In line"
    )
```
- **Pattern:** Label built on a recompute-and-weight measure
- **Format:** Text
- **Meaning:** A quick flag for whether a group of clients is beating its benchmarks by at least 2%, trailing by 2% or more, or in line.

### 11. `Top 10 Client Share`
```DAX
Top 10 Client Share =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
VAR TopClients =
    TOPN (
        10,
        VALUES ( dim_client[client_id] ),
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap ),
        DESC
    )
RETURN
    DIVIDE (
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap, TopClients ),
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnap )
    )
```
- **Pattern:** Recompute (share of the last balance)
- **Format:** Percentage
- **Meaning:** How concentrated the business is in its 10 largest clients within the current filter (6.16% firm-wide); a risk measure for losing a big account.
---

## Part B — Reconciliation
### See `README.md` and `reports/measure_reconciliation.csv`: all 90 rows match pan
das.
---

## Part C — Design questions

### (a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`
With no filters, `Ending AUM` = **$12,729,572,078.86** and the SUMX version = **$13,149,297,713.80**, a difference of **$419,725,634.94**. Power BI (DAX query view) and pandas (`scripts/02_design_questions.py`) return the same two values.

`Ending AUM` takes the balance on the firm's last snapshot date (1 Dec 2024). SUMX instead evaluates `[Ending AUM]` once per client, so each client's `LASTNONBLANK` finds **that client's own** last snapshot. For 175 clients (all `is_active = False`), the last snapshot is in 2022 or 2023 because they left the firm. SUMX adds their final balances, $419.7M of money Wildcat no longer manages. **`Ending AUM` answers "How much do we manage today?"**; the SUMX total mixes balances from different dates and overstates current AUM by about 3.3%.

### (b) Why is 2024 `Fee Yield (bps)` lower than the ICE 9 `Effective Fee Rate (bps)`?
2024 Fee Yield = **43.15 bps**, Effective Fee Rate = **45.53 bps**. Both use the same fees in the numerator; only the denominator differs. Fee Yield divides by the snapshot `aum` for every client-month, while Effective Fee Rate divides by `aum_basis`, which only exists on months that have a fee row.

pandas evidence (`scripts/02_design_questions.py`): in 2024 there are 27,900 snapshot rows but only 26,216 fee rows. **1,684 client-months (1,082 active clients) have a snapshot but no fee**, holding $7.07bn of summed aum (5.2% of the 2024 denominator). Where a fee row exists, `aum_basis` equals `aum` exactly, and recomputing Fee Yield on billed months only gives 45.53 bps, the Effective Fee Rate. So the whole gap comes from unbilled months.

**Data limitation:** fees are missing for some client-months (1–5 months per client; 7,350 across all years), so the fee table is incomplete relative to the AUM it should be charged on. We can't tell from the data whether those months were genuinely not billed (waivers, timing) or whether fee records were lost, so Fee Yield understates pricing, and fee revenue may be understated too.

### (c) Why read `AUM-Weighted Alpha` at the last snapshot only, and why exclude suspects?
**Last snapshot only:** `active_alpha_ytd` is **year-to-date**, so each month's value already includes all earlier months. Averaging or summing across months would mix a 1-month result (January) with a 12-month result (December). Only the last snapshot carries the full year's figure. The 2024 non-suspect simple mean moves from −0.15% in January to 0.88% in December, so the month you read changes the answer.

**Excluding `is_return_suspect = 1`:** the 148 suspect rows on 1 Dec 2024 have impossible alphas (as high as 7,134%). They hold only $15.5M of AUM, but their values are extreme enough to  distort the result.

| Calculation (1 Dec 2024) | Value |
|---|---:|
| AUM-weighted, suspects excluded (the measure) | **1.448%** |
| Simple mean, same rows | 0.879% |
| AUM-weighted, suspects **included** | 1.668% |
| Simple mean, suspects included | 15.56% |

Weighting matters because large accounts outperformed small ones (1.448% vs 0.879%). Including suspects adds 0.22 points to the weighted figure, and makes the simple mean meaningless.

### (d) Organic Growth Rate by client tier, 2024

| Tier | Net flows | AUM change | Organic Growth | AUM YoY % |
|---|---:|---:|---:|---:|
| HNW | $25.2M | $418.4M | 1.18% | 19.64% |
| Retail | $44.2M | $85.7M | 9.87% | 19.13% |
| UHNW | $8.1M | $1,580.6M | 0.10% | 19.59% |

All three tiers grew about 19–20%, but almost none of that came from new money: **growth was driven by market returns**. Retail is the only tier where net new money is a meaningful share (9.87% organic, about half its AUM growth), while UHNW, which holds about 76% of the firm's AUM, grew almost entirely through markets (0.10% organic). In dollars, though, Retail's $44M of net flows is small next to UHNW's $1.58bn market gain.

**What it does not tell you:** whether flows came from new clients or existing ones topping up; how many clients left (lost AUM is in YoY but not separated out); the actual market return earned (YoY − organic is a rough residual that also includes client departures); and profitability, since the high organic growth is in the lowest-fee-dollar tier.