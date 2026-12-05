"""Build evidence-first dashboards from EDGAR snapshots; offline reproducible or scheduled online refresh."""
import argparse, hashlib, json, os, re
from datetime import date, datetime, timezone
from pathlib import Path
from engine.sec import ROOT, CACHE, Client, Text, atomic
from engine.lifecycle import registration_timelines
from engine.analytics import review_reference

OUT=ROOT/'static/intelligence'
FINANCING={
 'ATM':r'at.the.market (?:offering|sales|equity)|equity distribution agreement',
 'Warrants':r'\bwarrants?\b',
 'Convertible securities':r'convertible (?:notes?|debt|preferred|debentures?)',
 'Equity line':r'equity (?:line|purchase agreement)|committed equity financing|any market purchase agreement',
 'Offering':r'registered direct offering|public offering|private placement',
 'Resale':r'resale of|selling stockholders|selling shareholders',
 'Reverse split':r'reverse (?:stock|share) split',
 'Liquidity warning':r'substantial doubt.{0,100}going concern',
}
CATALYST={
 'Regulatory / clinical':r'(?:FDA|Food and Drug Administration) (?:approval|clearance|accepted|approved|granted)|clinical trial (?:results|data)|(?:positive|topline|top-line) (?:results|data)',
 'Commercial agreement':r'(?:entered into|signed|announced) (?:an? |the )?(?:definitive |binding |strategic )?(?:commercial |distribution |supply |license |purchase |partnership )?agreement|purchase order',
 'Acquisition / strategic transaction':r'definitive (?:merger|acquisition|purchase) agreement|completed (?:the |its )?acquisition|letter of intent',
 'Financing':r'registered direct offering|private placement|securities purchase agreement|at.the.market offering',
 'Listing / capital structure':r'notice of (?:deficiency|delisting|non.compliance)|minimum bid price requirement|reverse (?:stock|share) split',
 'Results / guidance':r'financial results for|(?:raised|lowered|reaffirmed) (?:its )?(?:revenue |earnings )?guidance',
}
QUALIFIERS={
 'Non-binding / conditional wording':r'non.binding|subject to (?:customary |the |stockholder |shareholder |regulatory )?(?:approval|conditions|closing)|letter of intent',
 'Forward-looking wording':r'anticipates|expects to|intends to|potential opportunity',
 'Completed / executed wording':r'completed the|closed the|entered into|executed the',
}
def read_cache(url):
 p=CACHE/hashlib.sha256(url.encode()).hexdigest()
 return p.read_bytes() if p.exists() else None

def evidence(text, patterns, limit=2):
 out=[]
 for name,pattern in patterns.items():
  matches=list(re.finditer(pattern,text,re.I))
  for m in matches[:limit]:
   lo=max(0,m.start()-160); hi=min(len(text),m.end()+230)
   excerpt=text[lo:hi].strip()
   out.append({'category':name,'excerpt':excerpt,'qualifiers':[k for k,v in QUALIFIERS.items() if re.search(v,excerpt,re.I)]})
 return out

def parse_document(raw):
 parser=Text();parser.feed(raw.decode('utf-8','replace'))
 text=re.sub(r'\s+',' ',' '.join(parser.parts)).strip()
 if len(text)<100 or re.search(r'^(?:SEC.gov \| Your Request Originates|Request Rate Threshold)',text,re.I):raise ValueError('Document not available')
 return {'financing':evidence(text,FINANCING),'catalysts':evidence(text,CATALYST,1)}

def financials(raw,cik):
 if not raw:return {}
 facts=json.loads(raw).get('facts',{})
 def select(tags,flow=False):
  rows=[]
  for taxonomy, concepts in facts.items():
   for tag in tags:
    for r in concepts.get(tag,{}).get('units',{}).get('USD',[]):
     if r.get('form','').removesuffix('/A') not in {'10-Q','10-K','20-F','40-F'}:continue
     if not all(r.get(k) for k in ('end','filed','accn')) or not isinstance(r.get('val'),(int,float)):continue
     if flow:
      if not r.get('start'):continue
      days=(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days+1
      if not 75<=days<=370:continue
     elif r.get('start'):continue
     rows.append((r,tag,taxonomy))
  if not rows:return None
  r,tag,taxonomy=max(rows,key=lambda item:(item[0]['end'],item[0]['filed'],-tags.index(item[1])))
  out={'value':r['val'],'end':r['end'],'filed':r['filed'],'tag':taxonomy+':'+tag,'url':f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['accn'].replace('-','')}/{r['accn']}-index.html"}
  if flow:out.update(start=r['start'],days=(date.fromisoformat(r['end'])-date.fromisoformat(r['start'])).days+1)
  return out
 cash=select(['CashAndCashEquivalentsAtCarryingValue','CashAndCashEquivalents'])
 ops=select(['NetCashProvidedByUsedInOperatingActivities','CashFlowsFromUsedInOperatingActivities'],True)
 runway=None
 if cash and ops and cash['end']==ops['end'] and cash['value']>=0 and ops['value']<0:
  runway=round(cash['value']/(-ops['value'])*ops['days']/30.4375,1)
 return {'cash':cash,'operating_cash_flow':ops,'runway_months':runway}

ITEMS={
 '1.01':'Entry into a material definitive agreement','1.02':'Termination of a material definitive agreement',
 '2.01':'Completion of acquisition or disposition','2.02':'Results of operations and financial condition',
 '2.03':'Creation of direct financial obligation','2.04':'Triggering events accelerating obligations',
 '2.05':'Costs associated with exit or disposal','2.06':'Material impairments',
 '3.01':'Listing or transfer deficiency notice','3.02':'Unregistered sales of equity securities',
 '3.03':'Material modification of security-holder rights','4.01':'Change in certifying accountant',
 '4.02':'Non-reliance on previously issued financial statements','5.01':'Changes in control',
 '5.02':'Departure or appointment of directors/officers','5.03':'Amendments to charter or bylaws',
 '5.07':'Submission of matters to vote','7.01':'Regulation FD disclosure','8.01':'Other events','9.01':'Financial statements and exhibits',
}
def filing_items(raw):
 if not raw:return {}
 rec=json.loads(raw).get('filings',{}).get('recent',{})
 return {acc:[{'code':code,'label':ITEMS.get(code,'Other reported item')} for code in re.findall(r'\b\d\.\d{2}\b',items or '')] for acc,items in zip(rec.get('accessionNumber',[]),rec.get('items',[]))}

def build(snapshot,reviewed,previous,client=None,documents=6):
 ticker=snapshot['ticker']
 try:
  url=f"https://data.sec.gov/submissions/CIK{snapshot['cik']:010d}.json"
  raw=client.get(url,3600) if client else read_cache(url)
  items=filing_items(raw) if raw else previous.get('filing_items',{})
 except Exception:items=previous.get('filing_items',{})
 docs={x['accession']:x for x in previous.get('documents',[]) if x.get('accession') in {r['accession'] for r in snapshot['filings']}}
 failures=[]
 # prioritize event disclosures and prospectuses rather than effectiveness notices
 eligible=[r for r in snapshot['filings'] if r['form'].removesuffix('/A') in {'8-K','6-K','10-Q','10-K','20-F','40-F','S-1','S-3','F-1','F-3'} or r['form'].startswith('424B')]
 selected=eligible[:documents]
 for r in (selected if client else eligible):
  if r['accession'] in docs:continue
  try:
   raw=client.get(r['document'],86400*30) if client else read_cache(r['document'])
   if not raw:continue
   docs[r['accession']]={**r,**parse_document(raw)}
  except Exception as e:failures.append(r['accession']);print(ticker,r['accession'],str(e)[:140])
 try:
  raw=client.get(snapshot['facts_url'],3600) if client else read_cache(snapshot['facts_url'])
  fin=financials(raw,snapshot['cik']) if raw else previous.get('financials',{})
 except Exception:fin=previous.get('financials',{})
 return {'ticker':ticker,'company':snapshot['company'],'cik':snapshot['cik'],'checked_at':snapshot['checked_at'],
  'shares_history':snapshot['shares_history'],'filings':snapshot['filings'],'financials':fin,
  'registrations':registration_timelines(snapshot['filings']),'filing_items':{r['accession']:items.get(r['accession'],[]) for r in snapshot['filings']},
  'reviewed':[review_reference(r) for r in reviewed.get(ticker,[])],
  'documents':sorted(docs.values(),key=lambda x:(x['filed'],x['accession']),reverse=True),
  'document_failures':failures,'eligible_documents':len(eligible),'coverage':'Primary documents only; no exhibit or live news coverage.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--online',action='store_true');p.add_argument('--documents',type=int,default=6);p.add_argument('--selection',type=Path);a=p.parse_args()
 if not 1<=a.documents<=25:p.error('documents must be 1–25')
 client=Client(os.environ.get('SEC_USER_AGENT','')) if a.online else None
 selected=set(json.loads(a.selection.read_text(encoding="utf-8"))) if a.selection else None
 reviewed=json.loads((ROOT/'data/reviewed-financing.json').read_text(encoding="utf-8"))
 index=[]
 for path in sorted((ROOT/'data/sec').glob('*.json')):
  snapshot=json.loads(path.read_text(encoding="utf-8"));target=OUT/(snapshot['ticker'].lower()+'.json')
  previous=json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
  result=build(snapshot,reviewed,previous,client if selected is None or snapshot['ticker'] in selected else None,a.documents);atomic(target,result)
  index.append({'ticker':result['ticker'],'company':result['company'],'checked_at':result['checked_at'],'documents':len(result['documents']),'reviewed':len(result['reviewed'])})
 atomic(OUT/'index.json',index)
 print(f"Intelligence: {len(index)} issuers, {sum(x['documents'] for x in index)} parsed primary documents, {sum(x['reviewed'] for x in index)} reviewed terms")
if __name__=='__main__':main()
