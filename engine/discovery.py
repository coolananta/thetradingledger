"""Bounded independent EDGAR discovery; financing activity is not market cap."""
import re
import time
from datetime import date, timedelta
from urllib.error import HTTPError, URLError

FORMS={'S-1':5,'F-1':5,'S-3':4,'F-3':4,'EFFECT':3,'8-K':1,'6-K':1}
def weight(form):
    form=form.removesuffix('/A')
    return 5 if form.startswith('424B') else FORMS.get(form,0)

def index_rows(raw, day):
    for line in raw.decode('latin-1').splitlines():
        parts=line.split('|')
        if len(parts)!=5: continue
        cik,company,form,filed,path=parts
        if not cik.isdigit() or filed!=day.isoformat() or not weight(form): continue
        if not re.fullmatch(r'edgar/data/\d+/\d{10}-\d{2}-\d{6}\.txt',path): continue
        yield int(cik),form,filed

def scan(client,today,days):
    events={}
    available=0
    for offset in range(1,days+1):
        day=today-timedelta(days=offset)
        if day.weekday()>=5: continue
        url=f'https://www.sec.gov/Archives/edgar/daily-index/{day.year}/QTR{(day.month-1)//3+1}/master.{day:%Y%m%d}.idx'
        try: raw=client.get(url,86400)
        except HTTPError as e:
            if e.code==404: continue # holidays / not yet published
            raise
        available+=1
        for cik,form,filed in index_rows(raw,day):
            entry=events.setdefault(cik,{'score':0,'latest':filed,'forms':set()})
            entry['score']=max(entry['score'],weight(form))
            entry['latest']=max(entry['latest'],filed)
            entry['forms'].add(form)
    if not available: raise RuntimeError('No daily EDGAR indexes available; discovery cannot be verified')
    return events

def plan(lookup,snapshots,events,attempts,today,config):
    # Auto-onboard precisely one symbol per issuer. Do not infer the share class.
    by_cik={}
    for ticker,ids in lookup.items():
        if len(ids)==1 and re.fullmatch(r'[A-Z][A-Z0-9.-]{0,9}',ticker):
            by_cik.setdefault(next(iter(ids)),[]).append(ticker)
    existing_ciks={s['cik'] for s in snapshots.values()}
    eligible=[]
    for cik,event in events.items():
        symbols=by_cik.get(cik,[])
        if len(symbols)!=1 or cik in existing_ciks or event['score']<3: continue
        t=symbols[0]
        if t in snapshots: continue
        prior=attempts.get(t,{})
        if prior.get('cik')==cik and prior.get('retry_after','')>today.isoformat(): continue
        eligible.append((t,cik,event))
    eligible.sort(key=lambda x:(-x[2]['score'],-date.fromisoformat(x[2]['latest']).toordinal(),x[0]))
    remaining=max(0,config['target_issuers']-len(existing_ciks))
    auto=eligible[:min(remaining,config['new_per_run'])]
    # Half oldest-first guarantees rotation even when frequently-filing names dominate.
    valid=[t for t,s in snapshots.items() if lookup.get(t)=={s['cik']}]
    oldest=lambda t: (snapshots[t].get('checked_at',''),t)
    n=config['refresh_per_run']
    refresh=sorted(valid,key=oldest)[:(n+1)//2]
    hot=sorted((t for t in valid if t not in refresh),key=lambda t:(-events.get(snapshots[t]['cik'],{}).get('score',0),oldest(t)))
    refresh += hot[:max(0,n-len(refresh))]
    return auto,refresh


# The SEC submissions API is a documented, independent data source. Do not
# retry or work around a denied daily-index endpoint. Sample a bounded rotating
# set of eligible identities instead, with the same financing-form rule.
def scan_submissions(client, today, days, lookup, snapshots, attempts, cursor="", budget=60, seconds=120):
    from bisect import bisect_right
    from datetime import date, timedelta
    by_cik={}
    for ticker, ids in lookup.items():
        if len(ids)==1 and re.fullmatch(r'[A-Z][A-Z0-9.-]{0,9}',ticker):
            by_cik.setdefault(next(iter(ids)),[]).append(ticker)
    existing={s['cik'] for s in snapshots.values()}
    candidates=sorted((symbols[0],cik) for cik,symbols in by_cik.items()
        if len(symbols)==1 and cik not in existing and symbols[0] not in snapshots
        and not (attempts.get(symbols[0],{}).get('cik')==cik
                 and attempts.get(symbols[0],{}).get('retry_after','')>today.isoformat()))
    symbols=[t for t,_ in candidates]
    start=bisect_right(symbols,cursor)
    ordered=candidates[start:]+candidates[:start]
    stats={'checked':0,'matched':0,'failed':0,'cursor':cursor,'error':None}
    deadline=time.monotonic()+seconds
    consecutive_failures=0
    events={}
    cutoff=today-timedelta(days=days)
    # Budget is a request-attempt limit; the shared SEC client enforces pacing.
    for ticker,cik in ordered[:budget]:
        if time.monotonic()>=deadline:
            stats['time_budget_reached']=True
            break
        stats['cursor']=ticker
        stats['checked']+=1
        try:
            sub=client.js(f'https://data.sec.gov/submissions/CIK{cik:010d}.json')
            consecutive_failures=0
            if int(sub['cik'])!=cik or ticker not in sub.get('tickers',[]):
                continue
            exchanges={str(x).upper() for x in sub.get('exchanges',[])}
            if not exchanges.intersection({'NASDAQ','NYSE','NYSE AMERICAN','NYSE ARCA','NYSE MKT','CBOE','CBOE BZX'}):
                continue
            if str(sub.get('sic','')) in {'6770','6722','6726','6732','6733'} or sub.get('entityType') in {'investment company','other'}:
                continue
            recent=sub['filings']['recent']
            forms=set();latest='';score=0
            for form,filed in zip(recent['form'],recent['filingDate']):
                day=date.fromisoformat(filed)
                w=weight(form)
                if cutoff<=day<=today and w>=3:
                    forms.add(form);latest=max(latest,filed);score=max(score,w)
            if forms:
                events[cik]={'score':score,'latest':latest,'forms':forms}
        except (HTTPError,URLError,TimeoutError,RuntimeError,ValueError,KeyError,TypeError) as e:
            stats['failed']+=1
            consecutive_failures+=1
            stats['error']=str(e)[:200]
            # A denial or rate-limit on the independent API means stop. Do
            # not rotate IPs, hosts or credentials to defeat access controls.
            if isinstance(e,HTTPError) and e.code in (403,429):
                stats['stopped']=True
                stats['access_denied']=True
                break
            # Stop on a service-wide communications failure rather than
            # repeatedly retrying hundreds of issuers.
            if consecutive_failures>=4:
                stats['stopped']=True
                break
    stats['matched']=len(events)
    return events,stats

def load_config(path):
    import json
    c=json.loads(path.read_text(encoding="utf-8"))
    for k,lo,hi in [('target_issuers',1,5000),('new_per_run',0,50),('refresh_per_run',1,100),('lookback_days',3,30),('manual_per_run',1,50)]:
        if type(c.get(k)) is not int or not lo<=c[k]<=hi: raise ValueError(f'Invalid {k}: expected {lo}–{hi}')
    if type(c.get('enabled')) is not bool: raise ValueError('enabled must be boolean')
    return c
