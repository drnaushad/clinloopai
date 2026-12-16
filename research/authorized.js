"use strict";
// Memory only. Every action reauthorizes server-side; no stored tokens or grants.
let generation=0,active;
const field=id=>document.getElementById(id);
function clearResults(){generation++;if(active)active.abort();field('output').textContent='';field('status').textContent='';}
function changed(){clearResults();field('document-id').value='';field('file').value='';}
['token','source','patient'].forEach(id=>field(id).addEventListener('input',changed));
field('clear').addEventListener('click',()=>{changed();field('token').value='';});
async function request(operation,method='GET',body=null,query=''){
 clearResults();const ticket=generation;active=new AbortController();
 const token=field('token').value,source=field('source').value,patient=field('patient').value;
 if(!/^[0-9a-f]{64}$/.test(source)||!/^[-A-Za-z0-9.]{1,64}$/.test(patient)){field('status').textContent='Invalid scope / 잘못된 범위';return;}
 try{
  const options={method,headers:{Authorization:`Bearer ${token}`},cache:'no-store',credentials:'omit',signal:active.signal};
  if(body!==null){options.headers['Content-Type']='application/json';options.body=JSON.stringify(body);}
  const response=await fetch(`/api/v2/sources/${source}/patients/${encodeURIComponent(patient)}/${operation}${query}`,options);
  if(!response.ok)throw Error();const text=await response.text();if(new TextEncoder().encode(text).length>512000)throw Error();
  if(ticket!==generation||token!==field('token').value||patient!==field('patient').value||source!==field('source').value)return;
  const value=JSON.parse(text);field('output').textContent=JSON.stringify(value,null,2);
  if(value.document_id)field('document-id').value=value.document_id;
  field('status').textContent='Synthetic research result / 합성 연구 결과';
 }catch(_){if(ticket===generation){field('output').textContent='';field('status').textContent='Request unavailable / 요청 불가';}}
}
field('scope').addEventListener('submit',event=>{event.preventDefault();request('summary');});
field('evidence').addEventListener('click',()=>request('document-evidence','GET',null,'?document_id='+encodeURIComponent(field('document-id').value)));
field('context').addEventListener('click',()=>request('model-context','GET',null,'?document_id='+encodeURIComponent(field('document-id').value)));
field('analytics').addEventListener('click',()=>request('analytics'));
field('upload').addEventListener('click',async()=>{
 const file=field('file').files[0],ticket=generation;
 if(!file||file.size>256000){field('status').textContent='Unsupported size / 지원되지 않는 크기';return;}
 try{
  const bytes=new Uint8Array(await file.arrayBuffer());if(ticket!==generation)return;
  let binary='';for(const byte of bytes)binary+=String.fromCharCode(byte);
  await request('document-upload','POST',{filename:file.name,content_base64:btoa(binary)});
 }catch(_){if(ticket===generation)field('status').textContent='Request unavailable / 요청 불가';}
});
window.addEventListener('pagehide',()=>{changed();field('token').value='';});
