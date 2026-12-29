// Opt-in local smoke test using fixed fictional reports. Never triggered by the suite.
'use strict';
const {Workspace}=require('../../js/private-workspace.js');
const api=require('../../js/report-review.js');

const assert=require('node:assert/strict');
const name='medllama2:latest';
const digest=require('../../experiments_collab/installed.json')[name];
const address='http://127.0.0.1:11434';
async function main(){
  let receipt;
  const session=new Workspace(async(url,opts)=>{
    assert.equal(new URL(url).origin,address);
    assert.ok(['/api/tags','/api/show','/api/generate'].includes(new URL(url).pathname));
    const res=await fetch(url,opts);
    const data=await res.json();
    if(url.endsWith('/api/tags')){
      assert.equal(data.models.find(m=>m.name===name)?.digest,digest);
    }else if(url.endsWith('/api/generate')){
      receipt.options=JSON.parse(opts.body).options;
      receipt.stop=data.done_reason;
      receipt.raw=data.response;
      receipt.generated=data.eval_count;
      receipt.input=data.prompt_eval_count;
      receipt.durationNs=data.total_duration;
    }
    return {status:res.status,json:async()=>data};
  });
  await session.connect(address,true);
  for(const [category,language,header,finding,recommendation] of require('./fictional.json')){
    const text=[header,finding,recommendation].join(' ');
    receipt={category,language,text,name,digest};
    try{
      const spec=api.passageReview(text,category);
      const raw=await session.run(name,text,spec);
      const review=spec.check(raw);
      receipt.sourceMatched=review.passages.length;
      receipt.finding=review.passages.some(p=>p.quote===finding);
      receipt.recommendation=review.passages.some(p=>p.quote===recommendation);
      receipt.reviewReminder=review.unlinked_source_sentences.includes(recommendation);
    }catch(error){receipt.rejected=error.message;}
    console.log(JSON.stringify(receipt));
  }
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
