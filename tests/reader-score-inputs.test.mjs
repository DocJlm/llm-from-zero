import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const load=path=>readFileSync(new URL('../'+path,import.meta.url))
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const record=JSON.parse(load('research/first-edition-review/reader-156-157-check-20261215.json'))
const {first,lesson}=record
const pages=[
  ['reservation-translation','controls',['controls','controls','quantized','translation']],
  ['warehouse-route','grader',['grader','grader','actor','queue','routes']]
]
for(const [page,key,packages] of pages){
  test(page+' instructions use the inputs from the corresponding download',()=>{
    const body=load('docs/zh-cn/labs/'+page+'.md').toString().replaceAll('\r\n','\n')
    const audit=lesson.code[key]
    const programs=[...body.matchAll(/~~~python\n([\s\S]*?)\n~~~/g)]
    assert.equal(programs.length,key==='controls'?2:1)
    assert.equal(sha(programs[0][1]+'\n'),audit.program)
    if(key==='controls'){
      const example=body.split('{#shared-questions}')[1].split('\n### ')[0]
      assert.ok(example.includes(programs[1][0]))
      for(const name of ['controls','quantized']){
        const folder=first.packages[name].zip.replace(/\.zip$/,'')
        assert.ok(programs[1][1].includes('lines("'+folder+'")'),folder)
      }
      assert.equal(sha(programs[1][1]+'\n'),'f58f9c2e964266c7b737d65b41fffe65059e6cc473ee55ee6e7c35dac1c87fa9')
      assert.ok(example.includes('`8 16`、`False`、`True`'))
    }
    const blocks=[...body.matchAll(/~~~powershell\n([\s\S]*?)\n~~~/g)]
    assert.equal(blocks.length,packages.length)
    const verified=[]
    for(const [i,[,raw]] of blocks.entries()){
      const lines=raw.split('\n')
      const indices=audit.prior_calls[i]
      assert.equal(lines.length,indices.length)
      const pkg=packages[i]
      const zip=first.packages[pkg]
      const folder=(key==='grader'?'157-':'156-')+page
      const file='labs/'+folder+'/'+zip.zip
      assert.ok(body.includes('](/'+file+')'))
      if(pkg==='translation'){
        const revision=JSON.parse(load('docs/.vitepress/notice-versions.json')).find(r=>r.path===file)
        const replay=JSON.parse(load('research/first-edition-review/package-companions-20261228-runs.json'))
          .records.find(r=>r.zip===file)
        assert.equal(revision.previous,zip.sha256)
        assert.equal(sha(load('docs/public/'+file)),revision.current)
        assert.equal(replay.sha256,revision.current)
        assert.equal(replay.members,zip.members+1)
        assert.deepEqual(replay.commands.map(c=>[c.command,c.exit]),
          first.calls.filter(c=>c.key===pkg).map(c=>[c.command,c.exit]))
        assert.deepEqual(replay.evidence.new_rows,[4,12])
        assert.equal(replay.evidence.responses,record.translation.responses)
        assert.deepEqual(replay.evidence.statuses,record.translation.statuses)
        assert.equal(replay.evidence.unknown,record.translation.unknown_grammar)
        assert.equal(replay.evidence.joint_rate,record.translation.joint_rate)
      }else if(!packages.slice(0,i).includes(pkg))assert.equal(sha(load('docs/public/'+file)),zip.sha256)
      for(const [j,line] of lines.entries()){
        const index=indices[j]
        if(!index){
          assert.equal(pkg,key)
          verified.push(line)
          continue
        }
        const call=first.calls[index-1]
        assert.equal(call.key,pkg)
        assert.equal(call.exit,0)
        assert.equal(line,(key==='grader'?'python -B ':'python -B -X utf8 ')+call.command)
        if(index===1||index===3)verified.push(line)
      }
    }
    assert.deepEqual(verified,audit.without_site_packages)
  })
}

test('the scoring examples keep a missing answer separate from an invalid submission',()=>{
  const [before,after]=lesson.quantity
  assert.deepEqual([before.semantic,after.semantic,before.joint,after.joint],[7/8,7/8,6/8,7/8])
  const {full,chosen,plan,short,twice}=lesson.submissions
  assert.equal(full.denominator-chosen.denominator,plan.unknown)
  assert.equal(plan.successes,chosen.successes)
  assert.equal(plan.success_rate,null)
  assert.equal(chosen.success_rate,1)
  assert.equal(short.successes,twice.successes)
  assert.equal(short.success_rate,7/8)
  assert.equal(twice.success_rate,null)
  assert.equal(twice.reasons.duplicate_response,1)
  assert.equal(short.reasons.missing_response,1)
})
