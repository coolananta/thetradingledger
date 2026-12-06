"""Incremental, provenance-preserving SEC financing discovery. Standard library only.

Price matches are leads, never reviewed inventory. Full primary documents and
existing excerpt snapshots are deliberately distinguished. No market data.
"""
import argparse
import hashlib
import json
import os
import re
import time
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit
from urllib.error import HTTPError

from engine.sec import ROOT, CACHE, Client, Text, atomic

VERSION = 2
HISTORY_LIMIT = 60  # per issuer, newest distinct accession records
MAX_TERMS = 8
MAX_TOPICS = 7
MAX_AMOUNTS = 5
TOPICS = {
    "ATM": r"\bat[ -]the[ -]market (?:offering|sales|program|equity)|\bequity distribution agreement\b",
    "Equity line": r"\bequity (?:line of credit|purchase agreement)|\bcommitted equity financing\b|\bany market purchase agreement\b",
    "Warrants": r"\bwarrants?\b",
    "Convertible securities": r"\bconvertible (?:notes?|debt|preferred|debentures?)\b",
    "Offering": r"\b(?:registered direct offering|public offering|private placement|securities purchase agreement)\b",
    "Resale": r"\b(?:resale of|selling stockholders|selling shareholders)\b",
    "Reverse split": r"\breverse (?:stock|share) split\b",
}
# Deliberately narrow: explicit USD denomination and per-share wording.
PRICE = re.compile(
    r"\b(?P<label>exercise price|conversion price|(?:public )?offering price|purchase price)"
    r"\s+(?:of|is|was|equal to)\s+\$\s*(?P<value>\d{1,7}(?:,\d{3})*(?:\.\d{1,8})?)"
    r"\s+per\s+(?:(?:common|ordinary)\s+)?(?:share|ADS)\b", re.I
)
CONTEXT = {
    "exercise price": r"\bwarrants?\b",
    "conversion price": r"\b(?:convertible|conversion|notes?|debentures?|preferred)\b",
    "offering price": TOPICS["Offering"],
    "public offering price": TOPICS["Offering"],
    "purchase price": r"\b(?:offering|securities purchase agreement|private placement|common stock|ordinary shares)\b",
}


# The number is a literal disclosure reference, not a calculated balance.
AMOUNT_PATTERNS = {
    "Stated offering/program ceiling": r"\b(?:aggregate offering price|aggregate sales price|aggregate purchase price|aggregate offering amount|total commitment)\s+(?:of|is)\s+up to\s+\$\s*\d[\d,.]*(?:\s+(?:million|billion))?\b",
    "Reported sale wording": r"\b(?:sold|issued)\s+(?:a total of\s+|an aggregate of\s+)?\d[\d,]*\s+(?:shares|ADSs)\s+of\s+(?:our|its|the Company's)\s+(?:common stock|ordinary shares)\b",
    "Reported proceeds wording": r"\b(?:gross proceeds|net proceeds)\s+(?:of|were|was|totaled|totalled)\s+(?:approximately\s+)?\$\s*\d[\d,.]*(?:\s+(?:million|billion))?\b",
}

def load(path, fallback):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fallback

def clean(text):
    return re.sub(r"\s+", " ", text).strip()

def source_ok(url, cik, accession):
    if not isinstance(url, str) or not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession or ""):
        return False
    u = urlsplit(url)
    prefix = f"/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/"
    return (u.scheme == "https" and u.netloc == "www.sec.gov" and
            u.path.startswith(prefix) and len(u.path) > len(prefix) and
            not re.search(r"\.\.|%2e|%2f|%5c|\\", u.path, re.I) and not u.query and not u.fragment)

def valid_row(row, cik):
    try:
        date.fromisoformat(row["filed"])
        return all(source_ok(row[k], cik, row["accession"]) for k in ("url", "document"))
    except (ValueError, KeyError, TypeError):
        return False

def eligible(form):
    return form.startswith("424B") or form.removesuffix("/A") in {
        "S-1", "S-3", "F-1", "F-3", "8-K", "6-K", "10-Q", "10-K", "20-F", "40-F", "POS AM"
    }

def stage(form):
    base = form.removesuffix("/A")
    if form.startswith("424B"):
        return "Prospectus filing"
    if base in {"S-1", "S-3", "F-1", "F-3", "POS AM"}:
        return "Registration filing"
    if form == "EFFECT":
        return "Effectiveness notice"
    if form == "RW":
        return "Withdrawal request"
    if base in {"8-K", "6-K"}:
        return "Current report"
    return "Periodic report"

def context_excerpt(text, start, end, before=175, after=175):
    return text[max(0, start-before):min(len(text), end+after)].strip()

def extract(texts):
    """Retain exact matched wording, bounded context and original nominal price.
    No calculations, status inference, aggregation, or current-price comparison.
    """
    terms, topics, seen = [], {}, set()
    amounts, amount_seen = [], set()
    for raw in texts:
        text = clean(raw)
        for label, pattern in TOPICS.items():
            if label in topics:
                continue
            m = re.search(pattern, text, re.I)
            if m:
                topics[label] = {"topic": label, "excerpt": context_excerpt(text, m.start(), m.end(), 135, 190)}
        for m in PRICE.finditer(text):
            label = m["label"].lower()
            near = context_excerpt(text, m.start(), m.end(), 175, 125)
            if not re.search(CONTEXT[label], near, re.I):
                continue
            # Do not present a range endpoint, contingent cap/floor, or equity award as a simple price.
            if re.search(r"\b(?:stock options?|option awards?|outstanding options|equity incentive plans|weighted average|employee|not less than|not more than|at least|up to|range of|minimum|maximum|hypothetical|assumed|illustrative|estimated|subject to adjustment)\b", near, re.I):
                continue
            try:
                value = Decimal(m["value"].replace(",", ""))
            except InvalidOperation:
                continue
            if value <= 0 or value > 1000000:
                continue
            normalized = format(value, "f")
            key = (label, normalized, "ADS" if m.group(0).lower().endswith("ads") else "share")
            if key in seen:
                continue
            seen.add(key)
            terms.append({"kind": label, "price": normalized, "unit": key[2],
                          "match": m.group(0), "excerpt": near})
            if len(terms) >= MAX_TERMS:
                break
        if len(amounts) < MAX_AMOUNTS:
            for label, pattern in AMOUNT_PATTERNS.items():
                for m in re.finditer(pattern, text, re.I):
                    near = context_excerpt(text, m.start(), m.end(), 160, 150)
                    if not any(re.search(TOPICS[k], near, re.I) for k in ("ATM", "Equity line", "Offering", "Warrants", "Convertible securities")):
                        continue
                    if re.search(r"\b(?:hypothetical|illustrative|assumed|assuming|would have)\b", near, re.I):
                        continue
                    match = m.group(0)
                    key = (label, match.lower())
                    if key in amount_seen:
                        continue
                    amount_seen.add(key)
                    amounts.append({"kind": label, "match": match, "excerpt": near})
                    if len(amounts) == MAX_AMOUNTS:
                        break
                if len(amounts) == MAX_AMOUNTS:
                    break
    return terms[:MAX_TERMS], list(topics.values())[:MAX_TOPICS], amounts

def parse_primary(raw):
    parser = Text()
    parser.feed(raw.decode("utf-8", "replace"))
    parser.close()
    text = clean(" ".join(parser.parts))
    if len(text) < 300 or re.search(r"Your Request Originates from an Undeclared Automated Tool|Request Rate Threshold Exceeded|SEC.gov \| Your Request", text[:2000], re.I):
        raise ValueError("Primary document not readable")
    return extract([text])

def record(row, coverage, terms=(), topics=(), amounts=()):
    return {**{k: row.get(k, "") for k in ("accession", "filed", "form", "file_number", "url", "document")},
            "stage": stage(row["form"]), "coverage": coverage, "terms": list(terms), "topics": list(topics), "amounts": list(amounts)}

def cached(url):
    p = CACHE / hashlib.sha256(url.encode()).hexdigest()
    return p.read_bytes() if p.exists() else None

def assemble(root=ROOT, client=None, budget=0, seconds=180):
    """Refresh current metadata and retain successful historical primary extracts.
    SEC request failure leaves prior evidence intact. New source records rotate
    by issuer, with newer prospectuses first. Offline builds never fetch.
    """
    out = root / "data/financing"
    snapshots = []
    for path in sorted((root / "data/sec").glob("*.json")):
        s = load(path, {})
        if not re.fullmatch(r"[A-Z0-9.-]{1,12}", str(s.get("ticker", ""))) or not s.get("cik"):
            continue
        ticker = s["ticker"]
        path_out = out / (ticker.lower() + ".json")
        prior = load(path_out, {})
        records = {}
        if prior.get("cik") == s["cik"] and prior.get("version") == VERSION:
            records = {r["accession"]: r for r in prior.get("records", []) if valid_row(r, s["cik"])}
        intelligence = load(root / "static/intelligence" / (ticker.lower()+".json"), {})
        snippets = {}
        if intelligence.get("cik") == s["cik"]:
            snippets = {r["accession"]: r for r in intelligence.get("documents", []) if valid_row(r, s["cik"])}
        active = {r["accession"]: r for r in s.get("filings", []) if valid_row(r, s["cik"])}
        # Include still-valid archived excerpt sources; never accept cross-issuer data.
        candidates = {**snippets, **active}
        pending = []
        for acc, row in sorted(candidates.items(), key=lambda kv: (kv[1]["filed"], kv[0]), reverse=True):
            existing = records.get(acc)
            if not eligible(row["form"]):
                records.setdefault(acc, record(row, "metadata"))
                continue
            if existing and existing["coverage"] == "primary":
                continue
            raw = cached(row["document"]) if root == ROOT else None
            if raw:
                try:
                    terms, topics, amounts = parse_primary(raw)
                    records[acc] = record(row, "primary", terms, topics, amounts)
                    continue
                except (ValueError, UnicodeError):
                    pass
            doc = snippets.get(acc)
            if doc and (not existing or existing["coverage"] == "metadata"):
                terms, topics, amounts = extract([x.get("excerpt", "") for x in doc.get("financing", [])])
                records[acc] = record(row, "excerpt", terms, topics, amounts)
            else:
                records.setdefault(acc, record(row, "metadata"))
            if acc in active:
                pending.append(row)
        # Prioritize recent prospectuses, then current reports, then periodic/registration.
        def priority(r):
            return (r["form"].startswith("424B"), r["form"].removesuffix("/A") in {"8-K", "6-K"}, r["filed"], r["accession"])
        pending.sort(key=priority, reverse=True)
        snapshots.append((s, path_out, prior, records, pending))
    # Round robin across issuers, fewest previously processed primary sources first.
    snapshots.sort(key=lambda x: (
        not bool(x[4] and (date.today() - date.fromisoformat(x[4][0]["filed"])).days <= 14),
        sum(r["coverage"] == "primary" for r in x[3].values()), x[0]["ticker"]))
    attempts = failures = 0
    stop = False
    deadline = time.monotonic() + seconds
    while client and attempts < budget and time.monotonic() < deadline:
        progress = False
        for s, _, _, records, pending in snapshots:
            if not pending or attempts >= budget or time.monotonic() >= deadline:
                continue
            row = pending.pop(0)
            attempts += 1
            progress = True
            try:
                terms, topics, amounts = parse_primary(client.get(row["document"], 86400*30))
                records[row["accession"]] = record(row, "primary", terms, topics, amounts)
            except Exception as e:  # a failed network/document fetch must not erase evidence
                failures += 1
                print(f"Financing source unavailable: {s['ticker']} {row['accession']} ({type(e).__name__})", flush=True)
                if isinstance(e, HTTPError) and e.code in (403, 429):
                    stop = True
                    break
                if failures >= 4 and failures == attempts and not (isinstance(e, HTTPError) and e.code == 404):
                    stop = True
                    break
        if not progress or stop:
            break
    totals = {"issuers": 0, "primary": 0, "excerpt": 0, "metadata": 0, "terms": 0, "attempts": attempts, "failures": failures}
    for s, path, prior, records, _ in snapshots:
        rows = sorted(records.values(), key=lambda r: (r["filed"], r["accession"]), reverse=True)[:HISTORY_LIMIT]
        counts = {k: sum(r["coverage"] == k for r in rows) for k in ("primary", "excerpt", "metadata")}
        term_count = sum(len(r["terms"]) for r in rows)
        topic_names = sorted({t["topic"] for r in rows for t in r["topics"]})
        latest = next((r["filed"] for r in rows if r["terms"] or r["topics"] or r["amounts"]), "")
        result = {"version": VERSION, "ticker": s["ticker"], "cik": s["cik"], "company": s["company"],
                  "snapshot_checked_at": s["checked_at"], "counts": counts, "term_count": term_count,
                  "topics": topic_names, "latest_evidence": latest, "amount_count": sum(len(r["amounts"]) for r in rows), "records": rows}
        if result != prior:
            atomic(path, result)
        totals["issuers"] += 1
        totals["terms"] += term_count
        for k in counts:
            totals[k] += counts[k]
    return totals

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--online", action="store_true")
    p.add_argument("--budget", type=int, default=48)
    p.add_argument("--seconds", type=int, default=180)
    a = p.parse_args()
    if not 0 <= a.budget <= 60 or not 0 <= a.seconds <= 600:
        p.error("budget must be 0–60; seconds 0–600")
    client = Client(os.environ.get("SEC_USER_AGENT", "")) if a.online else None
    print(json.dumps(assemble(client=client, budget=a.budget, seconds=a.seconds), sort_keys=True))

if __name__ == "__main__":
    main()
