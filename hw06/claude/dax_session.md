## 1. The measure (store in `_Measures`)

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

Set the format string to `0.00%`, assuming alpha is stored as a decimal like 0.012. If you'd rather report in basis points, multiply by 10000 and use `#,0`.

Why it's built this way:

- **`LastSnapDate`** uses the same `LASTNONBLANK` pattern as `[Ending AUM]` and `[Top 10 Client Share]`, so it picks the same "as of" date as your other measures. `aum` is only read on that one date, so AUM is never added up across months.
- **Weighting:** the formula is Σ(aum × alpha) ÷ Σ(aum). Alpha is only ever multiplied by a weight. It is never summed or simply averaged.
- **Suspect rows are removed from both the top and the bottom of the fraction.** The weights are spread over reliable AUM only. As a result, `WeightAUM` will be smaller than `[Ending AUM]` whenever suspect rows exist at that date.
- **`KEEPFILTERS`** makes the suspect filter combine with any outside filter instead of replacing it. Without it, a slicer set to `is_return_suspect = 1` would be quietly overridden. With it, that slicer correctly returns blank.
- **Blank values:** a blank `is_return_suspect` counts as reliable, because BLANK <> 1 is true. Rows with a blank alpha are dropped so their AUM doesn't lower the average.
- **Design choice:** the last date is found from *all* rows, including suspect ones, which matches `[Ending AUM]`. If every row on that date is suspect, the measure returns blank rather than falling back to an earlier month. If you'd prefer the fallback, add `fact_portfolio_snapshot[is_return_suspect] <> 1` inside the `LASTNONBLANK` inner `CALCULATE`.

## 2. How it behaves in different visuals

**Grand total (no date filter):** `LASTNONBLANK` looks at every date in `dim_date` and returns the latest month that has any snapshot. The result is the AUM-weighted alpha of the whole current book on that date. Clients with no row that month (departed clients) drop out, as they do in `[Ending AUM]`.

**By `dim_date[Year]`:** each year finds its own last snapshot. For full years that's Dec 1; for 2026 it's the latest month loaded. That fits a YTD measure, because the last snapshot of the year carries the fullest year-to-date number.

**By `dim_client[client_tier]`:** the tier filter reaches the fact table through `dim_client`. `LASTNONBLANK` runs inside that filter, so each tier finds the last date it has rows for. That is normally the same date as the total. Each tier is then weighted only within its own clients.

**The total row of a tier table is not the sum or average of the tier rows.** It is recalculated over all reliable rows. That is correct here: it equals each tier's alpha weighted by that tier's reliable AUM.

**Check the date convention:** if a snapshot dated the 1st actually shows the *previous* month-end, the Dec 1 snapshot holds YTD through November. In that case each year's value would be missing December. Check how the data is loaded before presenting year-level numbers.

## 3. Test query (DAX query view)

This recalculates the measure a different way: it finds the last date with `MAX` on the fact table and filters rows directly. It also shows a plain average for comparison. The `Diff` column should be 0, or blank, on every row of both tables.

```DAX
DEFINE
    MEASURE _Measures[T Last Snap] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )

    MEASURE _Measures[T Check Alpha] =
        VAR d = [T Last Snap]
        VAR t =
            FILTER (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[snapshot_date] = d
                    && fact_portfolio_snapshot[is_return_suspect] <> 1
                    && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
            )
        RETURN
            DIVIDE (
                SUMX ( t, fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                SUMX ( t, fact_portfolio_snapshot[aum] )
            )

    MEASURE _Measures[T Diff] =
        [AUM-Weighted Alpha] - [T Check Alpha]

    MEASURE _Measures[T Simple Avg Alpha (wrong)] =
        VAR d = [T Last Snap]
        RETURN
            AVERAGEX (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                ),
                fact_portfolio_snapshot[active_alpha_ytd]
            )

    MEASURE _Measures[T Suspect Rows] =
        VAR d = [T Last Snap]
        RETURN
            COUNTROWS (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] = 1
                )
            )

    MEASURE _Measures[T Reliable AUM] =
        VAR d = [T Last Snap]
        RETURN
            SUMX (
                FILTER (
                    fact_portfolio_snapshot,
                    fact_portfolio_snapshot[snapshot_date] = d
                        && fact_portfolio_snapshot[is_return_suspect] <> 1
                ),
                fact_portfolio_snapshot[aum]
            )

EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_date[Year], "Is Total" ),
    "Last Snap", [T Last Snap],
    "Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [T Check Alpha],
    "Diff", [T Diff],
    "Simple Avg (wrong)", [T Simple Avg Alpha (wrong)],
    "Ending AUM", [Ending AUM],
    "Reliable AUM", [T Reliable AUM],
    "Suspect Rows", [T Suspect Rows]
)
ORDER BY dim_date[Year]

EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_client[client_tier], "Is Total" ),
    "Last Snap", [T Last Snap],
    "Weighted Alpha", [AUM-Weighted Alpha],
    "Check", [T Check Alpha],
    "Diff", [T Diff],
    "Simple Avg (wrong)", [T Simple Avg Alpha (wrong)],
    "Reliable AUM", [T Reliable AUM]
)
ORDER BY dim_client[client_tier]
```

**What to look for in the results:**
- **Diff:** should be 0 everywhere.
- **Last Snap:** should be Dec 1 for complete years and the latest month for 2026.
- **Reliable AUM vs Ending AUM:** Reliable AUM is lower than Ending AUM exactly where Suspect Rows > 0.
- **Simple Avg (wrong):** should differ from the weighted value. That gap shows why weighting matters.
- **Tier table total row:** it should *not* equal the average of the tier rows. That is how weighted averages work, not an error.