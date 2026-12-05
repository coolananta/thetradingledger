"""Evidence-first supply intelligence: separate verified terms from filing metadata and review leads."""
from datetime import date, timedelta
from urllib.parse import urlsplit

HUBS={
 'offerings':('Equity offering tracker','Reviewed equity offering terms and prospectus or registration filing records; a filing is not proof of completed issuance.'),
 'atm':('ATM and equity line tracker','Reviewed at-the-market and equity-line disclosures, plus explicitly unreviewed text matches for further research.'),
 'warrants':('Warrant reference prices','Source-reviewed warrant terms and stated exercise prices; amounts are not necessarily outstanding today.'),
 'effect':('SEC EFFECT tracker','SEC notices of effectiveness by exact filing number, not evidence that shares were sold.'),
 'reverse-splits':('Reverse split tracker','Source-reviewed split announcements and completed events, plus unreviewed document matches.'),
 'share-expansion':('Reported share-count changes','Compare the two latest dated outstanding-share observations; raw reporting bases may differ because of splits or restatements. Not float or actual issuance.'),
 'convertibles':('Convertible financing tracker','Reviewed conversion terms and unreviewed disclosure leads; proposed terms are not commitments.')
}
def source_ok(url,cik):
    u=urlsplit(url or '')
    if u.scheme!='https' or u.netloc!='www.sec.gov':return False
    parts=u.path.split('/')
    return len(parts)>5 and parts[1:4]==['Archives','edgar','data'] and parts[4].isdigit() and int(parts[4])==cik

def build(profiles,intelligence, today=None):
    today=today or date.today()
    rows={k:[] for k in HUBS}; seen=set()
    def add(hub,ticker,cik,when,kind,detail,source,evidence,identity,**extra):
        if not source_ok(source,cik):return
        try:date.fromisoformat(when)
        except (ValueError,TypeError):return
        key=(hub,cik,identity)
        if key in seen:return
        seen.add(key)
        rows[hub].append(dict(ticker=ticker,date=when,kind=kind,detail=detail,source=source,evidence=evidence,**extra))
    for p in profiles:
        sec=p.get('sec') or {}; t=p['ticker']; cik=sec.get('cik')
        if not cik:continue
        for r in p.get('reviewed_financing',[]):
            k=r['kind'].lower(); targets=[]
            if 'offering' in k:targets.append('offerings')
            if 'atm' in k or 'equity purchase agreement' in k:targets.append('atm')
            if 'warrant' in k:targets.append('warrants')
            if 'convertible' in k:targets.append('convertibles')
            for h in targets:
                add(h,t,cik,r['asof'],r['kind'],r['label'],r['source'],'Source reviewed',r['id'],status=r['status'],basis=r['basis'],price=r.get('price'),shares=r.get('shares'))
        for r in p.get('reviewed_context',[]):
            if 'reverse split' in r['category'].lower():
                add('reverse-splits',t,cik,r['date'],r['category'],r['detail'],r['source'],'Source reviewed',r['source']+r['date'])
        for f in sec.get('filings',[]):
            form=f['form']
            if form=='EFFECT':
                add('effect',t,cik,f['filed'],form,'Notice of effectiveness'+('; file '+f['file_number'] if f.get('file_number') else ''),f['url'],'Filing metadata',f['accession'])
            if form.startswith('424B') or form.removesuffix('/A') in {'S-1','S-3','F-1','F-3'}:
                add('offerings',t,cik,f['filed'],form,'Prospectus or registration filing; inspect underlying terms.',f['url'],'Filing metadata',f['accession'])
        shares=sorted(sec.get('shares_history',[]),key=lambda r:r['asof'])
        if len(shares)>=2:
            a,b=shares[-2:]
            if a['shares']>0 and b['shares']>0 and a['asof']<b['asof'] and source_ok(a['url'],cik):
                pct=round(100*(b['shares']/a['shares']-1),2)
                add('share-expansion',t,cik,b['asof'],'Reported observations',f"{a['shares']:,} ({a['asof']}) → {b['shares']:,} ({b['asof']}); raw change {pct:+g}%.",b['url'],'Reported share facts',b['asof'],previous_source=a['url'],previous=a['shares'],latest=b['shares'],change=pct,basis='Unadjusted reported observations; split or reporting-basis changes may dominate.')
        intel=intelligence.get(t,{})
        if intel.get('cik')!=cik:continue
        allowed={f['accession'] for f in sec.get('filings',[])}
        mapping={'ATM':'atm','Equity line':'atm','Warrants':'warrants','Convertible securities':'convertibles','Offering':'offerings','Reverse split':'reverse-splits'}
        for d in intel.get('documents',[]):
            if d['accession'] not in allowed:continue
            for hit in d.get('financing',[])+d.get('catalysts',[]):
                category=hit.get('category'); hub=mapping.get(category)
                if not hub:continue
                add(hub,t,cik,d['filed'],category,hit['excerpt'],d['document'],'Unreviewed text match',d['accession']+category)
    result={}
    cutoff=(today-timedelta(days=30)).isoformat()
    for h,rs in rows.items():
        rs.sort(key=lambda x:(x['date'],x['ticker'],x['kind']),reverse=True)
        verified=[r for r in rs if r['evidence']!='Unreviewed text match']
        # A hub about numeric terms or corporate events requires verified facts, not regex matches.
        indexable=len(verified)>=5 and len({r['ticker'] for r in verified})>=3
        result[h]={'title':HUBS[h][0],'description':HUBS[h][1],'rows':rs,'count':len(rs),'issuers':len({r['ticker'] for r in rs}),'verified':len(verified),'recent':len([r for r in verified if cutoff<=r['date']<=today.isoformat()]),'indexable':indexable}
    return result
