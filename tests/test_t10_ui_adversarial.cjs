'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {webcrypto}=require('node:crypto');
const {createClient,verifyEvidence}=require('../research/worklist.js');
async function largeChunks(){
 const text='합성 원문 Ω '.repeat(40000),bytes=Buffer.from(text),digest=Buffer.from(await webcrypto.subtle.digest('SHA-256',bytes)).toString('hex'),chunks=[];
 assert(bytes.length>512000&&bytes.length<=20000000);
 for(let offset=0;offset<bytes.length;offset+=48000){const end=Math.min(offset+48000,bytes.length);chunks.push({encoding:'base64',offset,total_bytes:bytes.length,next_offset:end===bytes.length?null:end,content_sha256:digest,data:bytes.subarray(offset,end).toString('base64')});}
 return {text,chunks};
}
test('valid complete original snapshot above wire ceiling reconstructs from bounded chunks',async()=>{
 const {text,chunks}=await largeChunks();assert(chunks.length>12);assert.equal(await verifyEvidence(chunks,webcrypto),text);
});
test('client retrieves all valid chunks when original snapshot exceeds one wire envelope',async()=>{
 const {text,chunks}=await largeChunks();
 const c=createClient({crypto:webcrypto,changed(){},fetch:async(url)=>({ok:true,json:async()=>({clinical_use_authorized:false,authorizes_closure:false,...(url.includes('/worklist?')?{items:[],view_id:'v'}:{...chunks[Number(new URL('http://localhost'+url).searchParams.get('offset'))/48000],patient_id:'A',obligation_id:'o',snapshot_id:'s'})})})});
 await c.selectPatient('A');await c.evidence('o','s');assert.equal(c.state.evidence===text,true,'complete original text must display byte-exactly');assert.notEqual(c.state.status,'error');
});
