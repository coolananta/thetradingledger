"""Discover explicit journal tickers; never treat arbitrary uppercase prose as symbols."""
import json,re,tomllib
from pathlib import Path
SYMBOL=re.compile(r'[A-Z][A-Z0-9.\-]{0,9}\Z')
CASHTAG=re.compile(r'(?<![\w$])\$([A-Z](?:[A-Z0-9.\-]{0,8}[A-Z0-9])?)(?![\w-]|\.[A-Z0-9])')
DATED_SLUG=re.compile(r'^\d{4}-\d{2}-\d{2}-([a-z0-9]+(?:-[a-z0-9]+){0,5})$')
def symbols(value):
    if isinstance(value,str):value=[value]
    if not isinstance(value,list):raise ValueError('tickers must be a list or single ticker')
    result=[]
    for v in value:
        if not isinstance(v,str) or not SYMBOL.fullmatch(v.strip().upper()):raise ValueError('Invalid ticker in front matter')
        result.append(v.strip().upper())
    return sorted(set(result))
def parse(text):
    """Supports JSON, TOML, and a deliberately narrow YAML tickers field.
    Explicit YAML inline and block lists, no arbitrary YAML evaluation/dependencies.
    """
    text=text.lstrip('\ufeff');lines=text.splitlines()
    if not lines:return {},''
    if lines[0].strip() in ('---','+++'):
        delimiter=lines[0].strip()
        end=next((i for i,x in enumerate(lines[1:],1) if x.strip()==delimiter),None)
        if end is None:raise ValueError('Unterminated front matter')
        header='\n'.join(lines[1:end]);body='\n'.join(lines[end+1:])
        if delimiter=='+++':return tomllib.loads(header),body
        meta={}
        for i,line in enumerate(lines[1:end],1):
            if re.match(r'^draft\s*:\s*true\s*(?:#.*)?$',line,re.I):meta['draft']=True
            if re.match(r'^(publishDate|date)\s*:',line,re.I):
                key,val=line.split(':',1);meta[key.lower()]=val.strip().strip('"\'')
            m=re.match(r'^tickers\s*:\s*(.*?)\s*$',line)
            if not m:continue
            value=m.group(1).split('#',1)[0].strip()
            if 'tickers' in meta:raise ValueError('Duplicate tickers field')
            if value.startswith('[') and value.endswith(']'):
                meta['tickers']=[x.strip().strip('"\'') for x in value[1:-1].split(',') if x.strip()]
            elif value=='':
                items=[]
                for row in lines[i+1:end]:
                    mm=re.match(r'^\s*-\s*([^#]+)',row)
                    if not mm:break
                    items.append(mm.group(1).strip().strip('"\''))
                meta['tickers']=items
            else:meta['tickers']=value.strip('"\'')
        return meta,body
    if text.lstrip().startswith('{'):
        meta,end=json.JSONDecoder().raw_decode(text.lstrip())
        return meta,text.lstrip()[end:]
    return {},text
def discover(posts,lookup,today):
    result={};issues=[]
    for path in sorted(posts.rglob('*.md')):
        if path.name=='_index.md':continue
        rel=path.relative_to(posts)
        stem=rel.parent.as_posix() if path.name=='index.md' else rel.with_suffix('').as_posix()
        if stem=='.':continue
        ref='/posts/'+stem
        try:
            meta,body=parse(path.read_text(encoding='utf-8'))
            if meta.get('draft') is True:continue
            dt=meta.get('publishdate',meta.get('publishDate',meta.get('date')))
            if dt and str(dt)[:10]>today:continue
            if 'tickers' in meta:
                candidates=symbols(meta['tickers']);method='front matter'
            else:
                # Only explicit cashtags or the established all-ticker dated filename convention.
                candidates=symbols(CASHTAG.findall(body))
                method='cashtag'
                if not candidates:
                    m=DATED_SLUG.fullmatch(Path(stem).name)
                    if m:
                        parts=m.group(1).upper().split('-')
                        if all(len(lookup.get(t,set()))==1 for t in parts):candidates=parts;method='ticker filename'
            for t in candidates:
                result.setdefault(t,[]).append({'post':ref,'method':method})
        except (ValueError,TypeError,UnicodeError) as e:issues.append({'post':ref,'reason':str(e)})
    return result,issues

def registry(candidates,lookup,previous,snapshots,issues):
    """Pin identity: ticker reuse or ambiguity requires manual review, never overwrite."""
    entries={}
    all_symbols=set(candidates)|set(previous.get('entries',{}))
    for t in sorted(all_symbols):
        prior=previous.get('entries',{}).get(t,{})
        pinned=snapshots.get(t) or prior.get('cik')
        ids=lookup.get(t,set())
        current=next(iter(ids)) if len(ids)==1 else None
        refs=candidates.get(t,[])
        if current is None:
            status='unresolved';reason='Ticker missing or ambiguous in SEC mapping'
        elif pinned is not None and pinned!=current:
            status='identity_conflict';reason='SEC CIK differs from previously pinned issuer'
        else:
            status='validated';reason=''
        entries[t]={'cik':pinned if pinned is not None else current,'status':status,'reason':reason,'posts':refs}
    return {'entries':entries,'issues':issues}
