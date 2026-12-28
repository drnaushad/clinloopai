// Offline second implementation for the frozen JSONL domain (safe integer days,
// ASCII identifiers). Exhaustively join triples, with no graph library.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { deepStrictEqual } from 'node:assert';
const canonical = x => {
  if (Array.isArray(x)) return '[' + x.map(canonical).join(',') + ']';
  if (x && typeof x === 'object')
    return '{' + Object.keys(x).sort().map(k => JSON.stringify(k)+':'+canonical(x[k])).join(',') + '}';
  return JSON.stringify(x);
};
const hash = x => createHash('sha256').update(canonical(x)).digest('hex');
const same = (a,b) => canonical(a) === canonical(b);
function replay({c,rows,primary,ledger,epoch,pins}) {
  const hold = {state:'hold',flagged:true,excluded:[],paths:[],clinical_use:false};
  const groups = new Map();
  for (const r of rows) {
    if (r.site!==c.site || r.patient!==c.patient || r.known>c.cutoff) return hold;
    if (!groups.has(r.key)) groups.set(r.key,new Map());
    groups.get(r.key).set(hash(r),r);
  }
  const bad = new Set();
  for (const [source,env] of [['journal',ledger],['export',primary]]) {
    if (!env || env.origin!==source || env.epoch!==epoch || hash(env)!==pins[source] ||
        env.manifest.schema!=='fictional-v1' || env.manifest.context!==hash(c)) return hold;
    const index = env.manifest.keys;
    for (const id of new Set([...groups.keys(),...Object.keys(index)])) {
      const digests = [...(groups.get(id)?.keys() ?? [])].sort();
      if (!Object.hasOwn(index,id) || !same(index[id],digests)) bad.add(id);
    }
  }
  const winners = [];
  for (const [id,variants] of groups) {
    const sorted = [...variants.values()].sort((a,b)=>b.v-a.v);
    const r=sorted[0];
    if (bad.has(id) || sorted.some(x=>x.v===null) || r.v===sorted[1]?.v) continue;
    if (r.valid && r.episode===c.episode && r.action===c.action &&
        r.day>=c.start && c.targets.includes(r.target)) winners.push(r);
  }
  const ref = r => [r.key,r.v];
  const link = (a,b) => same(ref(a),b.parent) && a.known<=b.day && a.chain===b.chain && a.target===b.target;
  const paths=[];
  for (const a of winners) if (a.kind==='performed' && a.parent===null)
    for (const b of winners) if (b.kind==='reported' && link(a,b))
      for (const d of winners) if (d.kind==='reviewed' && link(b,d))
        paths.push([a.target,[ref(a),ref(b),ref(d)]]);
  return {paths:paths.sort(),state:bad.size?'reconcile':'consistent_views',flagged:!!bad.size,
          excluded:[...bad].sort(),clinical_use:false};
}
const records=readFileSync(new URL('./packets.jsonl',import.meta.url),'utf8').trim().split('\n').map(JSON.parse);
const ids=new Set();
for (const {inputs,decision,id} of records) {
  ids.add(canonical(id));
  deepStrictEqual(replay(inputs),decision,canonical(id));
}
deepStrictEqual([ids.size,records.length],[864,864]);
console.log(JSON.stringify({matched:records.length,external_replication:false}));
