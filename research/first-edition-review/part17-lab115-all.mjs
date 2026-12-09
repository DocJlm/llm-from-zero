// Cross-check the exact fractions shown by the browser against independently counted wins.
import { strict as assert } from 'node:assert'
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { compareBinary } from '../../docs/.vitepress/theme/utils/research-question.mjs'

const load = f => JSON.parse(readFileSync(f))
const sha = f => createHash('sha256').update(readFileSync(f)).digest('hex')
const base = 'research/first-edition-review/part17-lab115'
const fixture = 'docs/.vitepress/theme/data/research-question-examples.json'
const util = 'docs/.vitepress/theme/utils/research-question.mjs'
const { input } = load(fixture)
const audit = load(base+'-counts.json')
const bins = { opposite_sign:0, only_one_tie:0, same_sign_including_both_tied:0 }
const bits = n => n.toString(2).padStart(8,'0')
function exact(s,n,d) {
  const [a,b=1]=s.split('/').map(Number)
  assert.equal(a*d,n*b)
  for(let i=2;i<=b;i++)assert.ok(a%i!==0 || b%i!==0)
}
for(let a=0;a<256;a++)for(let b=0;b<256;b++){
  const r=compareBinary(input,bits(a),bits(b))
  const deltas=Array.from({length:8},(_,i)=>((b>>(7-i))&1)-((a>>(7-i))&1))
  assert.deepEqual(r.rows.map(x=>x.difference),deltas)
  const n=deltas.reduce((sum,x)=>sum+x,0)
  const m=deltas.reduce((sum,x,i)=>sum+(i<4?2:1)*x,0)
  exact(r.question,n,8)
  exact(r.parent,m,12)
  assert.equal(r.reversed,n*m<0)
  if(n*m<0)bins.opposite_sign++
  else if((n===0)!==(m===0))bins.only_one_tie++
  else bins.same_sign_including_both_tied++
}
assert.deepEqual(bins,audit.independent_binomial_check)
assert.deepEqual(input,load(fixture).input)
const out={model_execution:false,completed_binary_tables:65536,paired_deltas:524288,exact_fractions:131072,bins,
  sha256:{util:sha(util),fixture:sha(fixture),python_audit:sha(base+'-counts.json'),script:sha(base+'-all.mjs')}}
writeFileSync(base+'-all.json',JSON.stringify(out,null,2)+'\n')
console.log(bins)
