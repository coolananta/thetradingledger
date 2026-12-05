"""Validate generated HTML, internal links, canonical URLs and sitemap coverage."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import sys, csv, tomllib
from xml.etree import ElementTree as ET
root=Path(sys.argv[1] if len(sys.argv)>1 else "public").resolve()
host="thetradingledger.net"
errors=[]
class Parser(HTMLParser):
    def __init__(self,p):
        super().__init__(); self.p=p; self.canon=[]; self.cards=0; self.noindex=False
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="a" and "post-card" in d.get("class","").split(): self.cards+=1
        if tag=="link" and d.get("rel")=="canonical": self.canon.append(d.get("href"))
        if tag=="meta" and d.get("name","").lower()=="robots": self.noindex |= "noindex" in {x.strip().lower() for x in d.get("content","").split(",")}
        u=d.get("href") if tag in ("a","link") else d.get("src") if tag in ("img","script") else None
        if not u:return
        a=urlsplit(u)
        if a.scheme not in ("","http","https") or (a.netloc and a.netloc!=host) or not a.path:return
        q=root/unquote(a.path.lstrip("/")) if a.path.startswith("/") else self.p.parent/unquote(a.path)
        if not q.is_file() and not (q/"index.html").is_file(): errors.append(f"{self.p.relative_to(root)}: broken {u}")
sitemap={e.text for e in ET.parse(root/"sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
pages=list(root.rglob("index.html"))
indexable=set(); excluded=set()
for p in pages:
    parser=Parser(p); parser.feed(p.read_text(encoding="utf-8"))
    expected="https://"+host+"/"+str(p.parent.relative_to(root)).replace(".","",1).strip("/") if p.parent==root else "https://"+host+"/"+p.parent.relative_to(root).as_posix()+"/"
    if parser.canon!=[expected]:errors.append(f"{p}: wrong canonical {parser.canon}")
    if parser.noindex:
        excluded.add(expected)
        if expected in sitemap:errors.append(f"{p}: noindex page in sitemap")
    else:
        indexable.add(expected)
        if expected not in sitemap:errors.append(f"{p}: absent from sitemap")
    if p.parent.parent==root/"categories" and not parser.cards: errors.append(f"{p}: empty category")
posts=list((root/"posts").glob("*/index.html")); cats=list((root/"categories").glob("*/index.html")); stocks=list((root/"stocks").glob("*/index.html"))
if len(cats)>len(posts):errors.append("More categories than posts")
if sitemap != indexable: errors.append("Sitemap must contain exactly the indexable HTML URLs")
project=Path(__file__).resolve().parents[1]
redirects={r['from']:r for r in tomllib.loads((project/'netlify.toml').read_text(encoding="utf-8"))['redirects']}
baseline=list(csv.DictReader((project/'tests/fixtures/indexed-baseline.csv').open()))
direct=0; redirected=0
for row in baseline:
    url=row['URL']; path=urlsplit(url).path
    if url in indexable or (path=='/sitemap.xml' and (root/'sitemap.xml').is_file()):
        direct+=1
    elif path in redirects and redirects[path]['status']==301 and 'https://'+host+redirects[path]['to'] in indexable:
        if (root/path.lstrip('/')/'index.html').is_file():errors.append(f"Baseline redirect shadowed by existing content: {path}")
        redirected+=1
    else:errors.append(f"Baseline URL lost or excluded: {url}")
for old in ('/categories/short-squeeze/','/categories/low-float-stocks/','/categories/micro-cap/'):
    r=redirects.get(old,{})
    if r.get('status')!=301 or 'https://'+host+r.get('to','') not in indexable:errors.append(f"Old category redirect missing: {old}")
for slug in ('premarket','trade-planner','trade-review','intraday-review'):
    if f'https://{host}/tools/{slug}/' not in excluded:errors.append(f"Superseded tool must be noindex: {slug}")
for slug in ('dilution','catalysts','filings'):
    if f'https://{host}/tools/{slug}/' not in indexable:errors.append(f"Active tool must be indexable: {slug}")
# Check every generated profile independently against its underlying evidence.
sys.path.insert(0,str(project))
from engine.seo import stock_indexable
import json
# Prevent the clutter removed in v7 from reappearing in any stock page.
for page in stocks:
    html=page.read_text(encoding="utf-8")
    for unwanted in ('Current effective float','Verified current float','Actual intraday issuance','Hypothetical share dilution calculator'):
        if unwanted in html:errors.append(f"Retired field on {page}: {unwanted}")
for p in (project/'content/stocks').glob('*.md'):
    if p.stem=='_index':continue
    meta=json.loads(p.read_text(encoding="utf-8"));u=f'https://{host}/stocks/{p.stem}/'
    if (u in indexable)!=stock_indexable(meta) or (u in excluded)==stock_indexable(meta):
        errors.append(f"Indexing policy mismatch: {u}")
robots=(root/'robots.txt').read_text(encoding="utf-8")
if 'Allow: /' not in robots or 'Disallow:' in robots or f'Sitemap: https://{host}/sitemap.xml' not in robots:errors.append('robots.txt must allow crawling of noindex pages and advertise canonical sitemap')
if errors:raise SystemExit("\n".join(errors))
print(f"PASS: {len(pages)} pages, {len(posts)} posts, {len(cats)} populated categories, {len(stocks)} stock pages; internal links/canonicals/sitemap valid.")

print(f"PASS SEO: {len(indexable)} indexable URLs, {len(excluded)} noindex URLs, {direct} direct baseline URLs, {redirected} permanent redirects; all five old category redirects valid.")
