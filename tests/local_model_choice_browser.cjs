// Offline browser smoke test. All HTTP requests are intercepted, including Ollama.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const preferred='exaone4.5:33b', english='medgemma:27b', manual='qwen3.8:27b';
async function check(browser,route,present){
  const page=await browser.newPage({serviceWorkers:'block'});
  page.setDefaultTimeout(5000);
  const errors=[],posts=[];
  page.on('pageerror',e=>errors.push(e.message));
  const models=[english,manual,'exaone3.5:7.8b',preferred].map(name=>({name,role:'Korean and English text',installed:present||name!==preferred}));
  await page.route('**/*',r=>{
    const url=new URL(r.request().url()),p=url.pathname==='/'+route?'/'+route+'.html':url.pathname;
    const json=value=>r.fulfill({json:value,headers:{'Access-Control-Allow-Origin':'*'}});
    if(r.request().method()==='POST')posts.push(url);
    if(p==='/api/tags')return json({models:[...models.filter(m=>m.installed),{name:'fake:cloud'}]});
    if(p==='/public-models.json')return json({enabled:true,base_url:'https://gateway.invalid'});
    if(p==='/health')return json({ok:true});
    if(p==='/api/v1/demo/models')return json({models});
    if(p==='/api/v1/demo/reports')return json({note:'Synthetic',cases:[{id:'A',title:'Example',teaches:'Example'}]});
    if(p==='/api/v1/demo/reports/A')return json({id:'A',title:'Example',teaches:'Example',text:'Synthetic',rules:[],model_reading:{items:[],available:false},model:{name:english}});
    if(p.endsWith('/live'))return json({available:false});
    if(url.origin==='https://app.invalid' && /^\/(?:[a-z-]+\.html|(?:css|js)\/[\w.-]+|data\/report_review_schema\.json)$/.test(p)){
      const file=path.join(root,p);
      if(fs.existsSync(file))return r.fulfill({path:file});
    }
    return r.abort();
  });
  await page.goto('https://app.invalid/'+route+'.html?lang=en');
  if(route!=='reports'){
    await page.check(route==='review'?'#local-confirm':'#local-only');
    await page.click('#connect');
  }
  const selector='select[data-local-models]';
  const choice=page.locator(selector);
  const wait=async value=>page.waitForFunction(([s,v])=>!document.querySelector(s).disabled&&document.querySelector(s).value===v,[selector,value]).catch(async e=>{console.log(route,value,errors,await page.locator("#status").textContent(),await choice.inputValue(),page.url());throw e;});
  await wait(english);
  const switchTo=async lang=>page.locator('#lang-opt-'+lang).evaluate(b=>b.click());
  await switchTo('ko');
  await wait(present?preferred:'');
  assert.equal(await choice.locator('option[value="fake:cloud"]').count(),0);
  if(!present)assert.match(await choice.locator('option:checked').textContent(),/선택/);
  if(route==='reports')assert.match(await choice.locator('option').first().textContent(),/한국어 및 영어/);
  if(!present)assert.equal(await page.locator(route==='reports'?'#live':route==='private'?'#run':'#analyze').isDisabled(),true);
  assert.equal(posts.length,0);
  if(route==='reports'&&present){
    await page.click('#live');
    assert.equal(posts[0].searchParams.get('model'),preferred);
  }
  await choice.selectOption(manual);
  await switchTo('en');await wait(english);
  await switchTo('ko');await wait(manual);
  await page.reload();
  if(route!=='reports'){
    await page.check(route==='review'?'#local-confirm':'#local-only');
    await page.click('#connect');
  }
  await wait(present?preferred:'');
  assert.deepEqual(errors,[]);
  console.log(route,present?'Korean default':'explicit alternative','passed');
  await page.close();
}
(async()=>{
  const browser=await chromium.launch({headless:true});
  try{for(const route of ['private','review','reports'])for(const present of [true,false])await check(browser,route,present);}
  finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
