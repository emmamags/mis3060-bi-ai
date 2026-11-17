# Verification — AUM-Weighted Alpha (measure 9)

## Did Claude's measure run as written?
Yes. I pasted Claude's measure into `_Measures` exactly as written, with no edits, and it showed **Valid**. Claude's test query also ran without errors and returned two tables (by year and by client tier). The `Diff` column, Claude's measure minus an independent recalculation inside the same query, was **0 on every row** of both tables.

## Which rows of `measure_reconciliation.csv` prove it?
All nine `AUM-Weighted Alpha` rows match pandas, which recomputes Σ(aum × alpha) ÷ Σ(aum) on the last snapshot date with `is_return_suspect = 1` removed, without reading anything from Power BI:

| slice | Power BI | pandas | match |
|---|---:|---:|---|
| Total | 1.4480% | 1.4480% | TRUE |
| 2020 – 2024 | −0.68%, −0.16%, 2.85%, 1.77%, 1.45% | same | TRUE (5 rows) |
| HNW / Retail / UHNW (2024) | 1.40%, 2.40%, 1.41% | same | TRUE (3 rows) |

The nine `Alpha Signal` rows built on it also match.

## Edge cases checked
1. **Grand total (no filters):** 1.4480%. It uses the 1 Dec 2024 snapshot only, not all 60 months, and equals the 2024 row, as it should for a "last snapshot" measure.
2. **`dim_date[year]` = 2022:** 2.85%, read from the 1 Dec 2022 snapshot (`Last Snap` = 1 Dec 2022 in the test query). It's the only year above +2%, so `Alpha Signal` = "Outperforming" for 2022 only.
3. **2024 tier table:** each tier is weighted only within its own clients, and the total row (1.448%) is **not** the average of the three tiers (1.40%, 2.40%, 1.41%), which is the correct weighted behavior.
4. **Suspect rows:** on 1 Dec 2024, 148 suspect rows are excluded. `Reliable AUM` ($12.714bn) is below `Ending AUM` ($12.730bn) by exactly their $15.5M, which confirms they're removed from both the numerator and denominator.

## What I changed, and why
**Nothing.** The measure matched the business definition (weighted by `aum`, last snapshot only, suspects excluded), used only column names that exist in my metadata, and matched pandas on every slice. I only set its format to Percentage (2 decimals), as Claude suggested.

## A claim I confirmed, and one I refuted
- **Refuted:** Claude said that by year, *"for 2026 it's the latest month loaded."* There is no 2026: the test query's `Last Snap` column shows Dec 1 for 2020–2024 only, and the data ends at 1 Dec 2024. Claude assumed a date range instead of reading it from the data, because the metadata I exported doesn't list which years exist.
- **Confirmed:** Claude said a simple average would differ from the weighted value. In Power BI, the test query's `Simple Avg (wrong)` is 0.879% vs 1.448% weighted, and pandas gives the same pair (`scripts/02_design_questions.py`). The gap is largest for Retail (0.53% simple vs 2.40% weighted).

## Test query results (raw)

### By year
```
dim_date[year]	[Is Total]	[Last Snap]	[Weighted Alpha]	[Check]	[Diff]	[Simple Avg (wrong)]	[Ending AUM]	[Reliable AUM]	[Suspect Rows]
	true	Sun, 01 Dec 2024 00:00:00	0.014479946800564277	0.014479946800564277	0	0.008788000918695452	12729572078.859997	12714028572.759996	148
2020	false	Tue, 01 Dec 2020 00:00:00	-0.006801702781131989	-0.006801702781131989	0	-0.010139186218678809	8130190789.37	8120077423.96	91
2021	false	Wed, 01 Dec 2021 00:00:00	-0.0015743692248397741	-0.0015743692248397741	0	-0.006339277375783893	10010301949.110006	10003159502.720007	84
2022	false	Thu, 01 Dec 2022 00:00:00	0.02849406991081533	0.02849406991081533	0	0.026681079306071883	9308159286.53	9302568019.09	79
2023	false	Fri, 01 Dec 2023 00:00:00	0.01768904713557521	0.01768904713557521	0	0.012055863468634692	10644971737.000006	10627010218.780006	157
2024	false	Sun, 01 Dec 2024 00:00:00	0.014479946800564277	0.014479946800564277	0	0.008788000918695452	12729572078.859997	12714028572.759996	148
```

### By client tier
```
dim_client[client_tier]	[Is Total]	[Last Snap]	[Weighted Alpha]	[Check]	[Diff]	[Simple Avg (wrong)]	[Reliable AUM]
	true	Sun, 01 Dec 2024 00:00:00	0.014479946800564277	0.014479946800564277	0	0.008788000918695452	12714028572.759996
HNW	false	Sun, 01 Dec 2024 00:00:00	0.013988042826855621	0.013988042826855621	0	0.013481915574963615	2548521154.329999
Retail	false	Sun, 01 Dec 2024 00:00:00	0.02404100892382476	0.02404100892382476	0	0.0052671886035313	517908991.7899997
UHNW	false	Sun, 01 Dec 2024 00:00:00	0.014096625252727852	0.014096625252727852	0	0.013551168032786885	9647598426.639997
```