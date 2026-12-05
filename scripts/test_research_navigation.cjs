const fs=require('fs'),assert=require('assert'),vm=require('vm');
const root=process.argv[2]||'public';
const read=p=>fs.readFileSync(root+p+'/index.html','utf8');
const research=read('/research'),biotech=read('/research/biotech'),home=read(''),tools=read('/tools');
for(const page of [research,biotech,home,tools])assert(/class="?nav-biotech"?[^>]*href="?\/research\/biotech\//.test(page),'missing global Biotech navigation');
for(const page of [research,home,tools])assert(page.includes('biotech-feature'));
for(const id of ['financial-pressure','financing','events','universe-study']){
 assert(research.includes('href=#'+id)||research.includes('href="#'+id+'"'));
 assert(new RegExp('<details[^>]+id="?'+id+'(?:[" >])').test(research));
}
assert(biotech.includes('noindex'));
assert(biotech.includes('issuer-directory'));
class Details{constructor(){this.open=false}scrollIntoView(){this.scrolled=true}}
const target=new Details(),listener={},location={hash:'#financial-pressure'};
vm.runInNewContext(fs.readFileSync('assets/js/research-navigation.js','utf8'),{location,HTMLDetailsElement:Details,requestAnimationFrame:f=>f(),window:{addEventListener:(e,f)=>listener[e]=f},document:{getElementById:id=>id==='financial-pressure'?target:null,querySelectorAll:()=>[]}});
assert(target.open&&target.scrolled);
target.open=false;listener.hashchange();assert(target.open);
console.log('PASS: dedicated Biotech nav, dashboard links, closed workspaces, hash opening and noindex');
