# Trading Ledger Intelligence v13 — Small-cap intelligence desk

## Upgrade
Use the v13 patch over your existing v12 repository (after backup); it contains only changed templates, code, tests, and a generated desk summary. It does not overwrite journal posts, SEC snapshots, historical archive, reviewed data, configuration, or the About page. If your workflow was customized, merge the added validation and staging lines instead of overwriting it. The full ZIP is a standalone copy of the available v12 source plus v13; avoid replacing a production database that has grown since that snapshot.

Run:
    python scripts/generate_stocks.py
    hugo server --disableFastRender

Open http://localhost:1313/tools/intelligence-desk/ and http://localhost:1313/stocks/nxl/.
Netlify already runs the generator. Existing refresh workflow now generates and commits the desk data. No new API key, paid subscription, or sitemap resubmission required.

## What's new
- Unified, searchable disclosure activity desk with 30/90/365-day windows and direct stock, dilution and catalyst investigations.
- Stock pages show source-reviewed financing instruments, disclosed quantities, status and date, sorted nominal reference price ladder, monthly distinct archived filing counts, and source-linked recent archive events.
- Existing reported cash and historical-burn runway cards remain intact; underlying evidence, rather than inferred real-time supply, is shown.
- Corrected Hugo hyphenated data references for existing supply and historical dashboards, so previously missing summaries render.
- Optional provider-hosted TradingView US market-movers widget on the desk (click to load); external links to premarket gainers, active premarket issues, gaps, session most active and exchange halt page. The widget is not a premarket-only scanner; it may be delayed and include large caps. The live third-party widget itself has not been verified from this environment. Provider terms and attribution apply. No scraping, copied quotes, licensing bypass or redistribution by our data engine. An actual integrated premarket gap/volume feed still needs explicit data rights and a provider API. The historical research license gate remains unchanged.
- New desk is noindex while it is a utility; prior stock SEO policy, canonical URLs, sitemap and redirects unchanged.

## Data boundaries
Archive activity counts distinct accession numbers per issuer, not deals, share sales, price/volume activity, or a complete filing census. Review terms retain their original basis and do not imply outstanding today. Missing source-reviewed data is explicitly labelled; the reference ladder is not a split-normalized price chart or resistance prediction. Daily SEC refresh is not live disclosure monitoring. No current float is inferred.
