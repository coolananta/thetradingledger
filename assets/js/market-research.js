(()=>{'use strict';
function compare(a,b,field,direction){
 const x=a[field]??'',y=b[field]??'';
 if(x===''||y==='')return x===''?(y===''?0:1):-1;
 const numeric=['runway','working','cash','proceeds','price'].includes(field);
 const c=numeric?Number(x)-Number(y):String(x).localeCompare(String(y));
 return direction==='desc'?-c:c;
}
function matches(d,opts,key){
 const query=opts.q.trim().toUpperCase();if(query&&!(d.search||d.ticker||'').toUpperCase().includes(query))return false;
 if(opts.date&&(!d.date||d.date<opts.date))return false;
 if(opts.filter==='all'||!opts.filter)return true;
 if(key==='financial'){
  const val=k=>d[k]!==''&&d[k]!=null?Number(d[k]):null;
  if(opts.filter==='runway')return val('runway')!==null&&val('runway')<=3;
  if(opts.filter==='deficit')return val('working')!==null&&val('working')<0;
  if(opts.filter==='proceeds')return val('proceeds')!==null&&val('proceeds')>0;
 }
 return d.filter===opts.filter;
}
if(typeof module!=='undefined'&&module.exports)module.exports={matches,compare};
if(typeof document==='undefined')return;
for(const controls of document.querySelectorAll('[data-controls]')){
 const key=controls.dataset.controls,body=document.querySelector('[data-body="'+key+'"]'),rows=[...body.querySelectorAll('tr')],count=document.querySelector('[data-count="'+key+'"]'),empty=document.querySelector('[data-empty="'+key+'"]'),more=document.querySelector('[data-more="'+key+'"]');
 const get=role=>controls.querySelector('[data-role="'+role+'"]')?.value||'';
 let limit=key==='events'?30:Infinity;
 function render(){
  const opts={q:get('search'),filter:get('filter'),date:get('date')},[field,direction]=get('sort').split(':');
  const sorted=rows.slice().sort((a,b)=>compare(a.dataset,b.dataset,field,direction));
  let found=0;for(const row of sorted){const match=matches(row.dataset,opts,key);if(match)found++;row.hidden=!(match&&found<=limit);body.append(row)}
  count.textContent=Math.min(found,limit)+' of '+found+' matching '+(key==='financial'?'issuers':'records');empty.hidden=found>0;if(more)more.hidden=found<=limit;
 }
 for(const field of controls.querySelectorAll('input,select'))field.addEventListener('input',()=>{limit=key==='events'?30:Infinity;render()});
 if(more)more.addEventListener('click',()=>{limit+=30;render()});render();
}
})();
