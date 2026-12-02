# HW7 — Power BI build guide (working notes)

Start from `ICE12 (1).pbix` → **File › Save as** `dashboard/hw07.pbix`. Check `_Measures` has the HW6 measures
(Ending AUM, Ending AUM LY, AUM YoY %, Ending Clients, Avg AUM per Client, Fee Yield (bps), Organic Growth Rate,
AUM-Weighted Alpha, Alpha Signal, Top 10 Client Share, Total Fees, Net Flows). Copy any that are missing from `../hw06/powerbi/measures.md`.
Confirm `dim_date` is marked as a date table (on `date`).

## Expected 2024 values (pandas, `scripts/01_reconcile_kpis.py`)
| | Ending AUM | AUM change | Net Flows | Market Change | Flows share of change |
|---|---:|---:|---:|---:|---:|
| **Firm** | $12.73bn (+19.58%) | $2,084.6M | $77.5M | $2,007.1M | 3.7% |
| HNW | $2.55bn | $418.4M | $25.2M | $393.1M | 6.0% |
| Retail | $0.53bn | $85.7M | $44.2M | $41.5M | 51.6% |
| UHNW | $9.65bn | $1,580.6M | $8.1M | $1,572.5M | 0.5% |
| Mid-Atlantic | $3.76bn | $621.0M | $22.2M | $598.8M | 3.6% |
| Midwest | $0.36bn | $60.5M | $1.8M | $58.7M | 3.0% |
| Northeast | $4.53bn | $735.3M | $32.2M | $703.1M | 4.4% |
| Southeast | $3.06bn | $496.0M | $16.8M | $479.3M | 3.4% |
| West | $1.01bn | $171.8M | $4.6M | $167.3M | 2.7% |

Organic Growth Rate 2024 = 0.73%. If a card shows something different, check the slicer and filters first.

## New measures (add to `_Measures`)
```DAX
Market Change = ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows]

AUM Change = [Ending AUM] - [Ending AUM LY]

Flows Share of Growth = DIVIDE ( [Net Flows], [AUM Change] )
```

### For a single-visual waterfall (optional)
Create a table with **Modeling › New table**:
```DAX
Growth Component = DATATABLE ( "Component", STRING, "Order", INTEGER,
    { { "Net Flows", 1 }, { "Market Change", 2 } } )
```
Sort `Component` by `Order`. Do **not** relate it to anything. Then:
```DAX
Growth Amount =
SWITCH ( SELECTEDVALUE ( 'Growth Component'[Component] ),
    "Net Flows", [Net Flows],
    "Market Change", [Market Change] )
```
Waterfall: Category = `Growth Component[Component]`, Y-axis = `Growth Amount`. The **Total** bar = AUM change ($2.08bn).
Alternative (simpler): a stacked bar with `Net Flows` and `Market Change` as two values.

### By tier / by region
Stacked bar chart: Y-axis = `dim_client[client_tier]` (or `dim_advisor[region]`), X-axis = `Net Flows` and `Market Change`.
Sort by `AUM Change` descending (add it to Tooltips, then sort by it). Accent colour on Net Flows, grey on Market Change.

## Claude-assisted formatting measure (document in design_plan.md, Part A item 6)
Dynamic insight title. Use it in each visual's **Format › General › Title › fx › Field value**:
```DAX
Title Growth Split =
VAR yr = SELECTEDVALUE ( dim_date[year] )
VAR mkt = DIVIDE ( [Market Change], [AUM Change] )
RETURN
    "Markets drove " & FORMAT ( mkt, "0%" ) & " of " & yr & " AUM growth; net new money added "
        & FORMAT ( [Net Flows] / 1e6, "$#,0.0" ) & "M"
```
Field-value colour (highlights the single tier/region where new money mattered most). Apply it under Bars › Colour › fx › Field value, on the Net Flows series:
```DAX
Color Flows Accent =
VAR cur = [Flows Share of Growth]
VAR mx =
    MAXX ( ALLSELECTED ( dim_client[client_tier] ), [Flows Share of Growth] )
RETURN IF ( cur = mx, "#1F6FB2", "#A6A6A6" )
```
(On the region chart, swap `dim_client[client_tier]` for `dim_advisor[region]`.) Record Claude's draft, your final version, and what you changed.

## Market Change caveat (text box on Page 1)
> *Market Change = AUM change − net flows. It is a residual: investment performance plus fees, other cash effects and the balances of clients who left. It is not a pure market return.*

## Dynamic alt text (Format › General › Alt text › fx)
```DAX
Alt KPI Ending AUM =
"Ending AUM for " & SELECTEDVALUE ( dim_date[year] ) & " is "
    & FORMAT ( [Ending AUM], "$#,0" ) & ", " & FORMAT ( [AUM YoY %], "+0.0%;-0.0%" )
    & " versus the prior year."

Alt Growth Split =
"Of the " & FORMAT ( [AUM Change], "$#,0" ) & " change in AUM in " & SELECTEDVALUE ( dim_date[year] )
    & ", net flows were " & FORMAT ( [Net Flows], "$#,0" ) & " and market change was "
    & FORMAT ( [Market Change], "$#,0" ) & "."

Alt Split By Tier =
"Net flows and market change by client tier, " & SELECTEDVALUE ( dim_date[year] ) & ": "
    & CONCATENATEX ( VALUES ( dim_client[client_tier] ),
        dim_client[client_tier] & " flows " & FORMAT ( [Net Flows] / 1e6, "$#,0.0" ) & "M, market "
            & FORMAT ( [Market Change] / 1e6, "$#,0.0" ) & "M", "; ", [AUM Change], DESC ) & "."
```
Make one for each card and visual (the region version swaps in `dim_advisor[region]`).

## Page 2 — Segment Detail (drill-through)
- New page → **Drill through** well: `dim_client[client_tier]`; turn **Keep all filters = On**. Power BI adds a back button automatically.
- Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal.
- Line chart: X = `dim_date[date]` (month level) or `dim_date[year]`, Y = Ending AUM. With the year slicer carried over, set a visual-level filter or edit interactions so the trend shows multiple years. **List this in your filter audit.**
- Table: `dim_client[client_id]` (or name) + Ending AUM, visual filter **Top N = 10 by Ending AUM**, plus conditional formatting (data bars on Ending AUM).
- Subtitle:
```DAX
Subtitle Segment =
SELECTEDVALUE ( dim_client[client_tier], "All tiers" ) & " clients · "
    & SELECTEDVALUE ( dim_date[year], "All years" )
```

## Part D1 — read values from DAX query view
```DAX
EVALUATE
CALCULATETABLE (
    ROW ( "Ending AUM", [Ending AUM], "Ending AUM LY", [Ending AUM LY], "AUM YoY %", [AUM YoY %],
          "Net Flows", [Net Flows], "Market Change", [Market Change],
          "Organic Growth Rate", [Organic Growth Rate] ),
    dim_date[year] = 2024 )

EVALUATE
SUMMARIZECOLUMNS ( dim_client[client_tier], TREATAS ( { 2024 }, dim_date[year] ),
    "Net Flows", [Net Flows], "Market Change", [Market Change] )

EVALUATE
SUMMARIZECOLUMNS ( dim_advisor[region], TREATAS ( { 2024 }, dim_date[year] ),
    "Net Flows", [Net Flows], "Market Change", [Market Change] )

EVALUATE
CALCULATETABLE (
    ROW ( "Ending AUM", [Ending AUM], "Ending Clients", [Ending Clients],
          "Avg AUM per Client", [Avg AUM per Client], "Fee Yield (bps)", [Fee Yield (bps)],
          "AUM-Weighted Alpha", [AUM-Weighted Alpha], "Alpha Signal", [Alpha Signal] ),
    dim_date[year] = 2024, dim_client[client_tier] = "Retail" )
```
Copy the results into `reports/powerbi_values_TEMPLATE.csv` (full precision), save it as `reports/powerbi_values.csv`, then run
`python scripts/01_reconcile_kpis.py`. It writes `reports/kpi_reconciliation.csv` and prints the Part D3 extract check.
If you choose a different Page 2 tier, change `PAGE2_TIER` in the script and the slice names in the CSV.
