# Trading Ledger Intelligence v10 — independent database expansion

v10 retains the v9 journal onboarding and SEO policy. It also discovers issuers without any journal posts using the SEC daily EDGAR master indexes (https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data). It does not require a paid market data API.

## One-time setup

1. Back up your deployed repository. Merge the v10 project into it, including .github/workflows/sec-refresh.yml and the data files. Do not overwrite newer journal posts, reviewed financing records or SEC snapshots you have added after v9; merge them.
2. In GitHub repository Settings > Secrets and variables > Actions, add SEC_USER_AGENT with your real organization/name and contact email, e.g. Trading Ledger actual-email@example.com (replace the example email). Enable Actions and allow the workflow to write repository contents. Keep Netlify connected to the default branch.
3. In Actions > Refresh SEC disclosures, select Run workflow on the default branch. Check its logs. A successful validated commit triggers your normal Netlify deployment. No Python needs to run manually on your computer. The workflow also runs weekdays and when posts, watchlist or discovery config change.

## Expansion controls

Edit data/discovery-config.json:
- enabled: true by default; false disables autonomous discovery, not manual additions or refresh.
- target_issuers: 250 distinct CIKs in the snapshot database. Increase to 500, 1000, etc. when ready. This is an automatic onboarding ceiling, not a guarantee of published or indexable pages. Existing data is never deleted to meet a smaller target.
- new_per_run: 10 automatic candidates attempted per run, capped by remaining target capacity.
- refresh_per_run: 24 existing ticker refresh slots per run. Half prioritize oldest snapshots; the remainder prioritize recent filings.
- manual_per_run: 20 pending manual/journal candidates per run; these can exceed the automatic target.
- lookback_days: 14 calendar days; scan recent completed weekday master indexes, skip missing files.

The engine favors S-1/F-1, 424B prospectuses, S-3/F-3 and EFFECT filings. 8-K/6-K activity helps prioritize existing issuers but does not alone trigger automatic onboarding. It requires the SEC mapping and submissions to agree on ticker/CIK, a recognized US exchange, at least three relevant filings and two dated share observations. It avoids auto-selecting multiple symbols for a CIK, identified funds and blank-check issuers, and backs off unsuccessful candidates for seven days. It does not establish active financing, market cap, current float, or actual issuance. This is a financing-disclosure discovery proxy, not a pure small-cap universe.

Add any ticker independently to data/watchlist.json (JSON array) and commit it; this invokes the same ingestion workflow. Explicit/journal additions use existing v9 rules and are not subject to the automatic discovery ceiling. Journal post ingestion remains supported.

A successful SEC acquisition writes a snapshot and records the selected symbols; online enrichment is limited to successfully refreshed tickers rather than every historical issuer. Previous facts are retained on unavailable reads and a refresh that would remove existing basic coverage is rejected. Local generation remains offline. Discovery feed failure is logged; existing and manual refreshes can continue. State and retry diagnostics live in data/discovery-state.json. Review leads are private workflow artifacts; machine-matched terms are not promoted to reviewed financing terms.

## Safety and limitations

The original baseline URL checks and indexability rules are unchanged. New profiles with sufficient filing evidence but no reviewed financing terms are accessible and noindex, excluded from the sitemap. An existing source-backed profile remains protected against a sparse refresh. A 250 issuer target is not 250 Google-indexed pages. No live market data or premium subscription is included. Refresh frequency per issuer slows as database size grows; increase the batch carefully after checking GitHub usage, runtime and Netlify build limits. A daily filing index may miss a recent candidate if it ages out of the lookback window before selection.

Local preview: hugo server --disableFastRender. To rebuild from already committed data: python scripts/generate_stocks.py. Do not run the online refresh without a valid SEC_USER_AGENT.

Validation: mocked independent ingestion, parsing, CIK deduplication, capacity and cooldown tests; clean Hugo build, baseline URLs, sitemap and JS checks. Real EDGAR network acquisition and GitHub/Netlify deployment must be confirmed in your own repository. This ZIP does not contain newly fetched production issuers.
