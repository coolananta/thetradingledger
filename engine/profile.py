"""Source-linked research enrichment from company facts and primary disclosure evidence.
No inferred outstanding instruments or totals from ambiguous filing text.
"""
import argparse, json, os, re
from datetime import date
from pathlib import Path
from engine.sec import ROOT, Client, atomic
from engine.intelligence import read_cache
OUT=ROOT/'data/profile-research.json'
PERIODIC={'10-Q','10-K','20-F','40-F'}
# Exact tags, USD only. Never sum these proceeds types which may overlap.
CONCEPTS={
 'cash':('Cash and equivalents',False,['CashAndCashEquivalentsAtCarryingValue','CashAndCashEquivalents']),
 'assets':('Current assets',False,['AssetsCurrent','CurrentAssets']),
 'liabilities':('Current liabilities',False,['LiabilitiesCurrent','CurrentLiabilities']),
 'operating':('Net operating cash flow',True,['NetCashProvidedByUsedInOperatingActivities','CashFlowsFromUsedInOperatingActivities']),
 'financing':('Net financing cash flow',True,['NetCashProvidedByUsedInFinancingActivities','CashFlowsFromUsedInFinancingActivities']),
 'common_proceeds':('Proceeds from common-stock issuance',True,['ProceedsFromIssuanceOfCommonStock']),
 'warrant_proceeds':('Proceeds from warrant exercise',True,['ProceedsFromWarrantExercises']),
}
def series(raw,cik):
    facts=json.loads(raw).get('facts',{})
    result={}
    for name,(label,flow,tags) in CONCEPTS.items():
        choices=[]
        for ns in ('us-gaap','ifrs-full'):
            for tag in tags:
                rows=facts.get(ns,{}).get(tag,{}).get('units',{}).get('USD',[])
                by={}
                for r in rows:
                    if r.get('form','').removesuffix('/A') not in PERIODIC:continue
                    if not all(r.get(k) for k in ['end','filed','accn']) or type(r.get('val')) not in (int,float):continue
                    if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',r['accn']):continue
                    try:
                        end=date.fromisoformat(r['end']); filed=date.fromisoformat(r['filed'])
                        if filed<end:continue
                        if flow:
                            start=date.fromisoformat(r['start']);days=(end-start).days+1
                            if not 75<=days<=370:continue
                        elif r.get('start'):continue
                    except (ValueError,KeyError):continue
                    key=(r['end'],r.get('start',''))
                    item={'value':r['val'],'end':r['end'],'filed':r['filed'],'tag':ns+':'+tag,'url':f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['accn'].replace('-','')}/{r['accn']}-index.html"}
                    if flow:item.update(start=r['start'],days=days)
                    old=by.get(key)
                    if old is None or item['filed']>old['filed']:by[key]=item
                    elif old['filed']==item['filed'] and old['value']!=item['value']:by[key]=dict(item,value=None)
                rows=[r for r in by.values() if r['value'] is not None]
                if rows:choices.append((max(r['end'] for r in rows),-tags.index(tag),rows))
        if not choices:continue
        rows=max(choices,key=lambda c:(c[0],c[1]))[2]
        rows.sort(key=lambda r:(r['end'],r['filed'],r.get('days',0)),reverse=True)
        latest=rows[0]
        # Flow chart compares only comparable reporting duration, not mixed YTD vs quarterly flows.
        comparable=[r for r in rows if not flow or abs(r['days']-latest['days'])<=7]
        # latest one per ending date, sorted from oldest to newest for chart
        unique={}
        for r in comparable:unique.setdefault(r['end'],r)
        result[name]={'label':label,'flow':flow,'latest':latest,'history':list(reversed(list(unique.values())[:8]))}
    return result
def research(snapshot,intel,financial):
    # only link evidence to the same issuer, accession and captured window
    if intel.get('cik')!=snapshot['cik']:intel={}
    refs={r['accession']:r for r in snapshot['filings']}
    items=intel.get('filing_items',{})
    events=[]
    for r in snapshot['filings']:
        if r['form'].removesuffix('/A') not in ('8-K','6-K'):continue
        events.append({'filed':r['filed'],'form':r['form'],'accession':r['accession'],'url':r['document'],'items':items.get(r['accession'],[])})
    evidence=[]
    for d in intel.get('documents',[]):
        if d['accession'] not in refs:continue
        # Reconcile exact document+category; no cross-document instrument identity inferred.
        for k in ('financing','catalysts'):
            groups={}
            for h in d.get(k,[]):
                group=groups.setdefault(h['category'],[])
                excerpt=h['excerpt'].strip()
                if excerpt not in [x['excerpt'] for x in group]:group.append({'excerpt':excerpt,'qualifiers':h.get('qualifiers',[])})
            for category,hits in groups.items():
                evidence.append({'kind':k,'category':category,'filed':d['filed'],'form':d['form'],'url':d['document'],'accession':d['accession'],'file_number':d.get('file_number',''),'hits':hits})
    latest={k:v['latest'] for k,v in financial.items()}
    cash=latest.get('cash');ops=latest.get('operating');assets=latest.get('assets');liab=latest.get('liabilities')
    metrics={}
    if cash and ops and cash['end']==ops['end'] and cash['value']>=0 and ops['value']<0:
        metrics['runway']={'value':round(cash['value']/(-ops['value'])*ops['days']/30.4375,1),'asof':cash['end'],'sources':[cash['url'],ops['url']],'days':ops['days']}
    if cash and liab and cash['end']==liab['end'] and cash['value']>=0 and liab['value']>0:
        metrics['cash_liability_ratio']={'value':round(cash['value']/liab['value'],2),'asof':cash['end'],'sources':[cash['url'],liab['url']]}
    if assets and liab and assets['end']==liab['end'] and assets['value']>=0 and liab['value']>=0:
        metrics['working_capital']={'value':assets['value']-liab['value'],'asof':assets['end'],'sources':[assets['url'],liab['url']]}
    return {'cik':snapshot['cik'],'checked_at':snapshot['checked_at'],'financial':financial,'metrics':metrics,'events':events,
      'evidence':evidence,'document_count':len({x['accession'] for x in intel.get('documents',[]) if x['accession'] in refs})}
def main():
    p=argparse.ArgumentParser();p.add_argument('--online',action='store_true');p.add_argument('--selection',type=Path);a=p.parse_args()
    client=Client(os.environ.get('SEC_USER_AGENT','')) if a.online else None
    selected=set(json.loads(a.selection.read_text(encoding="utf-8"))) if a.selection else None
    previous=json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    result={}
    for path in sorted((ROOT/'data/sec').glob('*.json')):
        s=json.loads(path.read_text(encoding="utf-8"));t=s['ticker'];ip=ROOT/'static/intelligence'/(t.lower()+'.json')
        intel=json.loads(ip.read_text(encoding="utf-8")) if ip.exists() else {}
        old=previous.get(t,{})
        financial=old.get('financial',{}) if old.get('cik')==s['cik'] else {}
        try:
            raw=client.get(s['facts_url'],3600) if client and (selected is None or t in selected) else read_cache(s['facts_url'])
            if raw:financial=series(raw,s['cik'])
        except Exception as e:print(t,'facts refresh unavailable:',str(e)[:120])
        result[t]=research(s,intel,financial)
    atomic(OUT,result)
    print('Profile enrichment:',len(result),'issuers;',sum(bool(r['financial']) for r in result.values()),'with financial facts.')
if __name__=='__main__':main()
