"""Conservative eligibility gate for generated stock pages."""
def stock_indexable(meta):
    sec=meta.get('sec') or {}
    reviewed=meta.get('reviewed_financing') or []
    # Only reviewed financing facts, never automatic document-text matches.
    return (len(sec.get('shares_history',[]))>=2
            and len(sec.get('filings',[]))>=3
            and any(r.get('source') and r.get('reviewed_by') and r.get('basis')
                    and r.get('status') not in ('unknown',None)
                    and (r.get('price') is not None or r.get('shares') is not None)
                    for r in reviewed))

def apply_stock_policy(meta):
    meta['seo_noindex']=not stock_indexable(meta)
    return meta
