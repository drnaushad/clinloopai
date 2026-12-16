/* Local file extraction only: never send a binary file to a model provider. */
(function(root){
  'use strict';
  const MAX_BYTES=5*1024*1024;
  const TEXT_EXTENSIONS=['txt','csv','tsv','md'];
  const EXTENSIONS=['pdf','png','jpg','jpeg','tif','tiff','dcm','docx'];
  function kind(name,size){
    if(typeof name!=='string'||!Number.isInteger(size)||size<1||size>MAX_BYTES)throw Error('Choose a non-empty file up to 5 MB.');
    const ext=name.toLowerCase().split('.').pop();
    if(!TEXT_EXTENSIONS.includes(ext)&&!EXTENSIONS.includes(ext))throw Error('Unsupported report format. Export the complete report to PDF or UTF-8 text.');
    if(TEXT_EXTENSIONS.includes(ext)&&size>6000)throw Error('Text reports must fit within 6000 UTF-8 bytes. Nothing was truncated.');
    return ext;
  }
  const hex=bytes=>Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
  const hash=async bytes=>hex(await root.crypto.subtle.digest('SHA-256',bytes));
  function canonical(v){return JSON.stringify(v&&typeof v==='object'?(Array.isArray(v)?v.map(x=>JSON.parse(canonical(x))):Object.fromEntries(Object.keys(v).sort().map(k=>[k,JSON.parse(canonical(v[k]))]))):v);}
  async function verifyReference(ref){
    if(!ref||!/^[a-f0-9]{64}$/.test(ref.envelope_id)||!ref.manifest)throw Error('Missing immutable source evidence.');
    const m=ref.manifest,raw=ref.manifest_json||canonical(m);
    if(canonical(JSON.parse(raw))!==canonical(m)||await hash(new TextEncoder().encode(raw))!==ref.envelope_id||
      m.schema_version!==1||m.synthetic_only!==true||m.clinical_use_authorized!==false||m.authorizes_closure!==false||
      !m.original||!/^[a-f0-9]{64}$/.test(m.original.sha256)||!Number.isInteger(m.original.byte_length)||m.original.byte_length<1||m.original.byte_length>MAX_BYTES||!Array.isArray(m.representations))throw Error('Source evidence integrity check failed.');
    return m;
  }
  async function readJSON(response,max){
    const reader=response.body.getReader();let chunks=[],size=0;
    while(true){const c=await reader.read();if(c.done)break;size+=c.value.length;if(size>max){await reader.cancel();throw Error('Evidence response too large.');}chunks.push(c.value);}
    const raw=new Uint8Array(size);let n=0;for(const c of chunks){raw.set(c,n);n+=c.length;}
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  }
  class Importer{
    constructor(fetcher){this.fetcher=fetcher;this.epoch=0;this.controller=null;}
    clear(){this.epoch++;if(this.controller)this.controller.abort();this.controller=null;}
    async readEvidence(ref,artifact,address,code,confirmed){
      if(confirmed!==true)throw Error('Confirm synthetic local evidence processing first.');
      const base=root.ClinLoopPrivate.localAddress(address);
      if(typeof code!=='string'||!/^[A-Za-z0-9_-]{32,128}$/.test(code)||/^(?:sk-|AIza)/i.test(code))throw Error('Use the local gateway access code.');
      const epoch=this.epoch,m=await verifyReference(ref);
      if(epoch!==this.epoch)throw Error('Evidence cancelled.');
      if(artifact!==m.original.sha256&&!m.representations.some(r=>r.blob_sha256===artifact))throw Error('Evidence outside source.');
      const c=new AbortController();if(this.controller)this.controller.abort();this.controller=c;
      const timeout=setTimeout(()=>c.abort(),100000);
      try{
        let offset=0,total=null;const chunks=[];
        do{
          const response=await this.fetcher(base+'/review/files/evidence',{method:'POST',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:c.signal,
            headers:{Authorization:'Bearer '+code,'Content-Type':'application/json'},body:JSON.stringify({envelope_id:ref.envelope_id,artifact_sha256:artifact,offset,limit:65536,synthetic_only:true})});
          if(epoch!==this.epoch||c.signal.aborted||!response.ok)throw Error('Evidence unavailable; reimport source.');
          const d=await readJSON(response,100000);
          if(epoch!==this.epoch||c.signal.aborted||d.envelope_id!==ref.envelope_id||d.artifact_sha256!==artifact||d.offset!==offset||!Number.isInteger(d.total)||d.total<1||d.total>MAX_BYTES||total!==null&&d.total!==total)throw Error('Evidence response mismatch.');
          total=d.total;
          if(typeof d.content_base64!=='string'||!/^([A-Za-z0-9+/]{4})*([A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(d.content_base64))throw Error('Invalid evidence bytes.');
          const chunk=Uint8Array.from(root.atob(d.content_base64),c=>c.charCodeAt(0));
          if(chunk.length<1||chunk.length>65536||offset+chunk.length>total||d.complete!==(offset+chunk.length===total)||await hash(chunk)!==d.chunk_sha256)throw Error('Evidence chunk integrity failed.');
          chunks.push(chunk);offset+=chunk.length;
        }while(offset<total);
        const result=new Uint8Array(total);offset=0;for(const chunk of chunks){result.set(chunk,offset);offset+=chunk.length;}
        if(await hash(result)!==artifact||artifact===m.original.sha256&&total!==m.original.byte_length||epoch!==this.epoch||c.signal.aborted)throw Error('Evidence integrity failed.');
        return result;
      }finally{clearTimeout(timeout);if(epoch===this.epoch&&this.controller===c)this.controller=null;}
    }
    async run(file,address,code,confirmed,language){
      const ext=kind(file.name,file.size);
      if(TEXT_EXTENSIONS.includes(ext))throw Error('Read text files directly in this browser.');
      if(confirmed!==true)throw Error('Confirm synthetic local file processing first.');
      const base=root.ClinLoopPrivate.localAddress(address);
      if(typeof code!=='string'||!/^[A-Za-z0-9_-]{32,128}$/.test(code)||/^(?:sk-|AIza)/i.test(code))throw Error('Enter the separate local gateway access code, not a provider API key.');
      if(!['eng','kor+eng'].includes(language))throw Error('Choose an OCR language.');
      this.clear();const epoch=this.epoch,c=new AbortController();this.controller=c;
      const timeout=setTimeout(()=>c.abort(),100000);
      try{
        const bytes=new Uint8Array(await file.arrayBuffer());
        if(epoch!==this.epoch||bytes.length!==file.size)throw Error('File import cancelled.');
        if(!root.crypto||!root.crypto.subtle)throw Error('File integrity checks are unavailable. Use an approved secure local installation.');
        const digest=Array.from(new Uint8Array(await root.crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
        if(epoch!==this.epoch||c.signal.aborted)throw Error('File import cancelled.');
        let binary='';for(let start=0;start<bytes.length;start+=8192)binary+=String.fromCharCode(...bytes.subarray(start,start+8192));
        const r=await this.fetcher(base+'/review/files/import',{method:'POST',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:c.signal,
          headers:{Authorization:'Bearer '+code,'Content-Type':'application/json'},body:JSON.stringify({extension:ext,content_base64:root.btoa(binary),ocr_language:language,synthetic_only:true,local_processing_allowed:true})});
        if(epoch!==this.epoch||!r.ok)throw Error('Local file processing failed. Check the gateway, file tools, OCR languages and access code. Nothing was sent to a model.');
        const reader=r.body.getReader();let chunks=[],size=0;
        while(true){const chunk=await reader.read();if(chunk.done)break;size+=chunk.value.length;if(size>600000){await reader.cancel();throw Error('Import response too large.');}chunks.push(chunk.value);}
        const raw=new Uint8Array(size);let offset=0;for(const chunk of chunks){raw.set(chunk,offset);offset+=chunk.length;}
        const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
        if(epoch!==this.epoch||c.signal.aborted)throw Error('File import cancelled.');
        if(!data||typeof data.text!=='string'||new TextEncoder().encode(data.text).length>120000||typeof data.text_review_allowed!=='boolean'||
          !Array.isArray(data.pages)||data.pages.length>20||data.page_count!==data.pages.length||data.external_model_called!==false||data.human_check_required!==true||
          data.sha256!==digest||!['pdf','image','docx','dicom-pdf','dicom-sr','dicom-image'].includes(data.kind)||
          data.pages.some((p,i)=>p.number!==i+1||typeof p.text!=='string'||!['pdf-text','ocr','docx-text','dicom-sr'].includes(p.method))||
          data.text!==data.pages.map(p=>p.text).join('\n\n')||
          (data.kind==='dicom-image'&&(data.text_review_allowed||data.text||data.pages.length))||
          (data.kind!=='dicom-image'&&data.pages.length===0))throw Error('Unexpected file response. Check the original document.');
        if(data.source_envelope){
          const m=await verifyReference(data.source_envelope);
          if(m.original.sha256!==digest||m.original.byte_length!==file.size)throw Error('Source evidence mismatch.');
        }
        if(epoch!==this.epoch||c.signal.aborted)throw Error('File import cancelled.');
        return data;
      }finally{clearTimeout(timeout);if(epoch===this.epoch)this.controller=null;}
    }
  }
  const api={kind,Importer};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.ClinLoopFileImport=api;
})(typeof window==='undefined'?globalThis:window);
