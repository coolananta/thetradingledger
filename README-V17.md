# Trading Ledger v17 — Complete financing intelligence and reference maps

## Install
This cumulative release supports **v16 with the UTF-8 fix or the original v17 financing patch**. No need to install the earlier v17 ZIP first. It preserves posts, existing SEC snapshots, reviewed-financing data, and existing finance archive records. It makes no changes to taxonomy, canonical policy, sitemap policy, hosting, or market-data licensing.

1. Back up or commit the current repository. Extract the ZIP **outside** the Git repository (for example Downloads\ledger-v17-complete).
2. In PowerShell, from the actual Git repository containing hugo.toml:

```powershell
python "$env:USERPROFILE\Downloads\ledger-v17-complete\apply_v17.py" . --check
python "$env:USERPROFILE\Downloads\ledger-v17-complete\apply_v17.py" .
python scripts\generate_stocks.py
python -m unittest discover -s tests -v
hugo --gc --minify --cleanDestinationDir --panicOnWarning
python scripts\check_site.py public
node scripts\test_reference_map.cjs public
hugo server
```

3. Preview /research/financing-intelligence/, /stocks/nxl/, /stocks/clro/, /stocks/fcuv/ and /stocks/veee/. Scroll to Financing reference levels. Try the optional quote comparison and NXL variable-price formula. No market quote is necessary to see the maps.
4. Ctrl+C to stop preview. Inspect git status and git diff; then git add ., git commit -m "Complete financing intelligence and reference maps", git push.
5. GitHub Actions > Refresh SEC disclosures > Run workflow on the default branch. Existing SEC_USER_AGENT is sufficient. No new API key or paid data plan is needed. Verify Actions/Netlify logs.

If the application preflight reports a conflicting file, it changes nothing. Do not replace the entire repository. Send the reported paths/error for a tailored merge. If a source registry or archive seed already exists it is preserved. Re-running the installer is safe.

## What visitors get
- Financing directory, watchlist filtering (local only), latest archived prospectus/registration radar, filing evidence boards, and reference maps on existing stock pages.
- Numerically spaced price ruler plus ordered reviewed price ladder with dated status, instrument, reporting basis, original disclosed amount, adjustment audit trail and SEC source.
- Explicit separation of reported outstanding instruments, historical issuance/exercise, proposed transactions and cancelled/expired instruments. No assumption about current outstanding amounts or current trading.
- Separate reviewed but non-comparable prices (e.g., units, assumed conversion prices, prefunded residual exercise prices), and nominal automatic price leads grouped by value/phrase/unit with their source passages; they never enter the comparable ruler.
- Optional price entered by the visitor, then explicit share-basis confirmation, enables arithmetic distances and a quote marker. Quotes are not fetched or stored. No signals, support/resistance claims or capacity figures.
- Variable-price disclosure formulas, initially the NXL AMPA alternatives (92% of lowest daily VWAP during the preceding three business days or 97% of lowest traded price during the preceding business day). Optional scenario calculations are illustrations, not executable prices, and these terms may no longer apply.
- Initial source-reviewed map enrichment based on cached primary filings: CLRO's cancelled $5 warrants, conditional $9 strike, historical $4 placement and $6.008 conversion; FCUV's fully exercised Series A versus dated outstanding Series B at the same $13.32; VEEE's $14.06 March offering. These enrich the maps without rewriting your reviewed-financing.json.

## The data pipeline
The existing Refresh SEC disclosures workflow runs the financing engine online with up to 48 additional document attempts per run, using the existing user-agent and pacing. It preserves successful archived evidence when requests fail. Python generation runs deterministically without external requests; Hugo renders the maps server-side. New SEC-covered stocks receive a map automatically. The archive is bounded at 60 newest accessions per issuer. New primary or excerpt price matches remain unreviewed; metadata-only records imply coverage gaps, not absence.

`engine/reference_map.py` generates `data/reference-maps/<ticker>.json` automatically after the financing engine. The workflow commits this derived data plus financing evidence. It validates SEC CIK/accession identity. `data/reference-map-reviews.json` is the **source-reviewed registry**:
- Each issuer has its SEC CIK, reviewed completed split events (effective date, old/new shares, source and proof), reviewed price-basis entries keyed by instrument ID (specific source, original price, unit and basis date), extra reviewed instrument rows, and optional variable terms.
- Each new reviewed split event after a price's verified basis is applied automatically as old/new. Earlier splits already reflected in retrospectively adjusted prices are not applied again. A forward split uses the same ratio convention. Unknown, proposed or conflicting actions must not be applied.
- Automatic reverse-split mentions are exposed in the audit trail as review leads, never assumed effective. The chain is the latest **known reviewed** basis, not guaranteed complete or current. Manual source review before adding a completed split is intentional. Do not infer a live split-adjusted price or current outstanding warrant count from the engine.
- Record new reviewed instrument statuses only after reviewing disclosure and exhibits. Do not add up repeated nominal price references or overlapping instruments. The source-linked records are historical disclosures, not legal or trading advice.

SEC filings are dated and sometimes preliminary. Complex exhibits, PDFs and tables may not be processed. The scoped archive and extractor are incomplete; no live stock prices, float, capacity, issuance or stock-selling feeds are present. The optional comparison and formulas require no new data subscriptions, storage or tracking. The product uses lightweight CSS, SVG and vanilla JavaScript, no external chart library.

## Validation
Build tested on Hugo extended 0.170.1. 58 Python tests, existing DOM/controller, calculator, scanner and site regression checks, plus reference-map tests for quote/basis gate, marker, formulas, CIK identity, split arithmetic, duplicate instruments, and no double adjustments. Local baseline and complete build have the same 54 sitemap URLs; 57 rendered stock pages. Initial visible map dataset: 16 reviewed priced records (13 common-share known basis), 27 grouped automatic price leads from 37 original matches. 17 primary documents across nine issuers in archive. The live data may differ. New workspace remains noindex/follow; no existing page indexing rule is changed. Local browser screenshot verification could not be completed because the installed Chromium executable is missing. No live GitHub/Netlify deployment or authenticated SEC fetch was performed.

## After deployment
For the next 4–6 weeks, prioritize source quality, periodic review of split/financing terms and original journal posts rather than features. Monitor Search Console impressions, clicks and query performance. The workspace is analytically useful but not equivalent to a live market data or issuer instrument inventory subscription; assess actual visitor usage before additional spending.
