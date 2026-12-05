# Trading Ledger Intelligence v11 — Supply Intelligence

This is an incremental addition to v10. The existing SEC refresh, stock indexability gate, redirects, journal, tools, and site URLs remain in place. No paid API is required.

## Upgrade an existing v10 repository

Use the v11 PATCH zip if you have already deployed v10 (recommended). Extract it at the root of your existing Git repository and merge/replace the included files. It contains only v11 source changes and initial generated tracker previews/datasets. It does not overwrite journal posts, existing stock profiles, reviewed-source data, watchlists, discovery state, configuration, or your About page. Keep your .git directory and make a backup first. If you made local edits to a changed template or script, merge rather than overwrite it.

The full v11 archive is a complete project based on our v10 snapshot (57 stock pages) and includes the separately revised About page. Do not replace an expanded live database with that snapshot.

GitHub/Netlify: commit and push the patch; Netlify already calls scripts/generate_stocks.py, which now generates the supply hubs from your CURRENT data before the Hugo build. Run the Refresh SEC disclosures workflow once to update the committed generated hub data; the existing schedule continues to do so. No new secret. No sitemap resubmission.

Local preview: hugo server --disableFastRender. Tracker files included in the patch are initial snapshots; to regenerate previews from your local database first run python scripts/generate_stocks.py (optional locally, automatic in Netlify). The whole research dataset is fetched only when the visitor selects Load all records & filters.

## Trackers
- /research/offerings/ — source-reviewed terms and registration/prospectus filing metadata.
- /research/atm/ — ATM/equity line terms and unreviewed disclosure leads.
- /research/warrants/ — reviewed warrant terms and separately labeled matching documents.
- /research/effect/ — notices of effectiveness and exact file numbers where available.
- /research/reverse-splits/ — reviewed announcements/completions and separate text matches.
- /research/share-expansion/ — raw latest two outstanding-share observations with both sources. Changes may be entirely attributable to splits or reporting-basis changes; no float or issuance inference.
- /research/convertibles/ — reviewed convertible financing terms and separately labeled text-match leads.

Research home provides coverage and trailing-30-day record counts. Stock pages with reviewed prices show price cards with date, disclosure status, basis and original SEC source. Cards are not technical price levels, active financing inventory, or proof of selling. Distinct source-backed records are deduplicated by issuer and evidence identity. Numbers count records, not unique deals. A hub's automatic SEO threshold is >=5 source-backed records from >=3 distinct tickers; otherwise noindex and excluded from sitemap. Unreviewed matches never contribute to this threshold. Existing stock indexability rules are unchanged.

No new live filings have been fetched in this release; verified terms remain the existing reviewed records. The new engine exposes them, not fictitious new review. Further manual/source verification is necessary for additional numerical values. Live SEC/GitHub/Netlify operation is not verified here.

## Validation
python -m unittest discover -s tests
python scripts/generate_stocks.py
hugo --gc --minify --cleanDestinationDir --panicOnWarning
python scripts/check_site.py public
node scripts/test_supply.cjs public
node scripts/test_market_research.cjs public
node scripts/check_interactions.cjs public

All existing 22 baseline URLs preserved (20 direct + 2 redirects). Initial v11 snapshot: 57 stock profiles; 101 HTML pages; 43 sitemap URLs, 58 noindex. New hubs: three indexable, four noindex. Search Console counts can differ from sitemap counts.
