(function(){
'use strict';
const SIZE=15;
function select(rows,{q='',evidence='verified',date='',sort='date'}={}){
 const query=q.trim().toLowerCase();
 return rows.filter(r=>(evidence==='all'||(evidence==='verified'?r.evidence!=='Unreviewed text match':r.evidence===evidence))&&(!date||r.date>=date)&&(!query||[r.ticker,r.kind,r.detail].join(' ').toLowerCase().includes(query))).sort((a,b)=>sort==='ticker'?a.ticker.localeCompare(b.ticker)||b.date.localeCompare(a.date):b.date.localeCompare(a.date)||a.ticker.localeCompare(b.ticker));
}
if(typeof module!=='undefined')module.exports={select,SIZE};
if(typeof document==='undefined')return;
const root=document.querySelector('[data-supply]');if(!root)return;
const get=s=>root.querySelector(s), load=get('[data-load]'), controls=get('[data-controls]'), body=get('[data-rows]'), prev=get('[data-prev]'), next=get('[data-next]'), count=get('[data-count]'), pageLabel=get('[data-page]');
let rows=[],page=0;
function el(tag,text,parent){const node=document.createElement(tag);node.textContent=text;if(parent)parent.append(node);return node;}
function link(text,url,parent){const a=el('a',text,parent);if(/^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\//.test(url)||/^\/stocks\/[a-z0-9.-]+\/$/.test(url))a.href=url;return a;}
function render(reset=false){
 if(reset)page=0;
 const selected=select(rows,{q:get('[data-search]').value,evidence:get('[data-filter]').value,date:get('[data-date]').value,sort:get('[data-sort]').value});
 const pages=Math.max(1,Math.ceil(selected.length/SIZE));page=Math.min(page,pages-1);
 body.replaceChildren();
 for(const r of selected.slice(page*SIZE,(page+1)*SIZE)){
  const tr=el('tr','',body),dateCell=el('td','',tr),description=el('td','',tr),ref=el('td','',tr);
  link(r.ticker,'/stocks/'+r.ticker.toLowerCase()+'/',el('strong','',dateCell));el('small',r.date,dateCell);
  el('span',r.evidence,description).className='supply-tag';el('strong',r.kind,description);el('p',r.detail,description);
  if(r.price!=null)el('strong','$'+Number(r.price).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:6}),ref);
  if(r.status)el('small',r.status.replaceAll('_',' '),ref);
  if(r.basis)el('small',r.basis,ref);
  link('SEC source',r.source,ref);if(r.previous_source)link('Earlier observation',r.previous_source,el('small','',ref));
 }
 if(!selected.length){const td=el('td','No matching records.',el('tr','',body));td.colSpan=3;}
 count.textContent=selected.length+' matching records · '+rows.length+' total';pageLabel.textContent='Page '+(page+1)+' of '+pages;
 prev.disabled=page===0;next.disabled=page>=pages-1;prev.hidden=next.hidden=pages<=1;
}
load.addEventListener('click',async()=>{
 load.disabled=true;load.textContent='Loading…';
 try{const res=await fetch(root.dataset.url,{credentials:'same-origin'});if(!res.ok)throw Error('HTTP '+res.status);const data=await res.json();if(!Array.isArray(data))throw Error('Invalid dataset');rows=data;controls.hidden=false;load.hidden=true;render(true);}
 catch(e){load.disabled=false;load.textContent='Retry loading records';count.textContent='Could not load full dataset. Preview remains available.';}
});
controls.addEventListener('input',()=>render(true));prev.addEventListener('click',()=>{page--;render()});next.addEventListener('click',()=>{page++;render()});
})();
