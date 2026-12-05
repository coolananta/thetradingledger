"""Build compact public evidence summaries from the same generated profiles."""
import json,sys
from datetime import date
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine.desk import activity
from engine.sec import atomic

def main():
    today=date.today()
    events=json.loads((ROOT/'data/historical-events.json').read_text(encoding="utf-8"))
    rows={}
    for p in sorted((ROOT/'content/stocks').glob('*.md')):
        if p.stem=='_index':continue
        profile=json.loads(p.read_text(encoding="utf-8"))
        rows[profile['ticker']]=activity(profile,events,today)
    atomic(ROOT/'data/desk-activity.json',dict(asof=today.isoformat(),issuers=rows))
    print(f'Intelligence desk: {len(rows)} issuer summaries')
if __name__=='__main__':main()
