const fs=require('fs'),vm=require('vm'),assert=require('assert');
class E{
 constructor(tag){this.tagName=tag;this.children=[];this.textContent='';this.value='';this.selectedIndex=0;this.handlers={};this.style={};this.dataset={};}
 append(...a){this.children.push(...a)} replaceChildren(...a){this.children=a}
 addEventListener(k,f){this.handlers[k]=f} setAttribute(){}
 get all(){return this.textContent+' '+this.children.map(c=>c.all||'').join(' ')}
}
const js=fs.readFileSync('assets/js/intelligence.js','utf8');
const index=JSON.parse(fs.readFileSync('static/intelligence/index.json'));
async function run(mode,ticker){
 const nodes=Object.fromEntries(['intel','intel-output','intel-status','intel-ticker','intel-form','intel-symbols','intel-suggestions'].map(k=>[k,new E('div')]));
 nodes.intel.dataset.mode=mode;
 const origin='http://localhost';
 vm.runInNewContext(js,{document:{getElementById:k=>nodes[k],createElement:t=>new E(t)},location:{origin,search:'?ticker='+ticker},history:{replaceState(){}},URL,URLSearchParams,Intl,fetch:async path=>({ok:true,json:async()=>JSON.parse(fs.readFileSync('static'+path))})});
 const flush=()=>new Promise(r=>setImmediate(r));await flush();await flush();
 assert(nodes['intel-output'].all.includes(ticker));
 for(const unwanted of ['Verified current float','Actual intraday issuance','Live news coverage','Event filing references'])assert(!nodes['intel-output'].all.includes(unwanted),unwanted);
 if(mode==='dilution'){assert(nodes['intel-output'].all.includes('Reviewed financing terms'));assert(nodes['intel-output'].all.includes('$15'));}
 assert(nodes['intel-status'].textContent.includes('eligible primary'));
 assert(nodes['intel-symbols'].children.length===index.length);
 nodes['intel-ticker'].value='FCUV';nodes['intel-form'].handlers.submit({preventDefault(){}});await flush();
 assert(nodes['intel-output'].all.includes('FCUV'));
 if(mode==='catalysts')assert(nodes['intel-output'].all.includes('Item 8.01'));
 nodes['intel-ticker'].value='NOTAREALTICKER';nodes['intel-form'].handlers.submit({preventDefault(){}});await flush();
 assert(nodes['intel-status'].textContent.includes('not in'));assert(nodes['intel-output'].children.length===0);
}
(async()=>{await run('dilution','NXL');await run('catalysts','NXL');console.log('PASS: ticker loading, search, both dashboards, event classifications, unsupported ticker handling')})().catch(e=>{console.error(e);process.exitCode=1});
