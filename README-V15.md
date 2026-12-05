# V15 — Biotech catalyst and financing monitor

Apply the patch over v14 (copy its contents into your existing Git repository). Back up first. Full archive is for a clean installation, not overwriting your own newer posts or refreshed SEC records. No existing URL, redirect, sitemap policy, or deployment configuration is changed.

Open /research/biotech/ from Market Research or the listed stock profiles. Thirteen selected SEC issuers are linked to registry-reported primary completion dates, historical approved FDA submissions and dated SEC cash-runway/financing context where available. Exact normalized sponsor-name matching (ignoring punctuation, accents and final legal suffix) is deliberately restrictive; omissions are expected. A specific ImmunityBio/Altor application has an explicit FDA-documented relationship; no other affiliate is inferred. Dates are not guaranteed catalysts. No market prices, FDA decision predictions, scraping of commercial scanners, or paid API keys.

The hub is deliberately noindex and omitted from the sitemap during review. After inspecting source links, sponsor matches, dates, and coverage, change seo_noindex to false in content/research/biotech.md if it offers sufficiently useful original research. Do not remove existing sitemap from Google Search Console.

GitHub Actions → Refresh biotech registry research → Run workflow. It refreshes weekly (Sunday 14:15 UTC), commits only changed snapshot content, and shares concurrency with SEC refresh. Any failed request aborts the refresh without overwriting the last snapshot. No secrets are needed. Snapshot timestamp represents the last changed successful snapshot, not a heartbeat. Existing Netlify build serves precomputed research, without contacting external APIs on visitor requests.

Locally:
    python -m engine.biotech
    python -m unittest discover -s tests -v
    python scripts/generate_stocks.py
    hugo --gc --minify --cleanDestinationDir --panicOnWarning
    python scripts/check_site.py public
    hugo server --disableFastRender

ClinicalTrials.gov and Drugs@FDA are official public data sources; source names and original record links appear on the page. Actual versus estimated dates are shown as provided by the registry; trial completion is not result publication. FDA actions may be supplemental and are not necessarily new drug approvals. Sponsor names alone do not establish current ownership. This is research, not medical advice.
