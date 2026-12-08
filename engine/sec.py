"""Public EDGAR acquisition: conservative request rate; atomic cache; no API key."""
import argparse, json, os, re, time, hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.sec-cache'
OUT=ROOT/'data/sec'
PATTERNS={
 'ATM':r'at.the.market (?:offering|sales|equity)|equity distribution agreement',
 'Warrants':r'\bwarrants?\b',
 'Convertible securities':r'convertible (?:note|debt|preferred|debenture)',
 'Equity line':r'equity (?:line|purchase agreement)|any market purchase agreement|committed equity financing',
 'Offering':r'registered direct offering|public offering|private placement',
 'Resale registration':r'resale of|selling stockholders|selling shareholders',
 'Reverse split':r'reverse stock split|reverse share split',
 'Going concern':r'substantial doubt.{0,100}going concern',
}
class Text(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
 def handle_data(self,d):
  if not self.skip:self.parts.append(d)
def extract(html):
 parser=Text();parser.feed(html);s=re.sub(r'\s+',' ',' '.join(parser.parts))
 results=[]
 for label,pattern in PATTERNS.items():
  for m in list(re.finditer(pattern,s,re.I))[:2]:
   lo=max(0,m.start()-120);hi=min(len(s),m.end()+190)
   excerpt=s[lo:hi].strip()
   results.append({'type':label,'excerpt':excerpt,'status':'unreviewed',
                   'amount_candidates':re.findall(r'\$\s*\d[\d,.]*(?:\s*(?:million|billion))?|\b\d[\d,]*\s+shares\b',excerpt,re.I)})
 return results
def atomic(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');tmp.replace(path)
class Client:
 def __init__(self,agent):
  if not re.search(r'[^\s@]+@[^\s@]+\.[^\s@]+',agent):raise ValueError('Set SEC_USER_AGENT to a real organization and contact email')
  self.agent=agent;self.last=0
 def get(self,url,ttl=3600):
  if not url.startswith(('https://www.sec.gov/','https://data.sec.gov/')):raise ValueError('Unexpected SEC URL')
  cache=CACHE/hashlib.sha256(url.encode()).hexdigest()
  if cache.exists() and time.time()-cache.stat().st_mtime<ttl:return cache.read_bytes()
  for attempt in range(3):
   time.sleep(max(0,.35-(time.monotonic()-self.last)));self.last=time.monotonic()
   try:
    with urlopen(Request(url,headers={'User-Agent':self.agent,'Accept-Encoding':'identity'}),timeout=25) as response:
     body=response.read(25_000_001)
    if len(body)>25_000_000:raise ValueError('SEC response exceeds size cap')
    cache.parent.mkdir(parents=True,exist_ok=True);tmp=cache.with_suffix('.tmp');tmp.write_bytes(body);tmp.replace(cache);return body
   except HTTPError as e:
    if e.code not in (429,500,502,503,504):raise
    time.sleep(max(2**attempt, min(60,int(e.headers.get('Retry-After','0')) if e.headers.get('Retry-After','0').isdigit() else 0)))
   except (URLError,TimeoutError):
    if attempt==2:raise
    time.sleep(2**attempt)
  raise RuntimeError('SEC retries exhausted')
 def js(self,url,ttl=3600):return json.loads(self.get(url,ttl))
def relevant(form):
 return form.removesuffix('/A') in {'8-K','6-K','10-K','10-Q','20-F','40-F','S-1','S-3','F-1','F-3','EFFECT','RW','POS AM'} or form.startswith('424B')
def filing_rows(sub):
 rec=sub['filings']['recent'];rows=[]
 for i,form in enumerate(rec['form']):
  if not relevant(form):continue
  acc=rec['accessionNumber'][i]
  if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc):continue
  filename=rec['primaryDocument'][i];base=f"https://www.sec.gov/Archives/edgar/data/{int(sub['cik'])}/{acc.replace('-','')}/"
  rows.append({'form':form,'filed':rec['filingDate'][i],'accession':acc,'file_number':rec.get('fileNumber',['']*len(rec['form']))[i],'url':base+acc+'-index.html','document':base+quote(filename,safe='/')})
 # Match EFFECT notices only by the exact nonempty registration file number.
 effects={}
 for r in rows:
  if r['form']=='EFFECT' and r['file_number']:effects.setdefault(r['file_number'],[]).append(r)
 for r in rows:
  if r['form'].removesuffix('/A') in {'S-1','S-3','F-1','F-3'}:
   matches=[e for e in effects.get(r['file_number'],[]) if e['filed']>=r['filed']]
   if matches:r['effect_notice']=min(matches,key=lambda e:e['filed'])['url']
 return sorted(rows,key=lambda r:(r['filed'],r['accession']),reverse=True)
def shares(facts):
 # Only issuer-level DEI cover-page observations; do not combine accounting tags or share classes.
 rows=facts.get('facts',{}).get('dei',{}).get('EntityCommonStockSharesOutstanding',{}).get('units',{}).get('shares',[])
 by={}
 for r in rows:
  if r.get('form','').removesuffix('/A') not in {'10-Q','10-K','20-F','40-F','6-K','8-K'} or not r.get('end') or not r.get('filed') or not r.get('accn') or not isinstance(r.get('val'),int) or r['val']<=0:continue
  k=r['end'];old=by.get(k)
  if old is None or r['filed']>old['filed']:by[k]=r
  elif old['filed']==r['filed'] and old['val']!=r['val']:by[k]=dict(r,val=None)
 return [dict(asof=r['end'],filed=r['filed'],shares=r['val'],accession=r['accn']) for r in sorted(by.values(),key=lambda x:x['end']) if r['val'] is not None][-12:]
def collect(client,ticker,cik,documents,automatic=False):
 sub=client.js(f'https://data.sec.gov/submissions/CIK{cik:010d}.json')
 if int(sub['cik'])!=cik or ticker not in sub.get('tickers',[]):raise ValueError('Ticker or CIK mismatch in issuer submissions; check identity')
 if automatic:
  exchanges={str(x).upper() for x in sub.get('exchanges',[])}
  if not exchanges.intersection({'NASDAQ','NYSE','NYSE AMERICAN','NYSE ARCA','NYSE MKT','CBOE','CBOE BZX'}):
   raise ValueError('Automatic discovery requires a verified US exchange listing')
  if str(sub.get('sic','')) in {'6770','6722','6726','6732','6733'} or sub.get('entityType') in {'investment company','other'}:
   raise ValueError('Automatic discovery excludes identified funds and blank-check issuers')
 rows=filing_rows(sub)[:25]
 facts_url=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json'
 try:hist=shares(client.js(facts_url))
 except HTTPError as e:
  if e.code!=404:raise
  hist=[]
 if automatic and (len(rows)<3 or len(hist)<2):
  raise ValueError('Insufficient dated SEC evidence for automatic onboarding')
 oldpath=OUT/(ticker.lower()+'.json')
 if oldpath.exists():
  old=json.loads(oldpath.read_text(encoding="utf-8"))
  if (len(old.get('shares_history',[]))>=2 and len(old.get('filings',[]))>=3 and (len(hist)<2 or len(rows)<3)) or (old.get('filings') and not rows):
   raise ValueError('Refresh would remove existing source coverage; previous snapshot preserved')
 for r in hist:r['url']=f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['accession'].replace('-','')}/{r['accession']}-index.html"
 queue=[]
 for row in rows[:documents]:
  try:
   for item in extract(client.get(row['document'],86400*30).decode('utf-8','replace')):
    queue.append(dict(item,accession=row['accession'],filed=row['filed'],url=row['url']))
  except (HTTPError,URLError,TimeoutError,ValueError) as e:print(f"Document skipped: {row['accession']}: {e}")
 result={'ticker':ticker,'cik':cik,'company':sub['name'],'checked_at':datetime.now(timezone.utc).isoformat(timespec='seconds'),'facts_url':facts_url,'shares_history':hist,'filings':rows,'coverage':'Recent submissions, maximum 25 relevant filing records; not complete financing history.'}
 atomic(OUT/(ticker.lower()+'.json'),result)
 if documents:
  atomic(ROOT/'.sec-review'/(ticker.lower()+'.json'),queue)
 print(f'{ticker}: {len(rows)} filings, {len(hist)} share observations, {len(queue)} unreviewed candidates',flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--tickers',nargs='+');p.add_argument('--documents',type=int,default=3);p.add_argument('--allow-partial',action='store_true');p.add_argument('--journal-only',action='store_true');p.add_argument('--offline-discovery',action='store_true');p.add_argument('--expand',action='store_true');p.add_argument('--selection',type=Path);a=p.parse_args()
 if not 0<=a.documents<=25:p.error('documents must be 0–25')
 # Running as a script requires the project root for engine imports.
 import sys
 sys.path.insert(0,str(ROOT))
 from engine.onboarding import discover,registry
 mapping_url='https://www.sec.gov/files/company_tickers.json'
 if a.offline_discovery:
  mapping=json.loads((CACHE/hashlib.sha256(mapping_url.encode()).hexdigest()).read_bytes())
 else:
  client=Client(os.environ.get('SEC_USER_AGENT',''))
  mapping=client.js(mapping_url,86400)
 lookup={}
 for r in mapping.values():lookup.setdefault(r['ticker'].upper(),set()).add(int(r['cik_str']))
 snapshots={}; old_records={}
 for path in OUT.glob('*.json'):
  old=json.loads(path.read_text(encoding="utf-8"))
  snapshots[old['ticker']]=old['cik'];old_records[old['ticker']]=old
 target=ROOT/'data/journal-universe.json'
 previous=json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
 candidates,issues=discover(ROOT/'content/posts',lookup,datetime.now(timezone.utc).date().isoformat())
 state=registry(candidates,lookup,previous,snapshots,issues)
 atomic(target,state)
 journal=[t for t,r in state['entries'].items() if r['status']=='validated']
 print(f'Journal discovery: {len(journal)} validated tickers; {len(state["entries"])-len(journal)} unresolved/conflicting; {len(issues)} parse issues')
 if a.offline_discovery:return
 base=json.loads((ROOT/'data/watchlist.json').read_text(encoding="utf-8"))
 tickers=a.tickers or (journal if a.journal_only else list(dict.fromkeys(base+journal+list(snapshots))))
 auto={}; attempts={}; success=[]
 if a.expand:
  from engine.discovery import scan,scan_submissions,plan,load_config
  day=datetime.now(timezone.utc).date()
  cfg=load_config(ROOT/'data/discovery-config.json')
  discovery_path=ROOT/'data/discovery-state.json'
  prior=json.loads(discovery_path.read_text(encoding="utf-8")) if discovery_path.exists() else {}
  attempts=prior.get('attempts',{})
  events={}; discovery_error=None; discovery_source='disabled'; fallback=None
  # Don't scan a feed unnecessarily once the configured issuer target is reached.
  if cfg['enabled'] and cfg['new_per_run']>0 and len({r['cik'] for r in old_records.values()})<cfg['target_issuers']:
   discovery_source='daily_index'
   try:events=scan(client,day,cfg['lookback_days'])
   except Exception as e:
    discovery_error=str(e)[:200];print(f'Discovery feed unavailable: {discovery_error}',flush=True)
    # Use the independently documented submissions API on a denied or absent
    # archive feed, never after an explicit rate-limit or timeout.
    if (isinstance(e,HTTPError) and e.code in (403,404)) or (isinstance(e,RuntimeError) and str(e).startswith('No daily EDGAR indexes')):
     discovery_source='submissions_api'
     events,fallback=scan_submissions(client,day,cfg['lookback_days'],lookup,old_records,attempts,prior.get('submissions_cursor',''),budget=60)
     print(f"Submissions discovery: {fallback['checked']} examined, {fallback['matched']} financing candidates, {fallback['failed']} failed; cursor {fallback['cursor']}",flush=True)
     if fallback.get('error'):print(f"Submissions discovery error: {fallback['error']}",flush=True)
     if fallback.get('access_denied'):
      # Respect the API's own denial instead of continuing the acquisition run.
      atomic(discovery_path,dict(prior,last_run=day.isoformat(),new_issuers=0,refreshed=0,failed=[],discovery_error=discovery_error,discovery_source='submissions_blocked',submissions_fallback=fallback,submissions_cursor=fallback['cursor']))
      if a.selection:atomic(a.selection,[])
      print('Submissions API denied access; preserving all SEC snapshots and ending acquisition.',flush=True)
      raise SystemExit(1)
    else:discovery_source='unavailable'
  elif cfg['enabled']:discovery_source='target_reached_or_new_disabled'
  candidates,refresh=plan(lookup,old_records,events,attempts,day,cfg)
  auto={t:(cik,event) for t,cik,event in candidates}
  # New manual and journal entries are independent of the automated target.
  pending=[t for t in dict.fromkeys(base+journal) if t not in snapshots and (attempts.get(t,{}).get('retry_after','')<=day.isoformat())][:cfg['manual_per_run']]
  tickers=list(dict.fromkeys(pending+list(auto)+refresh))
  auto={t:v for t,v in auto.items() if t not in pending}
  print(f'Independent discovery: {len(auto)} planned new, {len(pending)} manual/journal pending, {len(refresh)} existing refreshes',flush=True)
 if not tickers:
  if a.selection:atomic(a.selection,[])
  return
 failed=[]
 for ticker in dict.fromkeys(t.upper() for t in tickers):
  try:
   ids=lookup.get(ticker,set())
   if len(ids)!=1:raise ValueError('Unknown or ambiguous ticker')
   cik=next(iter(ids))
   pinned=snapshots.get(ticker) or state['entries'].get(ticker,{}).get('cik')
   if pinned is not None and pinned!=cik:raise ValueError('Ticker identity conflict; existing SEC snapshot preserved')
   collect(client,ticker,cik,a.documents,automatic=True) if ticker in auto else collect(client,ticker,cik,a.documents)
   success.append(ticker)
   if a.expand: attempts.pop(ticker,None)
  except Exception as e:
   failed.append(ticker);print(f'{ticker}: refresh failed; existing snapshot preserved: {e}',flush=True)
   if a.expand and ticker not in snapshots:
    attempts[ticker]={'cik':next(iter(lookup.get(ticker,[])),None),'retry_after':(day+timedelta(days=7)).isoformat(),'reason':str(e)[:200]}
 if a.expand:
  atomic(discovery_path,{'attempts':{k:v for k,v in attempts.items() if v.get('retry_after','')>day.isoformat()},'last_run':day.isoformat(),'new_issuers':len([t for t in success if t not in snapshots]),'refreshed':len([t for t in success if t in snapshots]),'failed':failed,'discovery_error':discovery_error,'discovery_source':discovery_source,'submissions_fallback':fallback,'submissions_cursor':fallback['cursor'] if fallback else prior.get('submissions_cursor','')})
 if a.selection:atomic(a.selection,success)
 if failed:
  print('Failed: '+', '.join(failed))
  if not a.allow_partial or len(failed)==len(set(tickers)):raise SystemExit(1)
if __name__=='__main__':main()
