# V16 — Research navigation and presentation refresh
Apply over v15 only. This is a presentation-only patch, containing changed templates, two lightweight assets, a test, and this guide. It does not overwrite journal entries, data files, config, SEC workflows, or indexing flags. If you customized any included template, merge rather than replace it.

Biotech is now a dedicated main navigation entry, featured on home, Research and Tools. Its existing /research/biotech/ URL and noindex policy are unchanged. The research landing provides a compact destination directory, grouped supply trackers and expandable cross-stock screeners. Existing section anchors still work; deep links open their corresponding workspace. All source tables and filters remain available. The biotech monitor has a summary, milestone watchlist, expandable ticker records and a sources/coverage disclosure.

Preview locally:
    hugo server --disableFastRender
Validate:
    python scripts/generate_stocks.py
    python -m unittest discover -s tests -v
    hugo --gc --minify --cleanDestinationDir --panicOnWarning
    python scripts/check_site.py public
    node scripts/test_research_navigation.cjs public
    node scripts/test_market_research.cjs public

No new data subscription, URL migration, or sitemap resubmission required.
