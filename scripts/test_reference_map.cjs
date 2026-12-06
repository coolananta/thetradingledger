const assert=require("assert"), fs=require("fs"), vm=require("vm");
const root=process.argv[2]||"public";
const stock=t=>fs.readFileSync(root+"/stocks/"+t+"/index.html","utf8");
for(const t of ["nxl","clro","fcuv","veee","akan"]){
 const html=stock(t);assert(html.includes("financing-reference-levels"), t);
 assert(html.includes("Disclosed price levels"),t);
 assert(html.includes("Automated nominal price leads")||html.includes("Reviewed prices requiring separate interpretation"),t);
}
assert(stock("clro").includes("437,500 warrants"));
assert(stock("clro").includes("Cancelled / terminated as reported"));
assert(stock("fcuv").includes("Series B warrant"));
assert(stock("nxl").includes("92% of lowest daily VWAP"));assert(stock("nxl").includes("Reviewed price ruler"));assert(!stock("nxl").includes("ZgotmplZ"));
assert(stock("veee").includes("14.06"));
assert(stock("akan").includes("Reviewed prices requiring separate interpretation"));
const dir=fs.readFileSync(root+"/research/financing-intelligence/index.html","utf8");
assert(dir.includes("Reviewed reference price maps"));assert(dir.includes("#financing-reference-levels"));
function node(dataset={}){return {dataset,hidden:false,value:"",checked:false,textContent:"",handlers:{},addEventListener(k,f){this.handlers[k]=f}}}
const quote=node(),confirm=node(),filter=node(),controls=node(),msg=node(),none=node();filter.value="all";
const rows=[node({status:"issued",price:"9.3"}),node({status:"potentially_issuable",price:"15"}),node({status:"terminated",price:"5"})];
rows.forEach(r=>{const distance=node();r.distance=distance;r.querySelector=()=>distance});
const input=node(),output=node(),control=node(),formula=node({multiplier:"0.92"});
formula.querySelector=k=>({"[data-ref-formula-input]":input,"[data-ref-formula-result]":output,"[data-ref-formula-control]":control}[k]);
const scale=node({low:"9.3",high:"15"}), marker=node(), axisNote=node();marker.attrs={hidden:""};marker.setAttribute=(k,v)=>marker.attrs[k]=v;marker.removeAttribute=k=>delete marker.attrs[k];
const nodes={"[data-ref-scale]":scale,"[data-ref-marker]":marker,"[data-ref-axis-note]":axisNote,"[data-ref-controls]":controls,"[data-ref-filter]":filter,"[data-ref-quote]":quote,"[data-ref-confirm]":confirm,"[data-ref-message]":msg,"[data-ref-none]":none};
const doc={querySelector:()=>({querySelector:k=>nodes[k],querySelectorAll:k=>k==="[data-ref-level]"?rows:[formula]})};
vm.runInNewContext(fs.readFileSync("assets/js/reference-map.js","utf8"),{document:doc});
assert(rows.every(r=>!r.hidden&&r.distance.hidden));quote.value="10";quote.handlers.input();assert(rows.every(r=>r.distance.hidden));
confirm.checked=true;confirm.handlers.change();assert.equal(rows[0].distance.textContent,"-7.00% vs quote");assert.equal(rows[1].distance.textContent,"+50.00% vs quote");assert(marker.attrs.hidden===undefined);assert(Math.abs(Number(marker.attrs.x1)-(25+950*(10-9.3)/(15-9.3)))<1e-7);
quote.value="20";quote.handlers.input();assert.equal(marker.attrs.hidden,"");assert(axisNote.textContent.includes("above"));
filter.value="potentially_issuable";filter.handlers.change();assert(rows[0].hidden&&!rows[1].hidden&&rows[2].hidden);
quote.value="-1";quote.handlers.input();assert(rows[1].distance.hidden);
quote.value="1e-300";quote.handlers.input();assert(rows[1].distance.hidden);
input.value="5";input.handlers.input();assert.equal(output.textContent,"Illustrative: $4.6 / share");
input.value="0";input.handlers.input();assert.equal(output.textContent,"");
console.log("PASS: reference map render, distinct status, quote basis gate, filters, variable-price math.");
