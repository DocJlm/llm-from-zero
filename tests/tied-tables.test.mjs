import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const read = file => JSON.parse(readFileSync(new URL('../'+file,import.meta.url)))
const evidence = name => read('research/manifests/'+name+'-20261214.json').evidence
const data = read('docs/.vitepress/theme/data/tied-tables.json')

test('shared weights change object counts, keeping every named tensor', () => {
  for(const name of ['toy','qwen']){
    const a=data.separate[name], b=data.shared[name]
    assert.equal(a.named,b.named)
    assert.equal(a.keys,b.keys)
    assert.equal(a.shared,false)
    assert.equal(b.shared,true)
    assert.equal(a.unique,a.named)
    assert.equal(b.unique,b.named-b.rows*b.width)
  }
  assert.equal(data.shared.toy.named,16)
  assert.equal(data.shared.toy.inputAfter,3)
  assert.equal(data.shared.toy.outputAfter,3)
  assert.equal(data.separate.toy.inputAfter,3)
  assert.equal(data.separate.toy.outputAfter,2)
})

test('both model headers agree with the displayed shapes and their sampled bytes distinguish versions',()=>{
  const [base,chat]=evidence('handy-ollama-import').models
  const x=data.shared.qwen
  for(const record of [base,chat]){
    assert.equal(record.stored,x.named)
    assert.equal(record.unique,x.unique)
    assert.equal(record.keys,x.keys)
    assert.equal(record.bytes,record.header_bytes+2*x.named)
    assert.equal(record.head_is_embedding,true)
    assert.equal(record.windows[1].start-record.windows[0].start,2*x.width*x.rows)
  }
  assert.equal(base.header,chat.header)
  assert.notEqual(base.windows[2].sha256,chat.windows[2].sha256)
})

test('ten identical inputs can produce the same zero report via different branches',()=>{
  const {logging}=evidence('self-yuan-index')
  assert.equal(logging.steps,10)
  const find=(key,filter=true)=>logging.results.find(t=>t.example===key&&t.filter===filter)
  for(const name of ['tiny','zero','nan'])assert.equal(find(name).logged,'0.0')
  assert.ok(Number(find('tiny').sum)>0)
  assert.equal(find('nan').input_finite,false)
  assert.equal(find('nan',false).logged,'nan')
})

test('the three projection inventories and the single typo retain their separate counts',()=>{
  const {Phi3,Llama}=evidence('self-oss-phi').models
  const yi=evidence('self-spatial-yi').models['Yi-6B-Chat']
  const variants=yi.injection.runs
  assert.deepEqual(Phi3.options.target_modules,Llama.options.target_modules)
  assert.deepEqual(['q_proj',...yi.examples[0].parameters.target_modules.slice(1)],Phi3.options.target_modules)
  assert.deepEqual(Phi3.types,{o_proj:32,down_proj:32})
  assert.equal(Phi3.trainable,32*8*(3072+3072+8192+3072))
  assert.equal(Llama.trainable,5603328)
  assert.equal(Llama.modules,168)
  assert.deepEqual([variants.q_proj.matched,variants.q_proj.elements],[224,18153472])
  assert.equal(variants.q_proj.elements-variants.as_written.elements,32*8*(4096+4096))
  assert.equal(variants.as_written.matched,192)
  assert.equal(variants.only_q_attn.error,'ValueError')
})
