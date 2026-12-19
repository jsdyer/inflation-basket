# Inflation Basket

[Open Inflation Basket](https://coolcode.ca/inflation-basket/)

<!-- coolcode:guide -->
Compare rental inflation in 27 places, chart two series, rank places over the same months and download the data. Convert historical dollars using all-items CPI in 30 places, with complete Canadian annual averages from 1914. See how eight spending categories contribute to a personal inflation estimate in Canada, every province, Whitehorse or Yellowknife. Personal amounts stay in your browser.
Open the Year Book basket from Yesterday’s Groceries to see what $3.15 in 1935 would buy in 2008 dollars. The calculation uses annual Canadian all-items CPI.
Compare national inflation in Canada and Mexico from January 2002, plot both indexes from 100 and download the monthly values.
<!-- /coolcode:guide -->

### Receipt links

The historical calculator accepts a Yesterday’s Groceries receipt through a URL fragment. It carries the total in thousandths of a dollar and the years, with no product list. The first year must be a complete Canadian annual average. The second must be a complete year or the latest published month. Invalid transfers display a notice and retain the starting example. Compare the public receipt’s general purchasing power with actual grocery costs in Yesterday’s Groceries. Keep `web/receipt.mjs` and `tests/receipt.test.mjs` coordinated with the sender in Yesterday’s Groceries.

Choose Canada, a province, Whitehorse or Yellowknife and two months from January 2002 onward. The calculator opens with the latest published reference-period basket weights for that geography. Enter your own monthly spending or percentages to customize the eight major components. The published preset bears its basket year and can be applied to historical periods as a hypothetical fixed spending mix. The equal-weight control assigns the same share to every category. Changing region keeps custom inputs. No personal spending is saved or sent to a server.

The custom index starts at 100. For each subsequent month it sums the eight ratios of current price index to starting price index, weighted by their normalized starting shares. Contributions are percentage points of price change. The all-items benchmark is independently rebased using the published official all-items series, which links changing baskets over time. Percentages use unrounded inputs. A missing component with positive weight makes the affected custom result unavailable. Entering zero for a category excludes it. Both series are unadjusted for seasonality.

[Statistics Canada monthly CPI, table 18-10-0004-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401) · [Basket weights, table 18-10-0007-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000701) · [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence).


## Canada and Mexico

[Compare a year ending in November 2026](https://coolcode.ca/inflation-basket/mexico/?from=2025-11&to=2026-11). The page opens with the latest 12-month change available for both countries when no dates are specified. Explore any two common months from January 2002, chart the full period, download the series or share just the two selected dates. Changes run in your browser. Opening a comparison link sends those dates in the URL.

Statistics Canada supplies national all-items CPI from table 18-10-0004-01, 2002 = 100. Fuente: INEGI, [Índice Nacional de Precios al Consumidor](https://www.inegi.org.mx/temas/inpc/), national general index 910392, second half of July 2018 = 100. [INEGI indicator API](https://www.inegi.org.mx/servicios/api-indicadores/) · [INEGI terms of use](https://www.inegi.org.mx/inegi/terminos.html).

CoolCode divides each country's monthly index by its own starting value and multiplies by 100. Subtracting 100 gives the cumulative percentage change. The gap subtracts Canada's unrounded change from Mexico's. The two countries use different baskets and update their weights. These results cannot compare living costs across countries or convert currencies. The calculations are CoolCode's own.

[Refresh Mexico INPC](.github/workflows/inegi.yml) checks for monthly observations on Tuesdays at 12:47 UTC and by manual dispatch on main. Only the collector step receives the repository secret `INEGI_API_TOKEN`. It requests the full national series from BIE-BISE and retains the January 2002 onward portion. It rejects gaps, duplicates, invalid levels, regressions and stale editions. The September through November 2026 levels are anchored to the [national index table](https://www.inegi.org.mx/app/indicesdeprecios/Estructura.aspx?ST=INPC+Nacional+%28mensual%29&T=%C3%8Dndices+de+Precios+al+Consumidor&idEstructura=112001700030) and [9 December 2026 bulletin](https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/inpc/inpc_2q2026_12.pdf). Review a new index base or a historical revision against the source before changing the checks.

A failed check retains the validated series, publishes a dated warning and a small [health receipt](https://coolcode.ca/inflation-basket/api-health.json), then marks the workflow failed. The page also warns after eight days without a check. Either country's update rebuilds the shared window offline. INEGI refreshes dispatch the existing Pages checks without refreshing Canadian tables. Before deploying, Pages compares the tested revision with main to prevent a slower build from overwriting a newer check.

## Historical-dollar calculator

The separate historical-dollar panel uses all-items CPI before the eight-component basket's 2002 starting point. Canadian complete-year history begins in **1914**. The calculator also includes all ten provinces and 19 urban areas, including the three territorial capitals. Each history starts with its first complete year. A city index covers that area only. Choose a source year, another complete year or the latest published month, and any non-negative amount up to 10¹⁵ CAD.

Equivalent amount = original amount × target CPI ÷ source CPI. Each annual index is the arithmetic mean of **all twelve published monthly indexes**, retained at calculation precision. These derived means can differ slightly from rounded annual indexes published in another table. A missing month excludes that year; the current incomplete year is never treated as a complete annual average. The latest-month option states its exact YYYY-MM and uses that one monthly index. It does not claim to be today's price.

The JSON export records both endpoint indexes, period meanings, geography, source and check date. This is consumer purchasing-power context, not investment performance, a company valuation adjustment or a city-to-city cost comparison. No amount is uploaded or automatically saved.

## Compare rental inflation across Canada

[Compare two places](https://coolcode.ca/inflation-basket/#rental-inflation). Canada and all ten provinces have both **Rent** and **Rented accommodation** indexes. The latter includes other tenant costs and covers another 16 urban areas. The table has neither rental series for the three territorial capitals. The calculator leaves those places out of rental comparisons.

Start with Canada and Vancouver or choose any two of the 38 series. The chart sets both starting indexes to 100. Percentage change equals 100 × (ending index ÷ starting index − 1). A missing endpoint leaves that change unavailable. These figures tell you how quickly prices changed. You need a different source for asking rents or average dollar amounts.

The ranking uses the first selection's measure throughout. Pick a row to compare it with the first selection. Download monthly indexes as CSV or share a link containing only the series identifiers and months. Each result links to the corresponding Statistics Canada selection.

[Halifax and Nova Scotia on the same measure](https://coolcode.ca/inflation-basket/?rentA=v41692860&rentB=v41691547#rental-inflation) uses rented accommodation for both. The [original Halifax example](https://coolcode.ca/inflation-basket/?rentA=v41692860&rentB=v41691548#rental-inflation) pairs the broader city measure with provincial rent alone. The calculator flags mixed measures and omits the percentage-point comparison.

### Maintaining coverage

`scripts/cpi_coverage.py` lists the reviewed places, series and start dates. Check both official tables before extending the lists. Confirm the exact geography, product, units, vector and coordinate. Keep city names explicit. Review the coverage tests, page and catalogue descriptions with any change.

`scripts/refresh.py` refreshes all three calculators from the same monthly CPI download and the basket weights table. Validation checks coverage, duplicate observations and the latest month before publication. The count in `web/data/status.json` refers to the spending basket observations. For local replay, pass `--source-dir DIRECTORY` containing the official ZIPs named `18100004` and `18100007`. Publish fresh downloads so the retrieval date reflects the source check.

## Refresh and development

The monthly collection is scheduled for the 20th at 08:27 UTC. Statistics Canada may release a new month earlier. When the CoolCode verification map reports a newer edition, use **Actions → Browser tool · Check and publish → Run workflow** on main to refresh early. A code-only push builds the saved edition.

The refresh reads the end reference period from each ZIP’s matching cube metadata. The public status file records each table’s reference period separately in `source_periods`. The CPI month must agree across spending, rental and historical comparisons. Both the refresh and the offline build check every covered month of the spending and rental series, expected annual history, all-items indexes shared by the calculators and the latest weight year. Investigate missing months, changed units, absent categories or a new suppression against the source before adjusting these checks. An older archive cannot replace a newer saved edition through the standard refresh.

The committed edition builds offline. The scheduled workflow downloads the official archives, validates the edition, runs the browser checks, then commits the refreshed snapshot and deploys it. Source retrieval dates are separate from the observation periods. A failed refresh leaves the last published edition available.

Run `python3 scripts/refresh.py` to retrieve current source files, `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests` and `python3 scripts/build.py` to check and build. Preview using `python3 -m http.server --directory dist`. The interactive browser check is `python3 tests/browser_smoke.py` after installing the test-only Playwright dependency and its Chromium browser.

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

The schedule guard remains a mitigation, not a scheduling guarantee: scheduled runs can be delayed or dropped. The independent [CoolCode refresh watchdog](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/refresh-watchdog/README.md) is maintained in GitHub and reads the centrally generated [workflow and freshness registry](https://github.com/jsdyer/jsdyer.github.io/tree/main/data/operations). An installed watchdog downloads registry updates; confirm its service report to verify that the private server has adopted them. The guard does not collect data, create dummy commits or change source/check timestamps. Successful collection and published data freshness remain separate from watchdog service health.
<!-- /schedule-reliability -->

## Ready-to-use example

[What Was $100 in 1970 Worth in Canada?](https://coolcode.ca/inflation-basket/1970-dollars.html) opens this scenario in the same tool. Compare a $100 purchase in 1970 with the latest published Canadian CPI. The result uses the 1970 annual average and labels the month used at the other end. Change the amount, years or place to check another purchase.
