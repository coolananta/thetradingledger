"""Point-in-time SEC event archive and conservative daily OHLC event study."""
from collections import Counter, defaultdict
from datetime import date
from bisect import bisect_right
from statistics import median, mean
import math, re
from engine.supply import source_ok

HORIZONS=(1,5,10,20)
GROUPS={'effect':'Effectiveness notices','prospectus':'Prospectus filings','registration':'Registration filings','offering':'Reviewed offering disclosures','reverse-split':'Reviewed reverse-split disclosures','warrant':'Reviewed warrant disclosures','convertible':'Reviewed convertible disclosures','atm':'Reviewed ATM/equity-line disclosures'}

def archive(profiles, previous):
    # Preserve older observed accession-level evidence even when rolling snapshots age out.
    events={e['id']:e for e in previous}
    for p in profiles:
        sec=p.get('sec') or {}; cik=sec.get('cik'); ticker=p['ticker']
        if not cik:continue
        filings={f['accession'].replace('-',''):f for f in sec.get('filings',[])}
        def add(group,f,detail,source):
            if not source_ok(source,cik):return
            try:date.fromisoformat(f['filed'])
            except (ValueError,TypeError):return
            key=f"{cik}:{f['accession']}:{group}"
            events.setdefault(key,dict(id=key,cik=cik,ticker=ticker,date=f['filed'],group=group,form=f['form'],detail=detail,source=source,accession=f['accession']))
        for f in filings.values():
            form=f['form']
            if form=='EFFECT':add('effect',f,'Notice of effectiveness; not proof of issuance.',f['url'])
            elif form.startswith('424B'):add('prospectus',f,'Prospectus filing; not proof of a completed offering.',f['url'])
            elif form.removesuffix('/A') in {'S-1','S-3','F-1','F-3'}:add('registration',f,'Registration filing or amendment.',f['url'])
        # For reviewed facts use the filing publication date, never the as-of or effective date.
        for r in p.get('reviewed_financing',[])+p.get('reviewed_context',[]):
            src=r.get('source','')
            match=re.search(r'/([0-9]{18})/',src)
            f=filings.get(match.group(1)) if match else None
            if not f:continue # no verified filing-date anchor
            k=r.get('kind',r.get('category','')).lower()
            for group,terms in {'offering':['offering'],'reverse-split':['reverse split'],'warrant':['warrant'],'convertible':['convertible'],'atm':['atm','equity purchase agreement']}.items():
                if any(term in k for term in terms):add(group,f,r.get('label',r.get('detail','')),src)
    return sorted(events.values(),key=lambda e:(e['date'],e['id']))

def study(events,sessions,bars,cutoff):
    """Start on the first exchange session strictly after the SEC filing date.
    Use fixed calendar session positions, never next available ticker bar."""
    sessions=sorted(set(s for s in sessions if s<=cutoff))
    rows=[]; stats={g:{h:{'eligible':0,'overlap':0,'immature':0,'missing':0,'values':[]} for h in HORIZONS} for g in GROUPS}
    last={}; same=set()
    for e in sorted(events,key=lambda e:(e['date'],e['id'])):
        if e['date']>cutoff:continue
        group=e['group']; key=(e['cik'],group); daykey=(*key,e['date'])
        if daykey in same:continue
        same.add(daykey)
        start=bisect_right(sessions,e['date'])
        # If the session calendar begins after the filing, the true anchor is unproven.
        outside=not sessions or e['date']<sessions[0]
        for h in HORIZONS:
            s=stats[group][h];s['eligible']+=1
            end=start+h-1
            if outside:s['missing']+=1;continue
            if end>=len(sessions):s['immature']+=1;continue
            token=(*key,h)
            if start<=last.get(token,-1):s['overlap']+=1;continue
            last[token]=end # reserve nonoverlapping windows independent of outcome availability
            # Require a bar for every trading session in the window; no silently skipped halts.
            window=[bars.get((e['cik'],e['ticker'],d)) for d in sessions[start:end+1]]
            if any(x is None for x in window):s['missing']+=1;continue
            base=window[0]['open']; close=window[-1]['close']
            value=100*(close/base-1)
            benchmark=[bars.get((0,'SPY',d)) for d in sessions[start:end+1]]
            excess=None
            if all(x is not None for x in benchmark):excess=value-100*(benchmark[-1]['close']/benchmark[0]['open']-1)
            s['values'].append({'return':value,'excess':excess,'cik':e['cik']})
            rows.append(dict(event_id=e['id'],ticker=e['ticker'],group=group,date=e['date'],horizon=h,start=sessions[start],end=sessions[end],return_pct=round(value,4),excess_pct=round(excess,4) if excess is not None else None))
    result=[]
    for group,hs in stats.items():
        for h,s in hs.items():
            v=s.pop('values'); returns=[r['return'] for r in v]; excess=[r['excess'] for r in v if r['excess'] is not None];n=len(v);issuers=len({r['cik'] for r in v})
            # Don't display misleading summaries for tiny samples.
            sufficient=n>=10 and issuers>=5
            result.append(dict(group=group,horizon=h,**s,n=n,issuers=issuers,median=round(median(returns),3) if sufficient else None,mean=round(mean(returns),3) if sufficient else None,positive_pct=round(100*sum(x>0 for x in returns)/n,2) if sufficient else None,median_excess=round(median(excess),3) if sufficient and len(excess)>=10 else None,benchmark_n=len(excess),sufficient=sufficient))
    return result,rows

def validated_bar(row):
    values={k:float(row[k]) for k in ('open','high','low','close')}
    if not all(math.isfinite(x) and x>0 for x in values.values()) or values['low']>min(values['open'],values['close']) or values['high']<max(values['open'],values['close']):raise ValueError('Invalid OHLC')
    return values
