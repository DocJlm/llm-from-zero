import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const read = name => readFileSync(new URL('../'+name,import.meta.url))
const json = name => JSON.parse(read(name))
const sha = data => createHash('sha256').update(data).digest('hex')
const review = json('research/first-edition-review/reader-144-145-review-20261215.json')
const proof = '144-proof-population', cache = '145-expert-cache'

function walkthrough(folder,program) {
  const name = folder.slice(4)
  const text = read('docs/zh-cn/labs/'+name+'.md').toString().replaceAll('\r\n','\n')
  const fence = new RegExp('```'+program+'\\n([\\s\\S]*?)\\n```','g')
  const lines = [...text.matchAll(fence)].flatMap(m=>m[1].split('\n'))
  const evidence = review.results[folder].lesson_replay
  assert.equal(sha(lines.join('\n')),evidence.input,'Recheck the edited command sequence against the reader ZIP')
  const outputs = new Map()
  const calls = lines.map((line,i)=>{
    const [python,flag,file,...args] = line.split(' ')
    assert.deepEqual([python,flag],['python','-B'])
    const arg = key=>args.includes(key) ? args[args.indexOf(key)+1] : null
    const out = arg('--out')
    assert.ok(out && !outputs.has(out),'Output directory reused: '+out)
    assert.deepEqual(evidence.calls[i],{dest:out,exit:0})
    // The input may be bundled, but every reference to one of our own outputs
    // has to point to an earlier command, including the nested checkpoint path.
    for(const key of ['--data','--source','--verifier','--checkpoint','--resume','--samples','--run',
                      '--g','--v','--f','--patch','--rank','--replay']) {
      const value = arg(key)
      if(!value?.startsWith('my-')) continue
      const from = value.replace(/\/(?:checkpoint\.pt|generation\.pt|checkpoint\.json|samples\.json)$/,'')
      assert.ok(outputs.has(from),key+' input missing before '+out+': '+value)
    }
    const command={file,arg,out}
    outputs.set(out,command)
    return command
  })
  assert.equal(outputs.size,evidence.calls.length)
  return {calls,outputs}
}

test('Lab144 uses a single search setup for the uninterrupted, paused and resumed runs',()=>{
  const {calls} = walkthrough(proof,'bash')
  const search = calls.filter(c=>c.file==='neural/search-online.py' && !c.arg('--replay'))
  assert.equal(search.length,3)
  for(const key of ['--data','--config','--split','--limit','--g','--v','--f','--patch','--rank']) {
    assert.ok(search[0].arg(key))
    assert.equal(new Set(search.map(c=>c.arg(key))).size,1)
  }
  assert.equal(search[1].arg('--stop-after-round'),'1')
  assert.equal(search[2].arg('--resume'),search[1].out+'/checkpoint.json')
  assert.equal(calls.find(c=>c.file==='neural/evaluate-online.py').arg('--run'),search[0].out)
  assert.ok(calls.some(c=>c.arg('--replay')===search[0].out+'/checkpoint.json'))
})

test('Lab145 recovery root contains the generated input and both pairs of continuations',()=>{
  const {calls,outputs} = walkthrough(cache,'powershell')
  const recovery = calls.find(c=>c.file==='check-recovery.py')
  const root = recovery.arg('--root')
  assert.ok(root && root!=='.')
  const data = root+'/data-v2'
  assert.equal(outputs.get(data).file,'build-data.py')
  for(const [kind,checkpoint,stop] of [['train','checkpoint.pt','2'],['generate','generation.pt','4']]) {
    const paths=['full','paused','resumed'].map(s=>root+'/'+kind+'-'+s+'-v2')
    const rows=paths.map(p=>outputs.get(p))
    for(const r of rows) {
      assert.equal(r.file,kind+'.py')
      assert.ok(calls.indexOf(r)<calls.indexOf(recovery))
      assert.equal(r.arg('--data'),data)
      if(kind==='train') assert.equal(r.arg('--updates'),'6')
      else assert.equal(r.arg('--checkpoint'),root+'/train-full-v2/checkpoint.pt')
    }
    assert.equal(rows[1].arg('--stop-after'),stop)
    assert.equal(rows[2].arg('--resume'),paths[1]+'/'+checkpoint)
  }
})

test('Lab144 and Lab145 reader summaries keep the original execution identity across the checked path-only revision',()=>{
  for(const lab of [proof,cache]) {
    const r=review.projection.records[lab]
    const report=json('docs/public/labs/'+lab+'/execution-summary-v1.json')
    assert.equal(report.source_record_sha256,r.original)
    assert.notEqual(r.original,r.copy)
    assert.ok([r.original,r.copy].includes(sha(read(r.record))))
    assert.deepEqual(r.changed_fields,[lab===proof?'retained_directory':'external_directory'])
    assert.equal(r.positions,1)
    const zip=lab.slice(4)+'-v1.zip'
    assert.equal(sha(read('docs/public/labs/'+lab+'/'+zip)),review.results[lab].zip)
  }
})
