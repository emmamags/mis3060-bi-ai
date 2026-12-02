# HW7 Design Plan: Where Did 2024 Growth Come From?
## 1. Audience and question
### Audience: 
The Wildcat Capital Managing Director.
### Question: 
"Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?"
### Takeaway: 
In 10 seconds the reader should see whether 2024 growth came mainly from markets or new money, and which tier and region contributed most.
## 2. Wireframe 
![Page 1 wireframe](design/page1_wireframe.png)

![Page 2 wireframe](design/page2_wireframe.png)
## 3. Visual choices:
| Visual | Data types | Dimensions / measures | Analysis type |
|---|---|---|---|
| KPI cards | Ratio ($, %) | 0 dimensions, 1 measure each | Comparison: deviation (Ending AUM vs. last year) |
| Waterfall | Ratio ($); components are nominal | 1 dimension (2 categories), 1 measure | Composition: part-to-whole (of the AUM change) |
| Stacked bar — by client tier | Tier is ordinal (Retail < HNW < UHNW); measures are ratio ($) | 1 dimension (few, 3 categories), 2 measures, same unit | Comparison (nominal dimension) + Composition: part-to-whole |
| Stacked bar — by region | Region is nominal; measures are ratio ($) | 1 dimension (few, 5 categories), 2 measures, same unit | Comparison (nominal dimension) + Composition: part-to-whole |
| Line chart | Month is interval; Ending AUM is ratio ($) | 1 time dimension (12 points), 1 measure | Comparison: time series |
| Table | Client is nominal; Ending AUM is ratio ($) | 1 dimension (many categories), 1 measure | Composition: ranking (top 10) |
## 4. Interaction plan

| User need (Shneiderman) | Power BI feature | Fields / setup | What it does |
|---|---|---|---|
| Filter | Slicer | `dim_date[year]`, saved with 2024 selected | Sets the year for every visual on Page 1 (and carries to Page 2) |
| Filter | Slicer | `dim_advisor[region]` (default: All) | Narrows the page to one or more regions |
| Compare by selection | Edited interactions | Tier and region bars → KPI cards set to **None** | Clicking a bar does not change the cards, so they always show firm totals for the slicer selection |
| Compare by selection | Cross-filter (default) | Tier bar ↔ region bar, waterfall | Clicking a tier shows that tier's split in the other charts |
| Details on demand | Tooltip | AUM Change, Flows Share of Growth on both bar charts | Hovering a bar shows the total change and the share from new money |
| Go to detail | Drill-through | Right-click a tier bar → Segment Detail; field `dim_client[client_tier]`; **Keep all filters = On** | Opens Page 2 for that tier, keeping the year and region selections |
| Return | Back button | Page 2, top left | Returns to Page 1 |
## 5. Prototypes with Claude

**Extract:** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: year × client tier × region) from the Wildcat CSVs with pandas, not from Power BI. `data/README.md` labels each column as a balance (`ending_aum`, `ending_aum_ly`) or a flow (`net_flows`, `market_change`). Claude Code's review of the script is in `README.md`.

**Prompt:** I gave Claude the CSV and its README and asked for at least three visual options for the 2024 flows-vs-market split, firm-wide and by tier and region, each available in Power BI Desktop, with what each shows and hides. The images are in `design/prototypes/`.

| Option | Visual | Analysis type | Shows well | Hides |
|---|---|---|---|---|
| 1 | Waterfall (firm) | Composition: part-to-whole | The whole answer at once: $77.5M net flows + $2,007.1M market change = $2,084.6M AUM change | Any segment detail |
| 2 | Stacked bar in $, by tier and by region | Comparison (nominal dimension) + Composition: part-to-whole | Where the dollars came from: UHNW's $1.57bn market gain dominates; bars start at zero, so length matches real money | Small flows are hard to see (Retail's $44M, Midwest's $1.8M) |
| 3 | 100% stacked bar (share of growth) | Composition: part-to-whole (shares) | Retail is the only tier where new money was a large share of growth (52%); every other segment was under 7% | Size: Retail's $86M growth looks as big as UHNW's $1,581M |

**Choice:** I'm building **Option 1** for the firm split and **Option 2** for tier and region. The managing director's question is about dollars, and bar length should match real money. Option 3's insight (share of growth from new money) is kept as a tooltip on the bars instead of a separate chart.

**What Claude got wrong:**
1.  **Garbled label:** in Option 3, the footnote "$86M vs UHNW's $1,581M" rendered as "86MvsUHNW's1,581M", because the plotting tool read the two dollar signs as a math formula. It was caught on review and re-saved.
2. **Visual that breaks on other years:** a 100% stacked bar cannot show a negative part. In 2022 Market Change was −$778M, so the "shares" would fall below 0% or go over 100% if the year slicer changed. Claude offered it without flagging that limit.

## 6. Claude-assisted formatting measure

I asked Claude for a dynamic insight title for the waterfall that states the answer and updates with the year slicer. It is applied with **Format › General › Title › fx › Field value**.

**Claude's draft**
```DAX
Title Growth Split =
VAR yr = SELECTEDVALUE ( dim_date[year] )
VAR mkt = DIVIDE ( [Market Change], [AUM Change] )
RETURN
    "Markets drove " & FORMAT ( mkt, "0%" ) & " of " & yr
        & " AUM growth; net new money added " & FORMAT ( [Net Flows] / 1e6, "$#,0.0" ) & "M"
```

**My final DAX:** the same as the draft.

**What I changed and why:**
- I checked the output against my verified numbers: for 2024 the title reads "Markets drove 96% of 2024 AUM growth; net new money added $77.5M" ($2,007.1M ÷ $2,084.6M = 96%; net flows $77.5M).
- I changed the measures it depends on. `Market Change` and `AUM Change` now return blank when there is no prior year. With the assignment's formula alone, 2020 showed a Market Change of $8.08bn, because a blank Ending AUM LY was treated as 0, and that wrong number would have appeared in this title.
- Limitation: if no year (or several years) is selected, `SELECTEDVALUE` returns blank and the title loses its year, so the year slicer is set to single select.

