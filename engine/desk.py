"""Dated disclosure activity, not market activity or verified live supply."""
from collections import Counter
from datetime import date, timedelta
from .supply import source_ok

def activity(profile, events, today):
    sec=profile.get('sec') or {}
    cik=sec.get('cik')
    rows=[r for r in events if cik and r.get('cik')==cik and source_ok(r.get('source'),cik) and r['date']<=today.isoformat()]
    # Unique filings, not transactions. Different groups may share a filing.
    months={}
    for r in rows:
        if r['date'] >= (today-timedelta(days=365)).isoformat():
            months.setdefault(r['date'][:7],set()).add(r['accession'])
    counts={}
    for days in (30,90,365):
        window=[r for r in rows if r['date'] >= (today-timedelta(days=days)).isoformat()]
        counts[str(days)]=len({r['accession'] for r in window})
    recent=sorted(rows,key=lambda r:(r['date'],r['id']),reverse=True)
    return dict(counts=counts, months=[dict(month=m,count=len(v)) for m,v in sorted(months.items())], recent=recent[:8], latest=recent[0]['date'] if recent else None,
                groups=dict(Counter(r['group'] for r in rows)), records=len(rows))
