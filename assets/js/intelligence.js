(()=>{
'use strict';
const $=id=>document.getElementById(id), root=$('intel'),output=$('intel-output'),status=$('intel-status'),input=$('intel-ticker'),mode=root.dataset.mode;
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==null&&text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n};
function append(parent,...nodes){parent.append(...nodes);return parent}
function href(url,label){const a=el('a',label);try{const u=new URL(url,location.origin);if(u.origin===location.origin||(['www.sec.gov','data.sec.gov'].includes(u.hostname)&&u.protocol==='https:'))a.href=u.href}catch{}return a}
function pill(text,cls=''){return el('span',text,'intel-pill '+cls)}
function panel(title,subtitle){const s=el('section',null,'intel-panel');s.append(el('h2',title));if(subtitle)s.append(el('p',subtitle,'intel-muted'));output.append(s);return s}
const fmt=n=>typeof n==='number'?Intl.NumberFormat('en-US',{notation:'compact',maximumFractionDigits:2}).format(n):'Unknown';
const usd=n=>typeof n==='number'?Intl.NumberFormat('en-US',{style:'currency',currency:'USD',notation:'compact',maximumFractionDigits:2}).format(n):'Unknown';
function kpi(grid,label,value,note,source){const c=append(el('div',null,'intel-kpi'),el('small',label),el('strong',value),el('small',note));if(source)c.append(el('br'),href(source,'Source ↗'));grid.append(c)}
function filingLine(p,r){const div=el('div',null,'intel-record');div.append(pill(r.form),el('span',r.filed+' · '+r.accession),el('br'),href(r.document||r.url,'Original filing ↗'));p.append(div)}
function evidenceRecord(parent,row,hit){const a=el('article',null,'intel-record');a.append(pill(hit.category,'caution'),pill(row.form),el('span',row.filed),el('blockquote',hit.excerpt));for(const q of hit.qualifiers||[])a.append(pill(q,'caution'));a.append(el('p','Automated text match; context and current status are not verified.','intel-muted'),href(row.document,'Read original filing ↗'));parent.append(a)}
function dilution(d){
 const fin=d.financials||{},hist=d.shares_history||[],last=hist.at(-1),grid=el('div',null,'intel-grid');output.append(grid);
 if(last)kpi(grid,'Reported shares outstanding',fmt(last.shares),'As of '+last.asof,last.url);
 if(fin.cash)kpi(grid,'Cash & equivalents',usd(fin.cash.value),'Period end '+fin.cash.end,fin.cash.url);
 if(fin.operating_cash_flow)kpi(grid,'Operating cash flow',usd(fin.operating_cash_flow.value),fin.operating_cash_flow.start+' to '+fin.operating_cash_flow.end,fin.operating_cash_flow.url);
 if(fin.runway_months!=null)kpi(grid,'Estimated cash runway',fin.runway_months+' mo.','Historical operating burn; excludes financing and debt obligations');
 const v=panel('Reviewed financing terms','Dated disclosure terms, not live selling pressure. Quantities may overlap; do not sum them.');
 if(!d.reviewed.length)v.append(el('p','No source-reviewed financing terms for this issuer. Registration evidence does not establish available share supply.'));
 for(const r of d.reviewed){const x=el('article',null,'intel-record');x.append(pill(r.status,r.status==='issued'?'reviewed':'caution'),el('strong',r.kind+' · '+r.asof));if(r.price!=null)x.append(el('p','$'+Number(r.price).toLocaleString('en-US',{maximumFractionDigits:6}),'intel-reference'));x.append(el('p',r.label),el('p',r.basis,'intel-muted'),href(r.source,'Original source ↗'));v.append(x)}
 if(hist.length){const p=panel('Reported share-count history','Raw issuer cover-page observations; not split adjusted. Changes can reflect splits, issuance, reporting basis or other events.');const max=Math.max(1,...hist.map(x=>x.shares));
 for(const r of hist){const bar=el('div',null,'intel-bar');bar.style.width=(100*r.shares/max)+'%';p.append(append(el('div',null,'intel-history'),href(r.url,r.asof),bar,el('span',fmt(r.shares))))}}
 if(d.registrations.length){const z=panel('Registration lifecycle','Grouped by exact registration number. EFFECT is not evidence of actual issuance or remaining capacity.');
 for(const r of d.registrations){const x=el('details');x.append(el('summary',r.file_number+' · '+r.status),el('p','Latest event: '+r.latest_date,'intel-muted'));for(const event of r.events)filingLine(x,event);z.append(x)}}
 const hits=d.documents.flatMap(r=>r.financing.map(hit=>({r,hit})));if(hits.length){const e=panel('Automated financing evidence','Keyword-based document analysis. Inspect the source before drawing conclusions.');filterEvidence(e,hits);}
}
function filterEvidence(p,hits){const list=el('div'),select=el('select');select.setAttribute('aria-label','Filter evidence category');select.append(el('option','All categories'));for(const c of [...new Set(hits.map(x=>x.hit.category))].sort())select.append(el('option',c));const controls=append(el('div',null,'intel-filters'),select);p.append(controls,list);function draw(){list.replaceChildren();const rows=hits.filter(x=>select.selectedIndex===0||x.hit.category===select.value);list.append(el('p',rows.length+' evidence matches','intel-muted'));if(!rows.length)list.append(el('p','No matching text in the available primary documents. Coverage may be incomplete.'));for(const {r,hit} of rows)evidenceRecord(list,r,hit)}select.addEventListener('change',draw);draw()}
function catalysts(d){
 const docs=d.documents.filter(r=>/^(8-K|6-K)(\/A)?$/.test(r.form));const events=d.filings.filter(r=>/^(8-K|6-K)(\/A)?$/.test(r.form));const hits=docs.flatMap(r=>r.catalysts.map(hit=>({r,hit})));
 if(hits.length){const p=panel('Catalyst evidence','Automated text leads, not independently verified events.');filterEvidence(p,hits)}
 const l=panel('Recent event filings','SEC item classifications are disclosure subjects, not verification of an underlying outcome.');if(!events.length)l.append(el('p','No event filing references in the captured window.'));
 for(const r of events){const x=el('div',null,'intel-record');x.append(pill(r.form),pill(docs.some(a=>a.accession===r.accession)?'Primary text analyzed':'Metadata only'),el('span',r.filed+' · '),href(r.document,'Original filing ↗'));for(const item of (d.filing_items?.[r.accession]||[]))x.append(el('p','Item '+item.code+' · '+item.label,'intel-muted'));l.append(x)}
}
let index=[],serial=0;
async function load(value){const id=++serial;const q=value.trim().toUpperCase();const item=index.find(x=>x.ticker===q||x.company.toUpperCase()===q||`${x.ticker} — ${x.company}`.toUpperCase()===q);
 output.replaceChildren();if(!item){status.textContent='Ticker not in the current issuer universe. Select a listed symbol; no fabricated result is shown.';return}
 input.value=item.ticker;status.textContent='Loading '+item.ticker+'…';
 try{const res=await fetch('/intelligence/'+encodeURIComponent(item.ticker.toLowerCase())+'.json',{cache:'no-cache'});if(!res.ok)throw Error('Snapshot unavailable');const d=await res.json();if(id!==serial)return;
 const h=el('div',null,'intel-output-heading');h.append(el('h2',d.ticker+' · '+d.company),href('https://www.sec.gov/edgar/browse/?CIK='+d.cik,'Issuer on EDGAR ↗'));output.append(h);
 status.textContent='SEC snapshot: '+d.checked_at+' · '+d.documents.length+'/'+d.eligible_documents+' eligible primary documents analyzed';
 const other=mode==='dilution'?'catalysts':'dilution';output.append(href('/tools/'+other+'/?ticker='+encodeURIComponent(d.ticker),mode==='dilution'?'Open catalyst intelligence →':'Open dilution intelligence →'));
 if(mode==='dilution'){output.append(href('/research/financing-intelligence/?ticker='+encodeURIComponent(d.ticker)+'#fin-find-title','Open financing reference map →'));dilution(d);}else catalysts(d);
 
 history.replaceState(null,'','?ticker='+encodeURIComponent(d.ticker));
 }catch(e){if(id===serial){output.replaceChildren();status.textContent='Unable to load this snapshot. Retry later.'}}
}
$('intel-form').addEventListener('submit',e=>{e.preventDefault();load(input.value)});
(async()=>{try{const r=await fetch('/intelligence/index.json',{cache:'no-cache'});if(!r.ok)throw Error('Index unavailable');index=await r.json();for(const item of index){const o=el('option');o.value=item.ticker;o.label=item.company;$('intel-symbols').append(o)}for(const sym of ['NXL','FCUV','AKAN','CLRO'])if(index.some(x=>x.ticker===sym)){const b=el('button',sym);b.type='button';b.addEventListener('click',()=>load(sym));$('intel-suggestions').append(b)}status.textContent=index.length+' issuers available · select a ticker';const q=new URLSearchParams(location.search).get('ticker');if(q)load(q)}catch{status.textContent='Unable to load issuer index. Retry later.'}})();
})();
