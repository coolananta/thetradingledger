const {chromium}=require('playwright'),assert=require('assert'),{spawn}=require('child_process');
(async()=>{
const server=spawn('python',['-m','http.server','8765','--bind','127.0.0.1','--directory','public'],{stdio:'ignore'});
let browser;
try{
 await new Promise(r=>setTimeout(r,500));
 browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1280,height:900}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8765/tools/dilution/?ticker=NXL');
 await page.locator('#intel-output h2').first().waitFor();assert((await page.locator('#intel-output').innerText()).includes('$15'));assert(!(await page.locator('#intel-output').innerText()).includes('Actual intraday issuance'));
 await page.getByRole('link',{name:'Open catalyst intelligence'}).click();await page.locator('#intel-output h2').first().waitFor();assert((await page.locator('#intel-output').innerText()).includes('Recent event filings'));
 await page.locator('#intel-ticker').fill('FCUV');await page.getByRole('button',{name:'Analyze'}).click();await page.locator('#intel-output h2').first().waitFor();assert((await page.locator('#intel-output').innerText()).includes('FCUV'));assert((await page.locator('#intel-output').innerText()).includes('Item 8.01'));
 await page.locator('#intel-ticker').fill('NOTAREALTICKER');await page.getByRole('button',{name:'Analyze'}).click();assert((await page.locator('#intel-status').innerText()).includes('not in'));
 await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:8765/tools/dilution/?ticker=CLRO');await page.locator('#intel-output h2').first().waitFor();assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));assert.deepEqual(errors,[]);
 console.log('PASS: Chromium desktop/mobile, ticker search, invalid ticker, cross-tool navigation, reviewed prices, SEC item codes, no JS errors or mobile overflow.');
}finally{if(browser)await browser.close();server.kill()}
})().catch(e=>{console.error(e);process.exitCode=1});
