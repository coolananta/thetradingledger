"""Generate static hub previews plus separate on-demand datasets."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine.supply import build
from engine.sec import atomic
def main():
    profiles=[json.loads(p.read_text(encoding="utf-8")) for p in (ROOT/'content/stocks').glob('*.md') if p.stem!='_index']
    intel={}
    for p in profiles:
        f=ROOT/'static/intelligence'/(p['ticker'].lower()+'.json')
        if f.exists():intel[p['ticker']]=json.loads(f.read_text(encoding="utf-8"))
    data=build(profiles,intel)
    summary={}
    for slug,d in data.items():
        rows=d['rows']
        # Display the verified rows first; unreviewed matches appear in the selectable full dataset.
        preview=[r for r in rows if r['evidence']!='Unreviewed text match'][:15]
        meta={'title':d['title'],'description':d['description'],'layout':'supply','seo_noindex':not d['indexable'],'slug':slug,'supply_slug':slug,'preview':preview}
        atomic(ROOT/'content/research'/(slug+'.md'),meta)
        atomic(ROOT/'static/supply'/(slug+'.json'),rows)
        summary[slug]={k:v for k,v in d.items() if k!='rows'}
    atomic(ROOT/'data/supply-summary.json',summary)
    # Recent disclosure feed, deduplicate the same verified event across trackers.
    recent=[]; seen=set()
    for slug,d in data.items():
        if slug=='share-expansion':continue # observation date is not filing publication date
        for r in d['rows']:
            if r['evidence']=='Unreviewed text match':continue
            key=(r['ticker'],r['date'],r['source'],r['detail'])
            if key in seen:continue
            seen.add(key);recent.append(dict(r,hub=slug))
    recent.sort(key=lambda r:(r['date'],r['ticker'],r['kind']),reverse=True)
    atomic(ROOT/'data/supply-recent.json',recent[:10])
    print('Supply intelligence:',', '.join(f"{k}={v['count']} ({v['verified']} source-backed)" for k,v in summary.items()))
if __name__=='__main__':main()
