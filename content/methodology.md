---
title: Stock research methodology
description: How Trading Ledger historical stock research is compiled and what its limitations are.
---
Stock research pages are generated from structured, editorially selected observations in our trading journal. Every page links to its originating article and states the observation date. Figures are historical and have not been independently revalidated.

Reported float is distinct from outstanding shares. Turnover is volume divided by the corresponding estimated float and does not count unique shares. Financing reference levels are historical terms; registration does not establish that securities have been issued, and an offering limit is not remaining capacity. Split-adjusted terms are labeled where known. Unknown or unreviewed values are omitted rather than assumed to be zero.

Before using a historical observation, check subsequent corporate disclosures on [SEC EDGAR](https://www.sec.gov/search-filings), corporate actions and licensed market data. We do not provide live quotes, personalized recommendations or predictions on these pages.

## SEC disclosure pipeline

The engine resolves ticker symbols to SEC issuer identifiers (CIKs), retrieves issuer submissions and Company Facts, and preserves source accession numbers and retrieval timestamps. It uses the issuer-level DEI common-stock-shares-outstanding fact where available; ambiguous same-date facts are omitted. Values are raw disclosures and may reflect different split bases or share classes. No change is attributed to dilution without reviewing corporate actions and filings.

Recent financing-related filing metadata is displayed directly. A separate, non-public keyword extraction queue identifies candidate financing language for human review. Mention of a financing instrument does not establish its current existence, remaining capacity, or actual issuance. Matching registration file numbers can identify related EFFECT notices but do not certify ongoing effectiveness. Only explicitly reviewed instrument records can be promoted to the reviewed table. The original journal references are separately identified.

The calculator models incremental issuance on a consistent share basis. Share-count expansion equals additional shares divided by existing shares. Existing holder ownership dilution equals additional shares divided by post-issuance shares, assuming unchanged investor holdings. Never sum overlapping registration, warrant or financing quantities without examining their relationships.

Registration lifecycle groups use the exact nonempty SEC registration file number (333-series). The latest observed document date is displayed; effectiveness and withdrawal notices are treated as evidence requiring review, never as live financing status. The captured filing window may omit initial registrations, amendments or termination documents.

## Financial and corporate-event research

Company Facts USD concepts are selected by exact XBRL tag and valid periodic filing. Conflicting facts from the same filing date are excluded. Cash-flow charts compare reporting durations within seven days; they do not mix quarterly and year-to-date flows. Reported proceeds and financing cash flow may overlap and are not summed. Source periods and filing links accompany every figure. Working capital is current assets minus current liabilities with the same period end; cash coverage is cash divided by current liabilities. The simple runway estimate divides cash by historical monthly operating cash outflow from a matching end date. It is not a prediction; debt maturities, investing and future cash flows are not modeled.

The event history uses SEC item classifications when available. Primary-document language is grouped by exact accession and category, with duplicate excerpts removed; it does not establish instrument identity, current capacity or actual issuance. Separately reviewed corporate actions are linked to their original filings. Split-adjusted data are shown only when the issuer explicitly identifies the basis. No automatic split reconciliation is asserted for raw share history. Financial facts that cannot be extracted reliably remain unknown.

Stock profiles with enough source-linked history and reviewed numeric financing records are eligible for indexing. Other profiles remain accessible, with noindex until sufficient reviewed evidence is added.
