// Run against generated HTML using lightweight DOM doubles; no browser dependency.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const base=process.argv[2]||'public';
const read=p=>fs.readFileSync(base+p+'/index.html','utf8');
const script=(html,needle)=>[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/gi)].map(m=>m[1]).find(s=>s.includes(needle));
function elem(dataset={}){return {dataset,hidden:false,handlers:{},attributes:{},value:'',textContent:'',addEventListener(k,f){this.handlers[k]=f},setAttribute(k,v){this.attributes[k]=v},removeAttribute(k){delete this.attributes[k]}}}
const journal=read('/posts');
const chips=[...journal.matchAll(/data-filter=(?:"([^"]+)"|([^\s>]+))/g)].map(m=>elem({filter:m[1]||m[2]}));
const entries=[...journal.matchAll(/data-categories=(?:"([^"]+)"|([^\s>]+))/g)].map(m=>elem({categories:m[1]||m[2]}));
const count=elem(),empty=elem(),loc={hash:'',pathname:'/posts/'},handlers={};
vm.runInNewContext(script(journal,'journal-count'),{document:{querySelectorAll:s=>s==='[data-filter]'?chips:entries,getElementById:s=>s==='journal-count'?count:empty},location:loc,history:{pushState(_a,_b,s){loc.hash=s.startsWith('#')?s:''}},window:{addEventListener(k,f){handlers[k]=f}},encodeURIComponent});
assert.equal(entries.filter(e=>!e.hidden).length,entries.length);const psych=entries.filter(e=>e.dataset.categories.split(' ').includes('psychology')).length;chips.find(c=>c.dataset.filter==='psychology').handlers.click({preventDefault(){}});assert.equal(entries.filter(e=>!e.hidden).length,psych);loc.hash='';handlers.popstate();assert.equal(entries.filter(e=>!e.hidden).length,entries.length);
const stocks=read('/stocks'),field=elem(),none=elem(),cards=[...stocks.matchAll(/data-ticker=(?:"([^"]+)"|([^\s>]+))/g)].map(m=>elem({ticker:m[1]||m[2]}));
vm.runInNewContext(script(stocks,'filterStocks'),{document:{getElementById:s=>s==='stock-search'?field:none,querySelectorAll:()=>cards},location:{search:'?q=NXL'},URLSearchParams});
assert.equal(cards.filter(c=>!c.hidden).length,1);field.value='zzzzzz';field.handlers.input();assert.equal(cards.filter(c=>!c.hidden).length,0);assert.equal(none.hidden,false);
for(const path of ['/tools/premarket','/tools/filings','/tools/trade-planner','/tools/trade-review','/tools/intraday-review'])assert(read(path).includes('<h1>'),path);
assert(!read('').includes('class=post-card'));assert(read('/stocks/nxl').includes('Registration lifecycle'));assert(read('/research/filing-coverage').includes('Form frequencies'));
console.log('PASS: generated-page JavaScript logic: dynamic journal entries, psychology filter/back, ticker search/no results, five tool pages; home, lifecycle and research markup.');
