const assert=require('assert'),fs=require('fs'),vm=require('vm');
const {matches,compare}=require('../assets/js/market-research.js');
const f={q:'',filter:'runway',date:''};
assert(matches({runway:'0'},f,'financial'));assert(!matches({runway:''},f,'financial'));assert(!matches({runway:'3.1'},f,'financial'));
assert(matches({working:'-1'},{...f,filter:'deficit'},'financial'));assert(!matches({working:''},{...f,filter:'deficit'},'financial'));
assert(matches({ticker:'NXL',search:'NXL warrants'},{...f,q:'warrants',filter:'all'},'financing'));
assert(!matches({date:'2026-10-01'},{...f,date:'2026-11-01',filter:'all'},'events'));
assert(compare({runway:''},{runway:'5'},'runway','asc')>0);assert(compare({price:''},{price:'2'},'price','desc')>0);assert(compare({runway:'10'},{runway:'2'},'runway','asc')>0);
const html=fs.readFileSync((process.argv[2]||'public')+'/research/index.html','utf8');
for(const key of ['financial','financing','events'])assert(html.includes('data-body='+key)||html.includes('data-body="'+key+'"'));
assert(html.includes('Covered-universe financial study'));
assert(html.includes('NXL'));assert(html.includes('Source reviewed'));assert(html.includes('Registration metadata'));
// verify dataset counts in generated HTML rather than assuming fixed market data
const counts={};for(const m of html.matchAll(/<tbody\b[^>]*data-body=(?:"([^"]+)"|([^\s>]+))[^>]*>([\s\S]*?)<\/tbody>/g))counts[m[1]||m[2]]=(m[3].match(/<tr\b/g)||[]).length;
assert(counts.financial>0&&counts.financing>0&&counts.events>0);
console.log('PASS: market screener filter/sort, missing-value behavior, date filtering, rendered records',counts);
// Exercise the real DOM controller with a minimal DOM double.
function node(dataset={}){return {dataset,hidden:false,textContent:'',value:'',handlers:{},addEventListener(k,f){this.handlers[k]=f}}}
const rows=[node({ticker:'NXL',runway:'1',working:'-10'}),node({ticker:'FCUV',runway:'',working:'10'}),node({ticker:'VEEA',runway:'5',working:'-3'})];
const search=node(),filter=node(),sort=node();filter.value='all';sort.value='runway:asc';
const count=node(),empty=node();let ordered=[];
const control={dataset:{controls:'financial'},querySelector:s=>s.includes('search')?search:s.includes('filter')?filter:s.includes('sort')?sort:null,querySelectorAll:()=>[search,filter,sort]};
const body={querySelectorAll:()=>rows,append(r){ordered.push(r)}};
vm.runInNewContext(fs.readFileSync('assets/js/market-research.js','utf8'),{document:{querySelectorAll:()=>[control],querySelector:s=>s.includes('data-body')?body:s.includes('data-count')?count:s.includes('data-empty')?empty:null}});
assert.deepEqual(ordered.map(r=>r.dataset.ticker),['NXL','VEEA','FCUV']);
filter.value='runway';ordered=[];filter.handlers.input();assert.equal(rows.filter(r=>!r.hidden).length,1);assert(!rows[0].hidden);
search.value='ZZZ';search.handlers.input();assert(empty.hidden===false);assert(count.textContent.startsWith('0 of 0'));
console.log('PASS: actual filter controller, results count, empty state, sorted DOM order');
