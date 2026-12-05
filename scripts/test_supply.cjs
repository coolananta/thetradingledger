const fs=require('fs'),assert=require('assert');
const {select,SIZE}=require('../assets/js/supply.js');
const records=[{ticker:'NXL',date:'2026-11-01',evidence:'Source reviewed',kind:'Warrant',detail:'Terms'},{ticker:'ABC',date:'2026-11-03',evidence:'Unreviewed text match',kind:'Warrant',detail:'Mention'}];
assert.equal(select(records).length,1);assert.equal(select(records,{evidence:'all'}).length,2);assert.equal(select(records,{evidence:'all',q:'ABC'}).length,1);assert.equal(select(records,{date:'2026-11-02'}).length,0);assert.equal(SIZE,15);
const root=process.argv[2]||'public';
const summary=JSON.parse(fs.readFileSync('data/supply-summary.json'));
for(const [slug,d] of Object.entries(summary)){
 const html=fs.readFileSync(root+'/research/'+slug+'/index.html','utf8');
 const rows=JSON.parse(fs.readFileSync(root+'/supply/'+slug+'.json'));
 assert.equal(rows.length,d.count);assert.equal(rows.filter(x=>x.evidence!=='Unreviewed text match').length,d.verified);
 assert.equal(/noindex, follow/.test(html),!d.indexable);
 assert(html.includes('/supply/'+slug+'.json'));assert((html.match(/<tr\b/g)||[]).length<=16);
 for(const r of rows)assert(r.source.startsWith('https://www.sec.gov/Archives/edgar/data/'));
}
console.log('PASS: supply dataset, evidence separation, filters, preview size and SEO policy');
