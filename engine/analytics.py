"""Explicit hypothetical dilution scenarios; no inference of actual issuance."""
from decimal import Decimal, InvalidOperation
from datetime import date
from urllib.parse import urlsplit

def split_adjust(price, quantity, old_per_new):
    ratio=Decimal(str(old_per_new))
    if ratio<=0:raise ValueError('Split ratio must be positive')
    return Decimal(str(price))*ratio, Decimal(str(quantity))/ratio

def scenario(base, additional):
    if not isinstance(base,int) or not isinstance(additional,int) or base<=0 or additional<0:
        raise ValueError('Positive integer base and nonnegative integer additions required')
    return {'post_shares':base+additional,'share_expansion_pct':round(100*additional/base,2),
            'existing_holder_dilution_pct':round(100*additional/(base+additional),2)}

def review_reference(row):
    """Only explicitly reviewed instruments are public; never sum overlapping instruments."""
    required={'id','kind','status','asof','source','label','reviewed_by','basis'}
    if not required<=row.keys() or not all(row[k] for k in required):raise ValueError('Incomplete review')
    if row['status'] not in ('historical','proposed','registered','potentially_issuable','issued','expired','terminated','unknown'):raise ValueError('Invalid status')
    u=urlsplit(row['source'])
    if u.scheme!='https' or u.netloc!='www.sec.gov' or not u.path.startswith('/Archives/edgar/data/'):raise ValueError('SEC evidence required')
    date.fromisoformat(row['asof'])
    if row.get('price') is not None and not Decimal(str(row['price'])).is_finite():raise ValueError('Nonfinite price')
    if row.get('price') is not None and Decimal(str(row['price']))<=0:raise ValueError('Invalid price')
    if row.get('shares') is not None and (type(row['shares']) is not int or row['shares']<0):raise ValueError('Invalid share quantity')
    return row
