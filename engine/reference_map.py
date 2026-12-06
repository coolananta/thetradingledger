"""Source-bound, deterministic financing reference maps; no market-data dependency.

Only explicit human-reviewed per-common-share basis metadata allows split math.
Automated extraction remains a separate list of original, nominal leads.
No inference of present holdings, issuance, trading levels, or live split status.
"""
import json
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from urllib.parse import urlsplit
import re
from engine.financing import ROOT, load, atomic, valid_row, source_ok
from engine.analytics import review_reference

STATUS = {
 'issued':'Historical issuance / exercise', 'potentially_issuable':'Reported outstanding / potential at disclosed date',
 'proposed':'Proposed / conditional', 'registered':'Registered only', 'historical':'Historical term',
 'expired':'Expired as reported', 'terminated':'Cancelled / terminated as reported', 'unknown':'Status not established'
}
def price(value):
    p=Decimal(str(value))
    if not p.is_finite() or not 0<p<=Decimal('1000000000000'):
        raise ValueError('Invalid reference price')
    return p

def fmt(value):
    return format(value.normalize(),'f')

def belongs(url,cik):
    """Validate SEC archive issuer and accession path; avoid cross-CIK ticker reuse."""
    if not isinstance(url,str): return False
    m=re.fullmatch(r'/Archives/edgar/data/[0-9]+/(\d{18})/.+',urlsplit(url).path)
    if not m:return False
    a=m[1]
    return source_ok(url,cik,a[:10]+'-'+a[10:12]+'-'+a[12:])

def split_chain(items,cik,through):
    unique={}
    for s in items:
        effective=date.fromisoformat(s['effective'])
        if not belongs(s['source'],cik) or not s.get('proof') or type(s['old']) is not int or type(s['new']) is not int or min(s['old'],s['new'])<=0 or s['old']==s['new']:
            raise ValueError('Invalid reviewed split record')
        if effective>through:continue # a future-effective announcement is not a completed event
        if effective in unique and (unique[effective]['old'],unique[effective]['new'])!=(s['old'],s['new']):
            raise ValueError('Conflicting split ratios on same date')
        unique[effective]=s
    return [unique[k] for k in sorted(unique)]

def align(original,basis,chain):
    """Apply only later verified splits. Already restated prices aren't adjusted twice."""
    with localcontext() as ctx:
        ctx.prec=32
        factor=Decimal(1); used=[]
        for s in chain:
            if date.fromisoformat(s['effective'])>basis:
                factor*=Decimal(s['old'])/Decimal(s['new'])
                used.append(s)
        return fmt(original*factor),fmt(factor),used

def build(ticker,cik,snapshot,records,reviewed,config):
    through=date.fromisoformat(snapshot[:10])
    cfg=config if config.get('cik')==cik else {}
    chain=split_chain(cfg.get('splits',[]),cik,through)
    seen=set(); mapped=[]; other=[]
    for entry in reviewed+cfg.get('terms',[]):
        if entry.get('id') in seen or not belongs(entry.get('source'),cik):continue
        r=review_reference(entry)
        seen.add(r['id'])
        if r.get('price') is None or date.fromisoformat(r['asof'])>through:continue
        p=price(r['price'])
        meta=cfg.get('bases',{}).get(r['id'],{})
        # A basis applies to the exact reviewed source and price, never an altered record.
        valid_meta=meta.get('source')==r['source'] and meta.get('price') is not None and price(meta['price'])==p
        unit=meta.get('unit','unspecified security') if valid_meta else 'unspecified security'
        basis_date=meta.get('basis_date') if valid_meta else None
        item=dict(id=r['id'],price=fmt(p),kind=r['kind'],status=r['status'],status_label=STATUS[r['status']],
                  asof=r['asof'],label=r['label'],basis=r['basis'],unit=unit,source=r['source'])
        if r.get('shares') is not None:item['shares']=r['shares']
        # A numerical common-share reference can include an explicitly conditional conversion
        # or strike, but never an unknown instrument, combined unit, or residual exercise.
        if unit=='common share' and basis_date and date.fromisoformat(basis_date)<=through:
            adjusted,factor,used=align(p,date.fromisoformat(basis_date),chain)
            item.update(display_price=adjusted,factor=factor,basis_date=basis_date,adjustments=used)
            mapped.append(item)
        else:
            item['display_price']=item['price'];other.append(item)
    # Group repeated nominal leads by literal amount, unit and phrase category.
    # They are not transaction-level deduplicated and never considered reviewed.
    leads={}; split_leads=[]
    for r in records:
        if not valid_row(r,cik) or date.fromisoformat(r['filed'])>through:continue
        stage=r['coverage']
        if stage not in ('primary','excerpt'):continue
        for topic in r.get('topics',[]):
            if topic.get('topic')=='Reverse split':
                split_leads.append(dict(filed=r['filed'],form=r['form'],source=r['document'],excerpt=topic['excerpt']))
        for t in r.get('terms',[]):
            try:p=price(t['price'])
            except (ValueError,InvalidOperation,KeyError):continue
            unit=t.get('unit')
            if unit not in ('share','ADS'):continue
            # Text-based unit/instrument qualifiers are hints, not status.
            ex=t.get('excerpt','')
            qualifier='Prefunded residual may be included' if re.search(r'pre[- ]funded',ex,re.I) else ''
            key=(fmt(p),unit,t['kind'],qualifier)
            item=leads.setdefault(key,dict(price=key[0],unit=unit,kind=key[2],qualifier=qualifier,sources=[]))
            if not any(s['source']==r['document'] for s in item['sources']):
                item['sources'].append(dict(source=r['document'],filed=r['filed'],form=r['form'],coverage=stage,excerpt=ex,match=t.get('match','')))
    key=lambda r: (price(r['display_price']),r['asof'],r['id'])
    mapped.sort(key=key);other.sort(key=key)
    # The overview axis represents numeric distance, not equally spaced ladder rows.
    scale={}
    if mapped:
        lo,hi=price(mapped[0]['display_price']),price(mapped[-1]['display_price'])
        groups={}
        for m in mapped:
            groups.setdefault(m['display_price'],[]).append(m['status_label'])
        scale=dict(low=fmt(lo),high=fmt(hi),points=[
            dict(price=v,cx=fmt(Decimal(500) if hi==lo else Decimal(25)+Decimal(950)*(price(v)-lo)/(hi-lo)),
                 count=len(statuses),label='; '.join(statuses))
            for v,statuses in groups.items()])
    grouped=sorted(leads.values(),key=lambda r:(price(r['price']),r['unit'],r['kind'],r['qualifier']))
    variable=[]
    for v in cfg.get('variable_terms',[]):
        if not belongs(v.get('source'),cik) or date.fromisoformat(v['asof'])>through:continue
        if not v.get('options') or any(not Decimal(0)<price(o['multiplier'])<=Decimal(1) for o in v['options']):
            raise ValueError('Invalid reviewed variable-price formula')
        variable.append(v)
    return dict(ticker=ticker,cik=cik,snapshot=snapshot,chain=chain,
                mapped=mapped,other=other,leads=grouped,scale=scale,split_leads=split_leads[:12],variable=variable,
                latest_known_split=chain[-1]['effective'] if chain else '',
                reviewed_count=len(mapped)+len(other),lead_count=len(grouped))

def generate(root=ROOT):
    reviewed=load(root/'data/reviewed-financing.json',{})
    config=load(root/'data/reference-map-reviews.json',{}).get('issuers',{})
    dest=root/'data/reference-maps';dest.mkdir(parents=True,exist_ok=True)
    generated=set();totals={'issuers':0,'reviewed_prices':0,'known_basis':0,'lead_groups':0}
    for s in sorted((root/'data/sec').glob('*.json')):
        snap=load(s,{})
        t,cik=snap['ticker'],snap['cik']
        if not re.fullmatch(r'[A-Z0-9.-]{1,12}',t):continue
        d=load(root/'data/financing'/f'{t.lower()}.json',{})
        if d.get('cik')!=cik:d={}
        m=build(t,cik,snap['checked_at'],d.get('records',[]),reviewed.get(t,[]),config.get(t,{}))
        p=dest/f'{t.lower()}.json';generated.add(p)
        if load(p,None)!=m:atomic(p,m)
        totals['issuers']+=1;totals['reviewed_prices']+=m['reviewed_count'];totals['known_basis']+=len(m['mapped']);totals['lead_groups']+=m['lead_count']
    for p in dest.glob('*.json'):
        if p not in generated:p.unlink()
    print('Financing reference maps:',totals)
    return totals

if __name__=='__main__':generate()
