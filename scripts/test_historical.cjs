const assert=require('assert'),fs=require('fs');
const root=process.argv[2]||'public';
const data=JSON.parse(fs.readFileSync('data/historical-summary.json'));
const events=JSON.parse(fs.readFileSync('data/historical-events.json'));
assert.equal(data.total,events.length);assert.equal(new Set(events.map(e=>e.id)).size,events.length);
for(const e of events)assert(e.source.startsWith('https://www.sec.gov/Archives/edgar/data/'));
const html=fs.readFileSync(root+'/research/historical/index.html','utf8');
const enough=new Set((data.results.stats||[]).filter(r=>r.sufficient).map(r=>r.group)).size>=2;
assert.equal(/noindex, follow/.test(html),!enough);
if(!data.results.stats)assert(html.includes('Price outcomes not yet available'));
for(const s of data.results.stats||[]){assert.equal(s.eligible,s.n+s.missing+s.overlap+s.immature);if(!s.sufficient)assert.equal(s.median,null);}
console.log('PASS: historical archive, no fabricated outcomes, coverage reconciliation and SEO gate');
