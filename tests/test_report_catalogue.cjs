'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const ui={set:(e,v)=>{e.textContent=v;},source:(e,v)=>{e.textContent=v;},reset:()=>{}};
const html=fs.readFileSync(require.resolve('../reports.html'),'utf8');
function harness(){
 const nodes={},buttons=['A','B'].map(id=>({dataset:{id},setAttribute(k,v){this[k]=v;}})),pending={};
 const context={ui,label:()=>({append(){}}),document:{querySelectorAll:()=>buttons},$:id=>nodes[id]||(nodes[id]={textContent:'',replaceChildren(){},append(){}}),getReport:p=>new Promise((resolve,reject)=>pending[p.split('/').pop()]={resolve,reject}),el:()=>({append(){}}),showReport(){},showModel(){},liveBackend:'https://synthetic.invalid'};
 vm.createContext(context);vm.runInContext('let current=null,caseEpoch=0,liveBusy=false;'+html.slice(html.indexOf('async function openCase(id)'),html.indexOf('$("live").addEventListener')),context);
 const reply=id=>({ok:true,json:async()=>({id,title:'Synthetic '+id,text:id,rules:[],model_reading:{items:[]},model:{}})});
 return {context,nodes,buttons,pending,reply};
}
test('late old report cannot replace the newly selected report',async()=>{
 const h=harness(),a=h.context.openCase('A'),b=h.context.openCase('B');
 h.pending.B.resolve(h.reply('B'));await b;h.pending.A.resolve(h.reply('A'));await a;
 assert.equal(h.nodes.title.textContent,'Synthetic B');assert.equal(h.buttons.find(b=>b['aria-current']).dataset.id,'B');
});
test('late JSON decode cannot replace a newer case',async()=>{
 const h=harness();let decode;const a=h.context.openCase('A');h.pending.A.resolve({ok:true,json:()=>new Promise(r=>decode=r)});await new Promise(setImmediate);
 const b=h.context.openCase('B');h.pending.B.resolve(h.reply('B'));await b;decode(await h.reply('A').json());await a;assert.equal(h.nodes.title.textContent,'Synthetic B');
});
test('failed old request does not overwrite a newer successful case',async()=>{
 const h=harness(),a=h.context.openCase('A'),b=h.context.openCase('B');h.pending.B.resolve(h.reply('B'));await b;h.pending.A.reject(new Error('synthetic error'));await a;assert.equal(h.nodes.title.textContent,'Synthetic B');
});
test('current failed request clears stale state and hides live action',async()=>{
 const h=harness(),a=h.context.openCase('A');h.pending.A.reject(new Error('synthetic error'));await a;assert.match(h.nodes.title.textContent,/unavailable/);assert.equal(h.nodes.live.hidden,true);
});
test('unavailable model reading clears previous provenance',()=>{
 const nodes={modelmeta:{textContent:'OLD PROVENANCE'},model:{replaceChildren(){},append(){}},modelheading:{}};
 const c={ui,label:()=>({}),$:id=>nodes[id],el:()=>({})};vm.createContext(c);vm.runInContext(html.slice(html.indexOf('function showModel('),html.indexOf('async function openCase(')),c);
 c.showModel({available:false,reason:'Unavailable'},{name:'synthetic'});assert.equal(nodes.modelmeta.textContent,'');
});
test('optional model discovery is bounded and does not gate catalogue loading',async()=>{
 const source=html.slice(html.indexOf('async function connectLiveModel()'),html.indexOf('function showReport('));
 const requests=[];const nodes={modelchoice:{options:[],replaceChildren(){},append(x){this.options.push(x);}},live:{}};
 const c={URL,AbortSignal,current:{id:'A'},liveBusy:false,$:id=>nodes[id],el:()=>({}),fetch:async(url,opts)=>{requests.push({url,opts});return {ok:true,json:async()=>url==='public-models.json'?{enabled:true,base_url:'https://synthetic.invalid'}:url.endsWith('/models')?{models:[{name:'synthetic',role:'test',installed:true}]}:{}};}};
 vm.createContext(c);vm.runInContext('let liveBackend=null;'+source,c);await c.connectLiveModel();
 assert.equal(requests.length,3);assert(requests.every(r=>r.opts.signal instanceof AbortSignal));assert.equal(nodes.live.hidden,false);
 // Execute the actual initialization with a never-resolving optional connection.
 let catalogueRequested=false;
 const init=html.slice(html.indexOf('(async () => {'),html.indexOf('</script>', html.indexOf('(async () => {')));
 const boot={ui,connectLiveModel:()=>new Promise(()=>{}),getReport:async()=>{catalogueRequested=true;return {ok:true,json:async()=>({note:'Synthetic',cases:[]})};},$:()=>({replaceChildren(){},append(){},setAttribute(){}}),document:{body:{classList:{remove(){}}}}};
 vm.createContext(boot);await vm.runInContext(init,boot);assert(catalogueRequested);
});
test('static snapshot disables unsupported input forms without changing hospital mode',()=>{
 const source=fs.readFileSync(require.resolve('../js/demo.js'),'utf8');
 const fn=source.slice(source.indexOf('function explainSnapshot()'),source.indexOf("    if (document.readyState === 'loading')"));
 const inputs=[{disabled:false},{disabled:false}];let notice='',selector='';const form={before(){},querySelectorAll:()=>inputs,addEventListener(){}};
 const c={document:{querySelector:()=>null,createElement:()=>({style:{},setAttribute(){},append(){}}),body:{prepend:n=>notice=n.textContent},querySelectorAll:s=>{selector=s;return [form];}}};vm.createContext(c);vm.runInContext(fn,c);c.explainSnapshot();
 assert.match(notice,/Synthetic snapshot/);assert(inputs.every(x=>x.disabled));assert(selector.includes('#note-form')&&selector.includes('#file-form'));
});
test('incomplete review and its actual prompt version remain visible with no retained items',()=>{
 const messages=[],nodes={modelmeta:{},model:{replaceChildren(){},append(e){messages.push(e);}},modelheading:{}};
 const c={ui,label:(_tag,_style,text)=>text,$:id=>nodes[id]};vm.createContext(c);
 vm.runInContext(html.slice(html.indexOf('function showModel('),html.indexOf('async function openCase(')),c);
 c.showModel({available:true,items:[],verification_incomplete:true,dropped:1,prompt_version:'current'},{name:'synthetic',prompt_version:'old'});
 assert.match(messages[0],/Incomplete model review/);assert.match(messages.join(' '),/withheld/);
 assert.match(nodes.modelmeta.textContent,/prompt current/);
});
test('distinct cards, collapsed corroboration and unresolved source remain separate',()=>{
 const elements=[];
 function el(tag,style,text){
   const node={tag,style,text,children:[],append(...items){this.children.push(...items);},
     setAttribute(k,v){this[k]=v;}};
   elements.push(node);return node;
 }
 const nodes={modelmeta:{},model:{replaceChildren(){},append(){}},modelheading:{}};
 const c={ui,label:el,el,$:id=>nodes[id]};vm.createContext(c);
 vm.runInContext(html.slice(html.indexOf('function showModel('),html.indexOf('async function openCase(')),c);
 const entry={agreement:'model only',category:'imaging_followup'};
 c.showModel({available:true,items:[
   {...entry,quote:'소견: 병변 A',supporting_spans:[{quote:'결론: 병변 A'}]},
   {...entry,quote:'병변 B'}],verification_incomplete:true,review_spans:[{quote:'<unknown> 병변'}]},
   {name:'synthetic'});
 assert.equal(elements.filter(e=>e.style==='item').length,2);
 const details=elements.filter(e=>e.tag==='details');
 assert.equal(details.length,1);assert.equal(details[0].open,undefined);
 assert.deepEqual(elements.filter(e=>e['data-source-evidence']==='').map(e=>e.text),
   ['“소견: 병변 A”','결론: 병변 A','“병변 B”','<unknown> 병변']);
});
test('one review notice retains all unresolved quotes and the rejection count',()=>{
 const messages=[], nodes={modelmeta:{},model:{replaceChildren(){},append(e){messages.push(e);}},modelheading:{}};
 const c={ui,label:(_tag,style,text)=>({style,text}),el:(_tag,style,text)=>({style,text,setAttribute(){}}),$:id=>nodes[id]};
 vm.createContext(c);vm.runInContext(html.slice(html.indexOf('function showModel('),html.indexOf('async function openCase(')),c);
 c.showModel({available:true,items:[],verification_incomplete:true,dropped:2,review_spans:[{quote:'검체 A'},{quote:'Specimen B'}]},{name:'synthetic'});
 const status=messages.filter(m=>m.style==='status');
 assert.equal(status.length,1);
 assert.match(status[0].text,/Incomplete model review/);
 assert.match(status[0].text,/each unresolved/);
 assert.deepEqual(messages.filter(m=>m.style==='quote').map(m=>m.text),['검체 A','Specimen B']);
 assert(messages.some(m=>m.text.includes('2 item(s) withheld')));
});
test('identity review distinguishes omission and selection without merging passages',()=>{
 for (const proposed of [false,true]){
  const nodes={modelmeta:{},model:{replaceChildren(){},append(){}},modelheading:{}},elements=[];
  function el(tag,style,text){
   const n={tag,style,text,children:[],append(...args){this.children.push(...args);},setAttribute(k,v){this[k]=v;}};
   elements.push(n);return n;
  }
  const c={ui,label:el,el,$:id=>nodes[id]};vm.createContext(c);
  vm.runInContext(html.slice(html.indexOf('function showModel('),html.indexOf('async function openCase(')),c);
  const entry={category:'critical_finding',agreement:'model only',span_id:3,quote:'원문 A'};
  c.showModel({available:true,items:[entry,{...entry,span_id:4,quote:'other'}],verification_incomplete:true,
   review_context:[{span_id:5,review_reason:'unresolved_identity',category:entry.category,compare_span_ids:[3]}],review_spans:[{proposed,span_id:5,category:entry.category,quote:'<B>'}]},{name:'synthetic'});
  const details=elements.filter(e=>e.tag==='details');
  assert.equal(details.length,1);
  assert.equal(details[0].children[1].text,'원문 A');
  assert.equal(details[0].children[1]['data-source-evidence'],'');
  const msg=elements.find(e=>e.text?.startsWith('The model ')).text;
  assert(msg.includes(proposed?'selected':'omitted'));
  assert(fs.readFileSync(require.resolve('../js/interface-copy.js'),'utf8').includes('"'+msg+'": "모델'));
 }
});
