(function(){
'use strict';
function calculate(id,x){
 const n=(k,positive=false)=>{const v=x[k];if(v===undefined||String(v).trim()===''||!Number.isFinite(Number(v))||Number(v)<0||(positive&&Number(v)<=0))throw Error('Enter a valid '+k+' value.');return Number(v)};
 const out=(label,value,unit='number')=>({label,value,unit});
 const dilution=(s,a)=>[out('Potential new shares',a),out('Expanded shares',s+a),out('Share-count expansion',100*a/s,'percent'),out('Existing ownership dilution',100*a/(s+a),'percent')];
 let r;
 switch(id){
 case 'reverse-split':{const p=n('price',true),s=n('shares'),q=n('ratio',true);if(q<1||!Number.isInteger(q))throw Error('Reverse ratio must be a whole number at least 1.');r=[out('Adjusted price',p*q,'usd'),out('Theoretical post-split shares',s/q)];break}
 case 'share-dilution':r=dilution(n('shares',true),n('new'));break;
 case 'atm-offering':r=dilution(n('shares',true),n('capacity')/n('price',true));break;
 case 'convertible-debt':r=dilution(n('shares',true),n('principal')/n('price',true));break;
 case 'warrant-overhang':{const s=n('shares',true),q=n('quantity'),k=n('strike'),p=n('price',true),e=n('exercise');if(e>100)throw Error('Exercise percentage cannot exceed 100.');const a=q*e/100;r=[...dilution(s,a),out('Gross exercise cash',a*k,'usd'),out('Intrinsic value of full series',Math.max(p-k,0)*q,'usd')];break}
 case 'float-rotation':r=[out('Float turnover',n('volume')/n('float',true),'multiple')];break;
 case 'days-to-cover':r=[out('Days to cover',n('short')/n('volume',true),'days')];break;
 case 'cash-runway':{const c=n('cash'),b=n('burn'),m=n('months',true);if(!b)throw Error('Runway is not estimable from zero outflow.');r=[out('Monthly operating burn',b/m,'usd'),out('Historical-burn runway',c/(b/m),'months')];break}
 case 'short-locate-cost':{const s=n('shares',true),l=n('located'),e=n('entry',true),c=n('cover'),f=n('locate'),o=n('fees');if(l<s)throw Error('Located shares must cover executed shares for this model.');const cost=l*f+o,g=s*(e-c);r=[out('Locate and other costs',cost,'usd'),out('Gross P&L',g,'usd'),out('Net P&L',g-cost,'usd'),out('Break-even cover',e-cost/s,'usd'),out('Required decline',100*cost/(s*e),'percent')];break}
 case 'baby-shelf':{const f=n('float'),s=n('sold'),c=n('capacity');if(f>=75000000)throw Error('This below-$75M scenario does not apply.');r=[out('One-third cap',f/3,'usd'),out('Remaining cap before registration limit',Math.max(0,f/3-s),'usd'),out('Illustrative headroom',Math.max(0,Math.min(f/3-s,c)),'usd')];break}
 default:throw Error('Unknown calculator');
 }
 if(r.some(a=>!Number.isFinite(a.value)))throw Error('Values exceed supported numeric range.');return r;
}
if(typeof module!=='undefined')module.exports={calculate};
if(typeof document==='undefined')return;
const form=document.querySelector('[data-calculator]');if(!form)return;
const output=document.getElementById('calc-results'),error=document.getElementById('calc-error'),fields=[...form.querySelectorAll('[data-field]')];
function format(r){const v=r.value.toLocaleString('en-US',{maximumFractionDigits:6});return r.unit==='usd'?'$'+v:v+({percent:'%',multiple:'×',months:' months',days:' days'}[r.unit]||'')}
function run(){output.replaceChildren();error.textContent='';try{const x=Object.fromEntries(fields.map(i=>[i.dataset.field,i.value]));if(form.dataset.calculator==='baby-shelf'&&!form.querySelector('[data-confirm]').checked)throw Error('Confirm the stated applicability assumptions first.');for(const r of calculate(form.dataset.calculator,x)){const d=document.createElement('div'),l=document.createElement('span'),v=document.createElement('strong');l.textContent=r.label;v.textContent=format(r);d.append(l,v);output.append(d)}}catch(e){error.textContent=e.message}}
form.addEventListener('submit',e=>{e.preventDefault();run()});form.addEventListener('input',e=>{if(e.target.dataset.field==='shares'&&select&&select.value){select.value='';document.getElementById('calc-source-note').textContent='Share count manually edited; verify its basis.';document.getElementById('calc-source-link').href='/stocks/'}run()});
document.getElementById('calc-example').addEventListener('click',()=>{fields.forEach(i=>i.value=i.dataset.example);if(select){select.value='';document.getElementById('calc-source-note').textContent='Worked example, not issuer data.';document.getElementById('calc-source-link').href='/stocks/'}run()});
const select=document.getElementById('calc-source');if(select)select.addEventListener('change',()=>{const option=select.selectedOptions[0],field=fields.find(i=>i.dataset.field==='shares');if(option.dataset.shares&&field){field.value=option.dataset.shares;document.getElementById('calc-source-link').href=option.dataset.source;document.getElementById('calc-source-note').textContent='Dated reported shares; not current float. '+option.textContent;run()}});
})();
