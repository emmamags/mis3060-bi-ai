# `growth_extract.csv` — data dictionary

Built by `scripts/00_make_extract.py` from the Wildcat Capital CSVs (in `../hw05`) using pandas, **not** from Power BI.

**Grain:** one row per **year × client tier × region** (5 years × 3 tiers × 5 regions = **75 rows**).
Region is `dim_advisor[region]` for the advisor on each fact row, the same fact → `dim_advisor` relationship used in the Power BI model. Each client has one advisor in every year, so each client belongs to exactly one region.

| Column | Type | Definition | Can you add it across years? |
|---|---|---|---|
| `year` | key | Calendar year (2020–2024) | — |
| `client_tier` | key | `dim_client[client_tier]`: Retail, HNW, UHNW | — |
| `region` | key | `dim_advisor[region]`: Mid-Atlantic, Midwest, Northeast, Southeast, West | — |
| `ending_aum` | **Balance** | Sum of `aum` on the last snapshot of that year, dated **1 December** (the start-of-December balance, not 31 December) | **No**: a point-in-time snapshot. Add across tiers/regions within one year only |
| `ending_aum_ly` | **Balance** | `ending_aum` of the same tier × region one year earlier; **blank for 2020** | **No** (same reason) |
| `net_flows` | **Flow** | Deposits − Withdrawals summed over the calendar year (same as the `Net Flows` measure) | Yes |
| `market_change` | **Flow** | `ending_aum − ending_aum_ly − net_flows`; **blank for 2020** | Yes |

## Caveats
- `market_change` is a residual, not a pure market return. Besides investment performance it contains:
  - **New clients' opening balances.** Clients who join bring money in without a Deposit transaction, so their balance lands in `market_change`. This is large: 310 clients joined in 2021 ($1.06bn by December) and 343 in 2022 ($1.13bn). So the 2021 gain is overstated, and the true 2022 market loss is bigger than the −$0.78bn shown.
  - **Departed clients' balances.** 175 clients present in December 2022 were gone by December 2023 ($400M), which shows up as a 2023 loss.
  - **Fees** deducted from accounts (Advisory Fee transactions, about $39–64M a year) and other cash effects.
  - **Timing.** The year's balance is dated 1 December, but `net_flows` runs to 31 December, so December flows are counted this year but only show in next year's balance (about $3.5–7.5M a year).
  - **Post-departure flows.** A few deposits and withdrawals happen after a client left (about $1–2.6M in 2023). They count in `net_flows` (as in the Power BI measure) but never reach a balance.
- **2024 is clean on clients:** no clients joined or left between December 2023 and December 2024, so the 2024 split is not distorted by new or departed balances. Fees and timing still apply.
- Adding `ending_aum` across years (e.g. a 5-year total) produces a meaningless number. Use one year at a time.
- 2020 rows are kept, with blank `ending_aum_ly` and `market_change`, because there is no 2019 snapshot.
