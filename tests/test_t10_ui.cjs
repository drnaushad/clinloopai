'use strict';
const {test}=require('node:test'), assert=require('node:assert/strict');
const {webcrypto}=require('node:crypto');
const {createClient,verifyEvidence,copy}=require('../research/worklist.js');
const envelope=(x={})=>({clinical_use_authorized:false,authorizes_closure:false,...x});
const reply=x=>({ok:true,json:async()=>envelope(x)});
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve};};
function client(fetch){return createClient({fetch,crypto:webcrypto,changed(){}});}
test('bilingual UI dictionaries cover identical keys',()=>{assert.deepEqual(Object.keys(copy.en).sort(),Object.keys(copy.ko).sort());for(const v of Object.values(copy.ko))assert.equal(typeof v,'string');});
test('patient selection clears immediately and rejects stale patient response',async()=>{
 const a=deferred(),b=deferred();const calls=[];const c=client((url,opt)=>{calls.push([url,opt]);return calls.length===1?a.promise:b.promise;});
 const first=c.selectPatient('A');c.state.items=[{obligation_id:'old'}];c.state.evidence='old';const second=c.selectPatient('B');
 assert.deepEqual(c.state.items,[]);assert.equal(c.state.evidence,'');assert(calls[0][1].signal.aborted);
 b.resolve(reply({items:[{obligation_id:'B'}],view_id:'b'}));await second;a.resolve(reply({items:[{obligation_id:'A'}],view_id:'a'}));await first;assert.equal(c.state.items[0].obligation_id,'B');
});
test('stale pagination cannot replace a newer page',async()=>{
 const q=[];const c=client(()=>{const d=deferred();q.push(d);return d.promise;});const first=c.selectPatient('A');q[0].resolve(reply({items:[],view_id:'v'}));await first;
 const p1=c.page('old'),p2=c.page('new');q[2].resolve(reply({items:[{obligation_id:'new'}]}));await p2;q[1].resolve(reply({items:[{obligation_id:'old'}]}));await p1;assert.equal(c.state.items[0].obligation_id,'new');
});
async function chunk(text,extra={}){const bytes=Buffer.from(text);return {encoding:'base64',offset:0,total_bytes:bytes.length,next_offset:null,content_sha256:Buffer.from(await webcrypto.subtle.digest('SHA-256',bytes)).toString('hex'),data:bytes.toString('base64'),...extra};}
test('evidence retains exact original UTF8 text after full digest verification',async()=>{const text='원문 <img src=x onerror=alert(1)>\nsource';assert.equal(await verifyEvidence([await chunk(text)],webcrypto),text);});
test('oversized, altered, partial and noncontiguous evidence rejected',async()=>{
 const good=await chunk('synthetic');for(const chunks of [[{...good,total_bytes:512001}],[{...good,data:Buffer.from('changed').toString('base64')}],[{...good,next_offset:9}],[{...good,offset:1}]])await assert.rejects(verifyEvidence(chunks,webcrypto));
});
test('stale evidence response never reappears after patient switch',async()=>{
 const d=deferred();let hold=false;const c=client(()=>hold?d.promise:Promise.resolve(reply({items:[],view_id:'v'})));await c.selectPatient('A');hold=true;const old=c.evidence('oid','snap');const other=c.selectPatient('B');assert.equal(c.state.evidence,'');d.resolve(reply(await chunk('old')));await Promise.all([old,other]);assert.equal(c.state.evidence,'');
});
test('stale history response never reappears after patient switch',async()=>{
 const d=deferred();let hold=false;const c=client(()=>hold?d.promise:Promise.resolve(reply({items:[],view_id:'v'})));await c.selectPatient('A');hold=true;const old=c.history('oid');const other=c.selectPatient('B');d.resolve(reply({items:[{snapshot_id:'old'}]}));await Promise.all([old,other]);assert.deepEqual(c.state.history,[]);
});
test('all requests are isolated same-origin no-store and omit credentials',async()=>{
 const calls=[];const c=client((u,o)=>{calls.push([u,o]);return Promise.resolve(reply({items:[]}));});await c.loadPatients();await c.selectPatient('A');for(const [u,o] of calls){assert(u.startsWith('/research/v1/'));assert.equal(o.credentials,'omit');assert.equal(o.redirect,'error');assert.equal(o.cache,'no-store');}
});
test('clinical closure actions rejected before sending',async()=>{let calls=0;const c=client(()=>{calls++;return reply({});});for(const state of ['closed','complete','closed_by_clinician'])await assert.rejects(c.workflow({state}));assert.equal(calls,0);});
test('source code renders clinical values only through textContent',()=>{const fs=require('node:fs');const code=fs.readFileSync(require.resolve('../research/worklist.js'),'utf8');assert(!code.includes('innerHTML'));assert(code.includes('textContent'));});
test('full multi-chunk evidence validates exact bytes and digest across chunks',async()=>{
 const text='합성'.repeat(10000),bytes=Buffer.from(text),digest=Buffer.from(await webcrypto.subtle.digest('SHA-256',bytes)).toString('hex');const chunks=[];
 for(let offset=0;offset<bytes.length;offset+=48000){const end=Math.min(offset+48000,bytes.length);chunks.push({encoding:'base64',offset,total_bytes:bytes.length,next_offset:end===bytes.length?null:end,content_sha256:digest,data:bytes.subarray(offset,end).toString('base64')});}
 assert.equal(await verifyEvidence(chunks,webcrypto),text);
});
test('pending workflow reply cannot refresh a newly selected patient',async()=>{
 const d=deferred(),calls=[];const c=client((url,opt)=>{calls.push([url,opt]);return opt.method==='POST'?d.promise:Promise.resolve(reply({items:[],view_id:'v'}));});await c.selectPatient('A');const save=c.workflow({obligation_id:'o',expected_version:0,state:'acknowledged',actor:'synthetic',reason:'synthetic'});await c.selectPatient('B');assert(calls[1][1].signal.aborted);d.resolve(reply({view_id:'new'}));await save;assert.equal(calls.length,3);assert.equal(c.state.patientId,'B');
});
test('new evidence selection invalidates an older asynchronous digest result',async()=>{
 const pending=deferred(),text='synthetic';let delayed=true;const delayedCrypto={subtle:{digest:(...a)=>delayed?pending.promise:webcrypto.subtle.digest(...a)}};const value=await chunk(text);let calls=0;
 const c=createClient({crypto:delayedCrypto,changed(){},fetch:async()=>reply(++calls===1?{items:[],view_id:'v'}:{...value,patient_id:'A',obligation_id:'o',snapshot_id:'s'})});await c.selectPatient('A');const p=c.evidence('o','s');await new Promise(r=>setImmediate(r));c.selectPatient('');pending.resolve(await webcrypto.subtle.digest('SHA-256',Buffer.from(text)));await p;assert.equal(c.state.evidence,'');
});
test('first worklist/history pages omit absent cursors instead of sending invalid empty tokens',async()=>{
 const calls=[];const c=client((url)=>{calls.push(url);return Promise.resolve(reply({items:[],view_id:'v'}));});await c.selectPatient('A');await c.history('o');assert(calls.every(url=>!new URL('http://localhost'+url).searchParams.has('cursor')));
});
test('wire envelope remains capped at 512000 bytes even when artifacts may be chunked larger',async()=>{
 const c=client(async()=>new Response(JSON.stringify(envelope({items:[],padding:'x'.repeat(512001)})),{headers:{'Content-Type':'application/json'}}));await c.loadPatients();assert.equal(c.state.status,'error');assert.deepEqual(c.state.patients,[]);
});
test('assembled artifact cap remains 20MB and does not allocate beyond it',async()=>{await assert.rejects(verifyEvidence([{total_bytes:20000001}],webcrypto));});
