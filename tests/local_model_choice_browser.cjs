// Offline browser smoke test. All HTTP requests are intercepted, including Ollama.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const preferred='medllama2:latest', english='medgemma:27b', manual='qwen3.8:27b';
async function check(browser,route,present){
  const page=await browser.newPage({serviceWorkers:'block'});
  page.setDefaultTimeout(5000);
  const errors=[],posts=[],generations=[];
  page.on('pageerror',e=>errors.push(e.message));
  const names=JSON.parse(fs.readFileSync(path.join(root,'public-models.json'))).models;
  assert.equal(new Set(names).size,15);
  const models=names.map(name=>({name,role:'Korean and English text',installed:present||name!==preferred}));
  await page.route('**/*',r=>{
    const url=new URL(r.request().url()),p=url.pathname==='/'+route?'/'+route+'.html':url.pathname;
    const json=value=>r.fulfill({json:value,headers:{'Access-Control-Allow-Origin':'*'}});
    if(r.request().method()==='POST')posts.push(url);
    if(p==='/api/show')return json({details:{},model_info:{'test.context_length':r.request().postDataJSON().model===preferred?4096:16384},capabilities:['completion']});
    if(p==='/api/generate'){
      const body=r.request().postDataJSON();generations.push(body);
      return json({model:body.model,done:true,done_reason:'stop',response:JSON.stringify(body.model===preferred?{passages:[body.prompt.split('. ')[0]+'.']}:{findings:[],missing_context:['Synthetic only']})});
    }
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
  await wait(present?preferred:'');
  if(!present)assert.match(await choice.locator('option:checked').textContent(),/choose/i);
  if(present)for(const name of names)assert.equal(await choice.locator('option[value="'+name+'"]').count(),1);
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
  await switchTo('en');await wait(present?preferred:'');
  await switchTo('ko');await wait(manual);
  if(route==='review'&&present){
    const categories=await page.locator('#report-type option').evaluateAll(opts=>opts.map(o=>o.value));
    assert.equal(categories.length,6);
    for(const lang of ['en','ko']){
      await switchTo(lang);
      const text=lang==='ko'?'가상 보고서. 추가 검토가 필요합니다.':'Fictional report. Review requested.';
      for(const name of names){
        await choice.selectOption(name);
        for(const type of categories){
          await page.selectOption('#report-type',type);
          await page.fill('#report',text);
          await page.check('#complete-confirm');
          await page.click('#analyze');
          await page.waitForFunction(()=>!document.querySelector('#model').disabled);
          const body=generations.at(-1);
          assert.equal(body.model,name);
          assert.equal(body.prompt,text);
          assert.ok(body.system.endsWith('Report category: '+type+'.'));
          assert.equal(await page.locator('#result p').count()>0,true);
          if(name===preferred)assert.equal(await page.locator('#result article blockquote').textContent(),text.split('. ')[0]+'.');
        }
      }
    }
    assert.equal(generations.length,180);
    console.log('180 EN/KO report routing checks passed with mocked Ollama');
  }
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
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE||undefined});
  try{for(const route of ['private','review','reports'])for(const present of [true,false])await check(browser,route,present);}
  finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
