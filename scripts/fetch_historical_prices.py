"""Optional licensed Massive adapter. No secrets or raw bars enter the public repository."""
import csv,json,os,re,sys,time
from pathlib import Path
from datetime import date,timedelta,datetime,timezone
from zoneinfo import ZoneInfo
from urllib.request import Request,urlopen
from urllib.parse import urlencode,quote
ROOT=Path(__file__).resolve().parents[1]
BASE='https://api.massive.com'; ET=ZoneInfo('America/New_York')
def main():
    if os.getenv('HISTORICAL_PUBLICATION_PERMITTED')!='true':raise SystemExit('Price acquisition disabled: explicit derived-results publication rights required.')
    key=os.getenv('MASSIVE_API_KEY','')
    if not key or not os.getenv('HISTORICAL_LICENSE_REFERENCE','').strip():raise SystemExit('Provide licensed API credentials and license reference.')
    max_tickers=int(os.getenv('HISTORICAL_MAX_TICKERS','20'))
    if not 1<=max_tickers<=100:raise SystemExit('HISTORICAL_MAX_TICKERS must be 1–100')
    cutoff=datetime.now(ET).date()-timedelta(days=1)
    start=cutoff-timedelta(days=365)
    events=json.loads((ROOT/'data/historical-events.json').read_text(encoding="utf-8"))
    by={}
    for e in events:
        if start.isoformat()<e['date']<=cutoff.isoformat():by.setdefault((e['cik'],e['ticker']),set()).add(e['date'])
    # Deterministic bounded sample: most events, then ticker. Never claim universe coverage.
    selected=sorted(by,key=lambda k:(-len(by[k]),k[1]))[:max_tickers]
    def get(path,params):
        # Authorization header avoids key in URL or logs. Conservative pacing.
        time.sleep(1)
        req=Request(BASE+path+'?'+urlencode(params),headers={'Authorization':'Bearer '+key,'User-Agent':'Trading Ledger Research'})
        with urlopen(req,timeout=30) as response:raw=response.read(12_000_001)
        if len(raw)>12_000_000:raise ValueError('Response too large')
        data=json.loads(raw)
        if data.get('status') not in ('OK','DELAYED'):raise ValueError('Provider response not OK')
        return data
    def identity(ticker,cik,day):
        r=get('/v3/reference/tickers/'+quote(ticker,safe=''),{'date':day}).get('results',{})
        return r.get('ticker')==ticker and str(r.get('cik','')).isdigit() and int(r['cik'])==cik and r.get('type') in ('CS','ADRC')
    def daily(ticker):
        result=get(f'/v2/aggs/ticker/{quote(ticker,safe="")}/range/1/day/{start}/{cutoff}',{'adjusted':'true','sort':'asc','limit':5000})
        if result.get('adjusted') is not True or result.get('next_url'):raise ValueError('Adjusted and complete bar response required')
        return [dict(date=datetime.fromtimestamp(b['t']/1000,timezone.utc).astimezone(ET).date().isoformat(),open=b['o'],high=b['h'],low=b['l'],close=b['c']) for b in result.get('results',[])]
    spy=daily('SPY')
    if len(spy)<100:raise ValueError('Incomplete benchmark/calendar data')
    calendar=sorted({r['date'] for r in spy})
    bars=[dict(r,cik=0,ticker='SPY') for r in spy]
    for cik,t in selected:
        if not re.fullmatch(r'[A-Z][A-Z0-9.-]{0,9}',t):continue
        try:
            # Confirm identity at every studied event date and at both price-series endpoints.
            data=daily(t)
            if not data:continue
            dates=sorted(by[cik,t]|{data[0]['date'],data[-1]['date']})
            if not all(identity(t,cik,d) for d in dates):continue
            bars.extend(dict(r,cik=cik,ticker=t) for r in data if r['date'] in calendar)
            print(t,'identity checked; daily bars acquired',flush=True)
        except Exception as e:
            # No URL, token, request headers or provider response in logs.
            print(t,'unavailable:',type(e).__name__,flush=True)
    if len(bars)==len(spy):raise ValueError('No issuer data acquired')
    out=ROOT/'.market-cache';out.mkdir(exist_ok=True)
    with (out/'prices.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['cik','ticker','date','open','high','low','close']);w.writeheader();w.writerows(bars)
    with (out/'sessions.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['date']);w.writerows([[d] for d in calendar])
    (out/'manifest.json').write_text(json.dumps({'source':'Massive licensed split-adjusted daily aggregates; SPY session proxy','license_reference':os.environ['HISTORICAL_LICENSE_REFERENCE'],'publication_permitted':True,'split_adjusted':True,'through_date':cutoff.isoformat()}), encoding="utf-8")
if __name__=='__main__':main()
