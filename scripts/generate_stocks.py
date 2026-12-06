"""Generate Hugo stock pages from reviewed research; no paid services required."""
import json
import re
import sys
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.analytics import review_reference
from engine.lifecycle import registration_timelines
from engine.seo import apply_stock_policy
reviewed = json.loads((ROOT / "data/reviewed-financing.json").read_text(encoding="utf-8"))
for ticker, instruments in reviewed.items():
    ids = [review_reference(r)["id"] for r in instruments]
    if len(ids) != len(set(ids)): raise ValueError(f"Duplicate instrument ID for {ticker}")
research = json.loads((ROOT / "data/profile-research.json").read_text(encoding="utf-8"))
context = json.loads((ROOT / "data/reviewed-context.json").read_text(encoding="utf-8"))
journal_path = ROOT / "data/journal-universe.json"
journal = json.loads(journal_path.read_text(encoding="utf-8")).get("entries", {}) if journal_path.exists() else {}
def enrich(meta):
    ticker = meta["ticker"]
    sec = meta.get("sec", {})
    profile = research.get(ticker, {})
    if sec and profile.get("cik") == sec.get("cik"):
        meta["profile"] = profile
    events = context.get(ticker, [])
    for event in events:
        date.fromisoformat(event["date"])
        src = urlsplit(event["source"])
        if src.scheme != "https" or src.netloc != "www.sec.gov" or not src.path.startswith("/Archives/edgar/data/"):
            raise ValueError("Invalid reviewed context source")
    meta["reviewed_context"] = events
    entry = journal.get(ticker,{})
    if entry.get("status") == "validated" and sec and entry.get("cik") == sec.get("cik"):
        meta["journal_posts"] = [r["post"] for r in entry.get("posts",[])]
    return apply_stock_policy(meta)

records = json.loads((ROOT / "data/stock-research.json").read_text(encoding="utf-8"))
out = ROOT / "content/stocks"
out.mkdir(exist_ok=True)
seen = set()
for r in records:
    ticker = r["ticker"]
    if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}", ticker) or ticker in seen:
        raise ValueError(f"Invalid/duplicate ticker: {ticker}")
    seen.add(ticker)
    date.fromisoformat(r["date"])
    post = r["post"]
    if not re.fullmatch(r"[a-z0-9-]+", post) or not any(p.is_file() for p in [ROOT / "content/posts" / (post + ".md"), ROOT / "content/posts" / post / "index.md"]):
        raise ValueError(f"Missing source post: {post}")
    if not r["observations"] or not r["catalyst"] or not isinstance(r["float"], int) or r["float"] <= 0:
        raise ValueError(f"Incomplete record: {ticker}")
    meta = dict(title=f"{ticker} stock research: float, catalyst and trading history",
                description=f"Historical {ticker} stock research from {r['date']}: {r['catalyst']}",
                date=r["date"], ticker=ticker, float_estimate=r["float"],
                catalyst=r["catalyst"], observations=r["observations"],
                financing=r["financing"], source_post=f"/posts/{post}/",
                editorial_status="Historical journal snapshot; not independently verified or live.")
    snapshot = ROOT / "data/sec" / (ticker.lower() + ".json")
    if snapshot.exists():
        sec = json.loads(snapshot.read_text(encoding="utf-8"))
        if sec["ticker"] != ticker: raise ValueError("Snapshot ticker mismatch")
        meta["sec"] = sec
        meta["registration_timelines"] = registration_timelines(sec["filings"])
    meta["reviewed_financing"] = [review_reference(x) for x in reviewed.get(ticker, [])]
    meta["reference_prices"] = [{"label":x["label"],"price":float(x["value"].split("/")[0].replace("$",""))} for x in r["financing"] if re.fullmatch(r"\$[0-9]+(?:\.[0-9]+)?/share",x["value"])]
    if ticker == "NXL" and meta["reviewed_financing"]: meta["reference_prices"] = [] # reviewed NXL prices supersede the two matching journal references
    meta["reference_prices"] += [{"label":x["label"],"price":float(x["price"])} for x in meta["reviewed_financing"] if x.get("price") is not None]
    target = out / (ticker.lower() + ".md")
    target.write_text(json.dumps(enrich(meta), indent=2, ensure_ascii=False) + "\n\n", encoding="utf-8")
# SEC-only records: publish only if the issuer has verifiable dated share facts and filings.
for snapshot in sorted((ROOT / "data/sec").glob("*.json")):
    sec = json.loads(snapshot.read_text(encoding="utf-8"))
    ticker = sec["ticker"]
    if ticker in seen: continue
    if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}",ticker):raise ValueError("Invalid SEC ticker")
    entry = journal.get(ticker,{})
    journal_validated = entry.get("status") == "validated" and entry.get("cik") == sec["cik"] and bool(entry.get("posts"))
    # Sparse journal issuers remain accessible and noindex, but never create empty pages.
    if (len(sec["shares_history"]) < 2 or len(sec["filings"]) < 3) and not (journal_validated and sec["filings"]): continue
    observed_date = sec["shares_history"][-1]["asof"] if sec["shares_history"] else sec["filings"][0]["filed"]
    meta = dict(title=f"{ticker} stock research: SEC filings and reported shares outstanding",
                description=f"{sec['company']} ({ticker}): dated SEC share-count disclosures and recent financing-related filings.",
                ticker=ticker, date=observed_date, sec=sec,
                editorial_status="SEC disclosure snapshot; not live data or a verified active financing inventory.",
                reviewed_financing=[review_reference(x) for x in reviewed.get(ticker,[])],
                registration_timelines=registration_timelines(sec["filings"]),
                reference_prices=[])
    meta["reference_prices"]=[{"label":x["label"],"price":float(x["price"])} for x in meta["reviewed_financing"] if x.get("price") is not None]
    seen.add(ticker)
    (out/(ticker.lower()+".md")).write_text(json.dumps(enrich(meta),indent=2,ensure_ascii=False)+"\n\n",encoding="utf-8")
# Remove only stale generator-owned records (never hand-authored pages).
for p in out.glob("*.md"):
    if p.stem == "_index" or p.stem.upper() in seen: continue
    try:
        data, _ = json.JSONDecoder().raw_decode(p.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        continue
    if data.get("editorial_status") in ("Historical journal snapshot; not independently verified or live.", "SEC disclosure snapshot; not live data or a verified active financing inventory."):
        p.unlink()
print(f"Generated {len(seen)} stock research pages.")

# Keep the supply research hubs synchronized with the generated stock universe.
from scripts.generate_supply import main as generate_supply
generate_supply()

from scripts.generate_historical import main as generate_historical
generate_historical()

from scripts.generate_desk import main as generate_desk
generate_desk()

# Offline, deterministic financing workspace rebuild. Never requests SEC here.
from engine.financing import assemble as generate_financing
print("Financing evidence:", generate_financing())
from engine.reference_map import generate as generate_reference_maps
generate_reference_maps()
