# Trading Ledger v14 — Small-cap calculator suite

Upgrade using the v14 patch over v13. Back up first. No journal posts, market data snapshots, reviewed SEC records, existing calculator/stock URLs or Netlify settings are replaced. If your SEC workflow is customized, merge the added calculator test line manually.
 
Preview:
    python scripts/generate_stocks.py
    hugo server --disableFastRender

Visit /calculators/. Ten distinct interactive calculators: reverse split, share dilution, ATM, warrant overhang, float rotation, short locate, cash runway, days to cover, convertible debt, baby shelf.

Four financing scenario tools allow optional choice of a covered issuer's dated reported outstanding shares, linked to its SEC source. Other values require explicit user assumptions. Reported shares are not a current float estimate. The default form is blank; worked examples can be loaded explicitly. Calculations are browser-only and never fetch a market-data feed. No new API keys or paid services.

Baby shelf: simplified arithmetic for an eligible company actually subject to the one-third restriction, below $75M qualifying public float. Requires user-confirmed inputs, including counted prior sales and registered capacity; not legal eligibility or confirmed offering capacity. Links to SEC guidance. Days-to-cover links to FINRA guidance.

SEO: distinct functional pages, unique titles/descriptions, worked examples and limitations; canonical URLs and sitemap inclusion. No ticker-specific calculator pages. Existing SEO settings and redirects retained. Human review and original examples are encouraged; no guarantee of Google indexing or ranking. No need to remove previous sitemap.

Validation:
    python -m unittest discover -s tests
    python scripts/generate_stocks.py
    hugo --gc --minify --cleanDestinationDir --panicOnWarning
    python scripts/check_site.py public
    node scripts/test_calculators.cjs public
