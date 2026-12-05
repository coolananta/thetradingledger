# Trading Ledger Intelligence v12 — Historical SEC event studies

## Upgrade safely
Use the v12 patch on an existing v11 Git repository. Back it up, extract the patch at your repo root, and merge changed scripts/templates if you have customized them. It does not replace existing SEC snapshots, journal posts, stock profiles, reviewed financing records, watchlists or About page. The generated historical-events.json in the patch is the initial archive; if you have already generated a newer v12 archive, merge by event ID instead of overwriting it. The complete archive is a standalone v11-based snapshot, not suitable for overwriting a larger production database.

Preview using hugo server --disableFastRender. Commit and push. Netlify already runs scripts/generate_stocks.py, which generates the historical archive and study page. The weekday SEC workflow also commits changes to the archive. No new SEC secret or sitemap resubmission.

## What works immediately
Visit /research/historical/. The initial archive includes 344 source-linked, dated SEC disclosure records. It retains earlier observed records after rolling SEC snapshots age out. Event IDs use CIK + accession + event group. Groups: EFFECT, prospectus, registration, reviewed offerings, reverse splits, warrants, convertible and ATM/equity-line disclosures. Reviewed events are anchored to the source filing date, not the reported period end or effective date. Text matches are excluded. The public archive is a subset of the covered universe, not all US equities. No market-price outcomes are published until suitable licensed data has been supplied.

## Optional automatic market data
Massive REST stocks aggregate bars support split-adjusted OHLC. Its standard market data terms restrict publishing or commercially using derived works; a personal/free API key alone does NOT confer publication rights. Before enabling the public historical study, obtain a license that explicitly permits the intended public publication of derived analytics and business use. Confirm the applicable plan's historical and reference-data entitlements and rate limits. No paid plan has been bought or selected.

Docs: https://massive.com/docs/rest/stocks/aggregates/custom-bars
Terms: https://massive.com/terms/market_data_terms.pdf

If licensed, configure the GitHub repository:
- Actions secret MASSIVE_API_KEY: licensed API key
- Actions secret HISTORICAL_LICENSE_REFERENCE: your agreement/reference for permission
- Actions variable HISTORICAL_PUBLICATION_PERMITTED: true
- Optional Actions variable HISTORICAL_MAX_TICKERS: default 20 (range 1–100; bounded to keep runtime low)
Run Actions > Historical event research > Run workflow on the default branch. It then runs Saturdays. The separate workflow does not affect normal SEC updates and commits aggregate results only, after validation. If the API fails or no issuer data is acquired, the existing public results remain unchanged. Raw licensed bars and manifests are stored only in ignored .market-cache/ and are not uploaded or committed. The adapter uses a rolling 365-day window, prioritizes issuers with more dated events, checks ticker/CIK at studied dates and price endpoints and uses SPY bars as a session calendar proxy. Results therefore reflect a selected sample, not the entire archive. Provider connection has not been tested live. No API has been activated.

## Alternative approved data import
Use licensed split-adjusted daily OHLC, with ticker/CIK identity verified at the relevant trading date and coverage from an authoritative complete US exchange trading calendar. The inputs are private and should NOT be added to Git:
- prices.csv: cik,ticker,date,open,high,low,close (use cik=0,ticker=SPY only for benchmark).
- sessions.csv: date (all exchange sessions including shortened sessions; sorted, no holidays/weekends).
- manifest.json: {"source":"Your licensed source","license_reference":"Your actual permission reference","publication_permitted":true,"split_adjusted":true,"through_date":"YYYY-MM-DD"}.
Only set permission true if authorized. All dates ISO; prices split-adjusted consistently across the entire study window, with no fabricated sessions or interpolated bars. Ticker symbols must represent the same security; CIK alone does not establish share class. 
Run python scripts/generate_historical.py --prices .market-cache/prices.csv --sessions .market-cache/sessions.csv --manifest .market-cache/manifest.json
Then build Hugo, validate and commit data/historical-results.json, data/historical-summary.json, data/historical-events.json and content/research/historical.md. Do not commit raw prices or private license terms.

## Method
Start at the next full exchange session after filed date; 1/5/10/20-session open-to-close price return. Do not assume a filing timestamp or use same-day prices. Optional paired SPY comparison is simple difference in percentage points. Ignore weekends/holidays using provided calendar. Require all issuer bars within window; no skipping missing or halted sessions. Same issuer/group/day collapsed; nonoverlapping windows within issuer and group per horizon, independent of outcomes. Require at least 10 observed events and 5 issuers per cell before publishing median, mean and positive proportion. No alpha, causality, guaranteed tradeability or investment recommendation claimed. Selection/survivorship bias, corporate-actions data quality, retrospective review, cross-group overlaps, disclosure timing versus public news, and no transaction costs/dividends are material limitations. No current price, total return or volume-based metric is inferred.
The historical hub stays noindex until enough results exist in at least two groups; stock and other hub SEO gates unchanged. Existing dated results may lag newer SEC records. The public page labels the results' date and archive sample size.

## Tests
python -m unittest discover -s tests
python scripts/generate_stocks.py
hugo --gc --minify --cleanDestinationDir --panicOnWarning
python scripts/check_site.py public
node scripts/test_historical.cjs public
node scripts/test_supply.cjs public
38 Python tests (including synthetic research-window tests), Hugo/SEO, archive integrity, and JS checks pass. No synthetic prices are included in production.
