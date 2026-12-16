'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),crypto=require('node:crypto');
if(!global.crypto)global.crypto=crypto.webcrypto;
global.ClinLoopPrivate=require('../js/private-workspace.js');
const {Importer}=require('../js/report-file-import.js');
const digest=x=>crypto.createHash('sha256').update(x).digest('hex');
const canonical=v=>JSON.stringify(v&&typeof v==='object'?(Array.isArray(v)?v.map(x=>JSON.parse(canonical(x))):Object.fromEntries(Object.keys(v).sort().map(k=>[k,JSON.parse(canonical(v[k]))]))):v);
const raw=Buffer.from('SYNTHETIC 원문 e\u0301 😀'),hash=digest(raw),manifest={schema_version:1,synthetic_only:true,original:{sha256:hash,byte_length:raw.length},clinical_use_authorized:false,authorizes_closure:false,representations:[]},id=digest(canonical(manifest));
const ref={envelope_id:id,manifest};const code='synthetic_code_'+'x'.repeat(32);
function reader(change){return new Importer(async(url,opts)=>{assert.equal(url,'http://127.0.0.1:18127/review/files/evidence');assert.equal(opts.credentials,'omit');const q=JSON.parse(opts.body),chunk=raw.subarray(q.offset,q.offset+q.limit);return new Response(JSON.stringify({envelope_id:id,artifact_sha256:hash,offset:q.offset,total:raw.length,complete:q.offset+chunk.length===raw.length,content_base64:chunk.toString('base64'),chunk_sha256:digest(chunk),...change}));});}
test('exact original bytes roundtrip through bounded local evidence reader',async()=>{assert.deepEqual(Buffer.from(await reader().readEvidence(ref,hash,'http://127.0.0.1:18127',code,true)),raw);});
for(const change of [{envelope_id:'f'.repeat(64)},{artifact_sha256:'e'.repeat(64)},{offset:1},{total:999},{chunk_sha256:'0'.repeat(64)},{complete:false},{content_base64:'!'}])test('rejects evidence mismatch '+JSON.stringify(change),async()=>{await assert.rejects(reader(change).readEvidence(ref,hash,'http://127.0.0.1:18127',code,true));});
test('consent, manifest digest and membership checked before fetch',async()=>{let calls=0;const i=new Importer(()=>{calls++;throw Error();});await assert.rejects(i.readEvidence(ref,hash,'http://127.0.0.1:18127',code,false));await assert.rejects(i.readEvidence({...ref,envelope_id:'0'.repeat(64)},hash,'http://127.0.0.1:18127',code,true));await assert.rejects(i.readEvidence(ref,'1'.repeat(64),'http://127.0.0.1:18127',code,true));assert.equal(calls,0);});
test('clearing rejects delayed evidence response',async()=>{let finish;const i=new Importer(()=>new Promise(r=>finish=r));const pending=i.readEvidence(ref,hash,'http://127.0.0.1:18127',code,true);await new Promise(r=>setTimeout(r,10));i.clear();finish(new Response('{}'));await assert.rejects(pending);});
test('valid chunk hash cannot substitute for original aggregate digest',async()=>{
 const altered=Buffer.from(raw);altered[0]^=1;
 await assert.rejects(reader({content_base64:altered.toString('base64'),chunk_sha256:digest(altered)}).readEvidence(ref,hash,'http://127.0.0.1:18127',code,true));
});
