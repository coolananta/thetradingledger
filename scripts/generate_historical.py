"""Offline SEC archive and optional licensed price CSV research generation."""
import argparse,csv,json,sys,hashlib
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine.historical import archive,study,validated_bar,GROUPS
from engine.sec import atomic

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--prices',type=Path);parser.add_argument('--sessions',type=Path);parser.add_argument('--manifest',type=Path)
    a=parser.parse_args()
    path=ROOT/'data/historical-events.json'
    previous=json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    profiles=[json.loads(p.read_text(encoding="utf-8")) for p in (ROOT/'content/stocks').glob('*.md') if p.stem!='_index']
    events=archive(profiles,previous);atomic(path,events)
    data={'title':'Historical SEC event studies','description':'Point-in-time SEC disclosures and historical split-adjusted price response studies, with explicit coverage and sample limits.','layout':'historical','seo_noindex':True}
    report=ROOT/'data/historical-results.json'
    if any((a.prices,a.sessions,a.manifest)):
        if not all((a.prices,a.sessions,a.manifest)):parser.error('Provide prices, sessions and manifest together.')
        m=json.loads(a.manifest.read_text(encoding="utf-8"))
        if m.get('publication_permitted') is not True or m.get('split_adjusted') is not True or not str(m.get('source','')).strip() or not str(m.get('license_reference','')).strip():raise ValueError('Require explicit publication permission, split adjustment and source/license record')
        cutoff=date.fromisoformat(m['through_date']).isoformat()
        if cutoff>=date.today().isoformat():raise ValueError('Use completed sessions only')
        with a.sessions.open(newline='',encoding='utf-8-sig') as f:sessions=[date.fromisoformat(r['date']).isoformat() for r in csv.DictReader(f)]
        if not sessions or sessions!=sorted(set(sessions)) or any(date.fromisoformat(d).weekday()>=5 for d in sessions):raise ValueError('Calendar must be ordered, unique US exchange trading dates')
        bars={}
        calendar=set(sessions)
        with a.prices.open(newline='',encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                key=(int(r['cik']),r['ticker'].upper(),date.fromisoformat(r['date']).isoformat())
                if key in bars or key[2] not in calendar or key[0]<0 or (key[0]==0 and key[1]!='SPY'):raise ValueError('Duplicate or invalid price identity/session')
                bars[key]=validated_bar(r)
        stats,rows=study(events,sessions,bars,cutoff)
        # Publish aggregate statistics only; raw bars remain private.
        digest=hashlib.sha256(json.dumps(events,sort_keys=True).encode()).hexdigest()
        atomic(report,{'through_date':cutoff,'source':m['source'],'archive_sha256':digest,'event_count':len(events),'stats':stats})
    result=json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
    # Noindex until sufficient results exist in at least two groups.
    data['seo_noindex']=len({s['group'] for s in result.get('stats',[]) if s['sufficient']})<2
    atomic(ROOT/'content/research/historical.md',data)
    counts={g:len([e for e in events if e['group']==g]) for g in GROUPS}
    atomic(ROOT/'data/historical-summary.json',{'counts':counts,'total':len(events),'groups':GROUPS,'issuers':len({e['cik'] for e in events}),'latest':events[-15:][::-1],'earliest':events[0]['date'] if events else None,'last':events[-1]['date'] if events else None,'results':result})
    print('Historical archive:',len(events),'dated SEC records;',len(result.get('stats',[])),'study cells (including insufficient samples)')
if __name__=='__main__':main()
