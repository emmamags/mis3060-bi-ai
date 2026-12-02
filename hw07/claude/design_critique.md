# HW7 Part E — Design critique with Claude

**What I gave Claude:** screenshots of both pages (`dashboard/page1.png`, `dashboard/page2.png`), the audience (Wildcat's managing director) and the question ("Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?").

**Prompt:** "This Power BI dashboard is for Wildcat's managing director, who needs to see whether 2024 growth came from markets or new money and which segments and regions drove it. Critique both pages against the Week 11 checklist (chart choice, preattentive focus, clutter, axes, colour and accessibility, layout, titles). List the top 3 changes in priority order."

## Claude's top 3 changes
1. Make the tier chart's key insight visible without hovering (Retail's new-money share).
2. Use colour consistently: blue means Net Flows on the bars but Market Change on the waterfall.
3. The Page 1 title is hard-coded to "2024", so it is wrong if the year slicer changes.

## Suggestions and decisions

| # | Claude's suggestion | Week 11 principle | Decision | Reason |
|---|---|---|---|---|
| 1 | Show Retail's new-money share on the tier chart (data labels) instead of only in a tooltip | Titles must be supported by what the chart shows (slide 21) | Adapt | I agree that this would be helpful, but the bar is too small for this to look professional, so I put the 52% in the title instead so it's easy to read. |
| 2 | Waterfall uses blue for Market Change, but blue = Net Flows on the bars | Consistent colour (slide 27); one accent (slide 21) | Reject | Power BI will only let me color the waterfall bars by increase and decrease, not by category. |
| 3 | Make the page title generic or dynamic instead of "2024" | Titles must stay true under filters | Accept | I did this because if a user selects another year, then the title is wrong. |
| 4 | Increase small text (slicer tiles, axis labels, Page 2 card labels, caveat) | Readable labels (slide 22); accessibility (slide 24) | Adapt | I made the text bigger on the chart axes and the caveat. Power BI wouldn't change the font size on the tile slicers, and I kept the Page 2 card labels the same size so all six cards match. |
| 5 | Rename raw table headers (client_id, first_name, last_name) | Declutter, readable labels (slide 22) | Accept | I agree that these titles look a lot like code and not like professional headers. |
| 6 | Give the Page 2 line chart an insight title | Title = insight (slide 21) | Accept | Every other chart has an insight title, so this one should too. |
| 7 | Page 2 line Y-axis starts at $440M, which exaggerates growth | Honest axes (slide 23) | Reject | The line would be basically flat and hard to interpret if it started at 0, and a zoomed axis is allowed for line charts if the axes are labeled. |
| 8 | Rename the waterfall's "Total" bar to "2024 AUM change" | Clear labels (slide 22) | Reject | The chart title already explains what the total is. |
| 9 | Tier and region bars use different scales ($0–$2bn vs $0–$0.5bn) | Shared scales (slide 23) | Reject | They are two separate charts showing two different things, so making the axes the same makes no sense. |

## A claim Claude made about my page that was wrong
When I tested the drill-through, Claude told me the **Filters pane** would show "client_tier is Retail" on Page 2. It did not: the Filters pane showed no filters on that page. Power BI shows the drill-through filter in the **Visualizations pane › Drill through** section instead, which is where I took the Page 2 screenshot from.

## Before and after (suggestion 3, accepted)
**Before:** the page title says "Where did 2024 growth come from?", which stays "2024" whatever year is selected.

![Before](before.png)

**After:** I changed the title to "Where did AUM growth come from?" so it stays true for any year. The waterfall's dynamic title still names the year.

![After](after.png)
