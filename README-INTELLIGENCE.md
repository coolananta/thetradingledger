# Trading Ledger Intelligence v1

This is an integrated Hugo 0.170.1 source release, not a deployed service. No paid data subscription is used.

## Quick start (Windows PowerShell)

Install Python 3.10+ and Hugo 0.170.1.

    $env:SEC_USER_AGENT = "Trading Ledger Research your-real-email@example.com"
    python engine/sec.py --tickers NXL AMIX VEEA GRML VEEE --documents 3
    python scripts/generate_stocks.py
    hugo server

Use a genuine contact email, not the placeholder. SEC public data is accessed at https://data.sec.gov and https://www.sec.gov, subject to SEC fair-access policies. The client throttles requests, caches by URL, retries transient failures and writes snapshots atomically.

## Entire candidate watchlist

    python engine/sec.py --documents 3 --allow-partial
    python scripts/generate_stocks.py
    python -m unittest discover -s tests -v
    hugo --gc --minify --cleanDestinationDir --panicOnWarning
    python scripts/check_site.py public

The 62-symbol candidate list is a starting research universe, not a verified active or low-float universe. Delisted/renamed or ambiguous tickers may fail. No data is fabricated on failures. Existing snapshots are retained; timestamps remain visible. SEC-only pages require at least two dated share observations and three relevant filings. The five historical journal pages may have older float estimates distinct from outstanding shares.

## Review process

Run `python scripts/review_queue.py` to export a local Excel-compatible review CSV.

- data/sec/*.json: public source-linked SEC snapshots (issuer metadata, recent relevant filings, raw DEI outstanding shares).
- .sec-cache/: local download cache; excluded from source control.
- .sec-review/*.json: automatically detected snippets, amounts and candidate financing types. These are NOT confirmed instrument terms. A document scan is bounded by --documents (0 to 25); older and exhibit documents may contain important information. No candidate is automatically treated as issuance or active capacity.
- data/reviewed-financing.json: approved facts by ticker, independently reviewed against a specific SEC filing; use separate instrument IDs, dated status, basis, source URL and reviewer description. NXL, AKAN, CLRO and FCUV have example records grounded in directly examined SEC filings. Original journal references are marked separately.
- content/stocks/: generated pages; do not hand-edit. SEC-only profiles do not need a journal article.

Statuses: historical, proposed, registered, potentially_issuable, issued, expired, terminated, unknown. A status is dated, not a real-time assertion. A registered resale may overlap outstanding securities and potential new issuance; never sum records automatically. The tool provides a hypothetical share-count calculator and historical reference map, not an automatically inferred dilution-risk score. The chart is raw reported outstanding-share history, not a split-adjusted time series. The split-adjustment calculation is unit-tested but automatic split-event reconciliation is not implemented.

## Publish automation (only after you decide to deploy)

The included .github/workflows/sec-refresh.yml is a ready-to-configure GitHub Actions workflow for weekday refreshes (12:15 UTC) and manual runs. Set repo secret SEC_USER_AGENT to the organization and genuine contact email. Check that workflow write permissions are allowed, that the default branch is correct, and that your Netlify build is triggered by pushes. The refresh commits snapshot files and generated content after validation. Download the review artifact and assess the financing candidates; do not promote them automatically. On public repos, Actions artifacts may be visible to signed-in users; use a private repository or disable the artifact step if needed.

Netlify runs the page generator before Hugo. Do not deploy until you are satisfied with the number and quality of ticker pages. Preserve your existing repository history, remove obsolete layout files rather than merging them back, and keep deployment credentials out of the ZIP.

## Known limits

No intraday market-data feed, float estimation from ownership, exhibit-level extraction, instrument life-cycle reconciliation, remaining ATM capacity calculation, automatic approval of financing claims, or full SEC history backfill. Public pages show real source links and explicit unknowns. The initial snapshot is a point-in-time acquisition, not guaranteed complete or current beyond the shown retrieval date. Refresh failures require attention; the workflow is not activated from this workspace.
