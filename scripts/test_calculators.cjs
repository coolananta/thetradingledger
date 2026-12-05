const assert=require('assert'),fs=require('fs'),{calculate}=require('../assets/js/calculators.js');
const slugs=['reverse-split','share-dilution','atm-offering','warrant-overhang','float-rotation','short-locate-cost','cash-runway','days-to-cover','convertible-debt','baby-shelf'];
const expected=[[9.3,1000000],[2000000,6000000,50,100/3],[4000000,8000000,100,50],[2000000,6000000,50,100/3,5000000,3000000],[185/12],[130,500,370,4.87,2.6],[800000,4.75],[3],[1600000,5600000,40,160/5.6],[8000000,5000000,5000000]];
const root=process.argv[2]||'public';
for(const [i,slug] of slugs.entries()){
 const meta=JSON.parse(fs.readFileSync('content/calculators/'+slug+'.md'));
 const x=Object.fromEntries(meta.fields.map(f=>[f.id,f.example]));
 const result=calculate(slug,x);
 assert.equal(result.length,expected[i].length);
 result.forEach((r,j)=>assert(Math.abs(r.value-expected[i][j])<1e-7,slug+': '+r.label));
 assert.throws(()=>calculate(slug,{...x,[meta.fields[0].id]:''}));
 assert.throws(()=>calculate(slug,{...x,[meta.fields[0].id]:-1}));
 const html=fs.readFileSync(root+'/calculators/'+slug+'/index.html','utf8');assert(html.includes('data-calculator='+slug)||html.includes('data-calculator="'+slug+'"'));assert(html.includes('Worked example'));assert(html.includes('Interpretation and limitations'));assert(!html.includes('noindex, follow'));
}
assert.throws(()=>calculate('baby-shelf',{float:75000000,sold:0,capacity:1000000}));
assert.equal(calculate('baby-shelf',{float:15000000,sold:6000000,capacity:1000000})[2].value,0);
assert.throws(()=>calculate('short-locate-cost',{shares:1000,located:999,entry:5,cover:4,locate:0,fees:0}));
assert.throws(()=>calculate('float-rotation',{volume:10,float:0}));
assert.throws(()=>calculate('cash-runway',{cash:100,burn:0,months:3}));
assert.throws(()=>calculate('warrant-overhang',{shares:100,quantity:100,strike:2,price:3,exercise:101}));
console.log('PASS: 10 calculation examples, invalid input paths, page rendering and indexing');
