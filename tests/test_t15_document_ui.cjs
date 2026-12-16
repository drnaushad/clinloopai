'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const TEXT='SYNTHETIC native 한국어 8 mm',REVIEW={findings:[],missing_context:[]};
const CODE='synthetic_gateway_code_'+'x'.repeat(32);
const ok=x=>({ok:true,status:200,json:async()=>x});
function page({search='',fileRun=null,localRun=async()=>JSON.stringify(REVIEW),researchRun=async()=>validate(REVIEW,TEXT),localConnect=async()=>['synthetic'],researchConnect=async()=> 'synthetic-api',schemaFetch=async()=>ok({type:'object'})}={}){
  const ids=['mode','provider','provider-destination','provider-consent','local-options','research-options','connect','disconnect','status','model','report','report-file','analyze','local-address','research-address','gateway-code','local-confirm','research-confirm','report-type','complete-confirm','result','sample','clear','report-budget','review-readiness','choose-local','choose-openai','choose-anthropic','choose-gemini','connection-summary','personal-setup-link','check-source','load-file','file-address','file-code','file-confirm','ocr-language','file-preview'];
  const el={},events={},windowEvents={},calls=[],documentEvents={};
  for(const id of ids)el[id]={value:'',checked:false,children:[],files:[],attrs:{},setAttribute(k,v){this.attrs[k]=v;},addEventListener:(n,f)=>{events[id+':'+n]=f;},replaceChildren(...xs){this.children=xs;},append(...xs){this.children.push(...xs);}};
  el.mode.value='local';el.provider.value='openai';el['local-address'].value='http://127.0.0.1:11434';el['research-address'].value='http://127.0.0.1:18127';el['report-type'].value='radiology-text';
  const api=require('../js/report-review.js');
  const context={document:{documentElement:{lang:'en'},getElementById:id=>el[id],createTextNode:text=>({textContent:text}),createElement:()=>({children:[],addEventListener(){},click(){},append(...xs){this.children.push(...xs);}}),addEventListener:(n,f)=>{documentEvents[n]=f;}},
    Option:function(text,value){this.text=text;this.value=value;},fetch:schemaFetch,setInterval(){},Date,TextDecoder,TextEncoder,
    window:{URLSearchParams,location:{search},fetch:async()=>ok({type:'object'}),addEventListener:(n,f)=>{windowEvents[n]=f;},
      ClinLoopPrivate:{Workspace:class{clear(v){calls.push(['localClear',v]);}async connect(){calls.push(['localConnect']);return localConnect();}async run(){calls.push(['localRun']);return localRun();}}},
      ClinLoopReportReview:{...api,Research:class{clear(){calls.push(['researchClear']);}async connect(){calls.push(['researchConnect']);return researchConnect();}async run(){calls.push(['researchRun']);return researchRun();}}}}};
  if(fileRun)context.window.ClinLoopFileImport={kind:require('../js/report-file-import.js').kind,Importer:class{clear(){}async run(){return fileRun();}}};
  vm.runInNewContext(fs.readFileSync(process.env.T15_PAGE_SOURCE||require.resolve('../js/report-review-page.js'),'utf8'),context);
  return{el,events,windowEvents,calls,documentEvents};
}

function doc(extra={}){return {text:TEXT,kind:'pdf',pages:[{number:1,text:TEXT,method:'ocr',reconciliation:'discrepant',representations:[{method:'pdf-text',text:TEXT},{method:'ocr',text:'SYNTHETIC OCR 한국어 9 mm'}]}],page_count:1,sha256:'0'.repeat(64),text_review_allowed:false,source_envelope:{envelope_id:'1'.repeat(64)},...extra};}
function texts(node){return [node.textContent||'',...(node.children||[]).flatMap(texts)].join('\n');}
async function load(data){const p=page({fileRun:async()=>data});p.el['report-file'].files=[{name:'synthetic.pdf',size:500}];await p.events['load-file:click']();return p;}
test('native and OCR representations and conflicting status stay separately visible',async()=>{
 const p=await load(doc());const t=texts(p.el['file-preview']);assert(t.includes(TEXT));assert(t.includes('SYNTHETIC OCR 한국어 9 mm'));assert(t.includes('Native extracted text'));assert(t.includes('OCR-derived text'));assert(t.includes('Human reconciliation required'));assert(t.includes('completeness is unknown'));assert(t.includes('Download verified original'));assert(p.el['complete-confirm'].disabled);
});
test('unversioned legacy preview cannot become complete model input',async()=>{const p=await load(doc({source_envelope:undefined,text_review_allowed:true}));assert(p.el['complete-confirm'].disabled);assert(p.el.analyze.disabled);});
test('editing imported text blocks inherited completeness without altering retained original preview',async()=>{const p=await load(doc({text_review_allowed:true}));const before=texts(p.el['file-preview']);p.el.report.value='SYNTHETIC edited';p.events['report:input']();assert.equal(texts(p.el['file-preview']),before);assert(p.el['complete-confirm'].disabled);assert(p.el.analyze.disabled);});
test('new provenance interface labels have Korean translations; source text remains literal',()=>{
 const copy=fs.readFileSync(require.resolve('../js/interface-copy.js'),'utf8');for(const label of ['Download verified original (synthetic only)','Native extracted text (not original bytes)','OCR-derived text (not original bytes)','Evidence unavailable or changed. Reimport the original source.'])assert(copy.includes(JSON.stringify(label)+': '));
 const source=fs.readFileSync(require.resolve('../js/report-review-page.js'),'utf8');assert(source.includes('ui.source(pre,view.text)'));assert(!source.includes('innerHTML'));
});
