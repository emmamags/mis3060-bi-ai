# Executive summary: Where did 2024 growth come from?

*Claude drafted this from my verified KPI values (`reports/kpi_reconciliation.csv`, 28/28 match); I edited it.*

Wildcat Capital's AUM grew 19.6% in 2024, from $10.64bn to $12.73bn, which is an increase of $2.08bn. Most of this growth ($2.01bn, 96%) came from the markets, not new money. On the other hand, net flows (deposits minus withdrawals) added only $77.5M, with an organic growth rate of 0.73%.

Most of the firm's growth came from UHNW clients with their $1.57bn market gain, while only adding $8.1M in new money. HNW followed the same pattern ($393M market, $25M flows). Retail is the only tier where new money mattered, with $44M of flows, about 52% of its growth. Retail clients also beat their benchmarks, with an AUM-weighted alpha of 2.40% ("Outperforming").

By region, Northeast ($703M market, $32M flows) and Mid-Atlantic ($599M market, $22M flows) led, and new money was under 5% of growth in every region.

Limitation: Market Change is a residual (AUM change minus net flows), so it includes fees and other cash effects as well as investment returns, and should not be read as a pure market return.

## Audit table

| # | Number or claim in the summary | Measure | Reconciliation row (`reports/kpi_reconciliation.csv`) | Status |
|---|---|---|---|---|
| 1 | AUM grew 19.6% | AUM YoY % | AUM YoY %, Firm (2024) = 0.1958 | Correct |
| 2 | From $10.64bn | Ending AUM LY | Ending AUM LY, Firm (2024) = 10,644,971,737.00 | Correct |
| 3 | To $12.73bn | Ending AUM | Ending AUM, Firm (2024) = 12,729,572,078.86 | Correct |
| 4 | Increase of $2.08bn | AUM Change (= Ending AUM − Ending AUM LY) | Calculated from rows 2 and 3: 2,084,600,341.86 | Correct |
| 5 | Market Change $2.01bn | Market Change | Market Change, Firm (2024) = 2,007,087,286.60 | Correct |
| 6 | About 96% of the increase | Market Change ÷ AUM Change (waterfall title) | Rows 5 ÷ 4 = 96.3% | Correct |
| 7 | Net flows $77.5M | Net Flows | Net Flows, Firm (2024) = 77,513,055.26 | Correct |
| 8 | Organic growth rate 0.73% | Organic Growth Rate | Organic Growth Rate, Firm (2024) = 0.0073 | Correct |
| 9 | UHNW market gain $1.57bn | Market Change | Market Change, UHNW (2024) = 1,572,474,887.34 | Correct |
| 10 | UHNW added $8.1M | Net Flows | Net Flows, UHNW (2024) = 8,101,601.39 | Correct |
| 11 | HNW $393M market, $25M flows | Market Change, Net Flows | HNW (2024): 393,139,597.65 and 25,227,406.26 | Correct |
| 12 | Retail $44M of flows | Net Flows | Net Flows, Retail (2024) = 44,184,047.61 | Correct |
| 13 | About 52% of Retail's growth | Flows Share of Growth | Retail (2024): 44,184,047.61 ÷ (44,184,047.61 + 41,472,801.61) = 51.6% | Correct |
| 14 | Retail alpha 2.40%, "Outperforming" | AUM-Weighted Alpha, Alpha Signal | Page 2: Retail (2024) = 0.0240, Outperforming | Correct |
| 15 | Northeast $703M market, $32M flows | Market Change, Net Flows | Northeast (2024): 703,081,496.10 and 32,200,393.44 | Correct |
| 16 | Mid-Atlantic $599M market, $22M flows | Market Change, Net Flows | Mid-Atlantic (2024): 598,795,967.58 and 22,187,226.96 | Correct |
| 17 | New money under 5% of growth in every region | Net Flows ÷ (Net Flows + Market Change) | Region rows: largest share is Northeast, 32.2 ÷ 735.3 = 4.4% | Correct |
| 18 | "Almost all growth came from markets" (claim) | Market Change vs Net Flows | Rows 5 and 7 | Correct |
| 19 | Limitation: Market Change is a residual | Market Change definition | Assignment formula; see `data/README.md` caveats | Correct |
