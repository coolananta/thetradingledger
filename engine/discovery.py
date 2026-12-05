"""Bounded independent EDGAR discovery; financing activity is not market cap."""
import re
from datetime import date, timedelta
from urllib.error import HTTPError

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

def load_config(path):
    import json
    c=json.loads(path.read_text(encoding="utf-8"))
    for k,lo,hi in [('target_issuers',1,5000),('new_per_run',0,50),('refresh_per_run',1,100),('lookback_days',3,30),('manual_per_run',1,50)]:
        if type(c.get(k)) is not int or not lo<=c[k]<=hi: raise ValueError(f'Invalid {k}: expected {lo}–{hi}')
    if type(c.get('enabled')) is not bool: raise ValueError('enabled must be boolean')
    return c
