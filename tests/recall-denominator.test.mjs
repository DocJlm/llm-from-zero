import test from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { recallMean } from '../docs/.vitepress/theme/utils/recall-denominator.mjs'

function fixture(path) {
  try {
    return readFileSync(path)
  } catch (err) {
    // Read only deliberately omitted Git entries. A missing ordinary checkout still fails.
    if (err.code !== 'ENOENT') throw err
    const git = (...args) => execFileSync('git', args, { maxBuffer: 8 * 1024 * 1024 })
    if (git('ls-files', '-t', '--', path).toString().trim() !== 'S ' + path) throw err
    return git('show', ':' + path)
  }
}

const read = name => readFileSync(name,'utf8').replaceAll('\r\n','\n')
const data = name => JSON.parse(read(name))
const sha = input => createHash('sha256').update(input).digest('hex')
const source = 'docs/.vitepress/theme/data/recall-denominator.json'
const root = 'research/first-edition-review/zero-recall-20261227'
const proof = data(root+'.json')
const examples = data(root+'-examples.json')
const { rows, zip } = data(source)
const ids = rows.map(r => r.id)

test('the four rows match the current archive, Lab92 inputs and original two-member exercise',()=>{
  const checked=data('research/first-edition-review/application-recall-20261227.json')
  const update=data('docs/.vitepress/application-versions.json').find(r=>r.path===proof.archive)
  const patch=data('research/first-edition-review/cache-workbook-20261227.json')
  assert.deepEqual(checked.archive,{path:update.path,previous:update.previous,current:patch.previous,bytes:patch.previousBytes})
  assert.deepEqual(update.retired,[checked.archive.current,patch.intermediate])
  assert.equal(sha(readFileSync(source)),patch.ui)
  assert.equal(sha(read(source).replace(zip,patch.previous)),checked.currentUI)
  assert.equal(sha(read(source).replace(zip,proof.sha256)),proof.example.ui)
  assert.equal(checked.oldUI,proof.example.ui)
  assert.equal(checked.sameCases,proof.example.expected.length)
  assert.deepEqual(checked.replay,proof.replay)
  const raw=readFileSync('labs/92-rag-evaluation/metric-cases.json')
  assert.equal(sha(raw),data(source).source)
  assert.ok(read('docs/public/labs/archive-checksums.txt').split('\n').includes(zip+'  '+proof.archive))
  assert.equal(zip,update.current)
  assert.equal(update.previous,proof.sha256)
  assert.equal(sha(fixture('docs/public/'+proof.archive)),zip)
  const cases=JSON.parse(raw)
  const report=JSON.parse(fixture('labs/92-rag-evaluation/results/reference-v1/report.json'))
  assert.deepEqual(cases.aggregation_exercise.members,['H01','H02'])
  assert.deepEqual(ids,['H01','H02','H03','H04'])
  for(const r of rows){
    const c=cases.cases.find(s=>s.case_id===r.id)
    const known=report.math_cases.find(s=>s.case_id===r.id).results.find(s=>s.k===3)
    assert.equal(r.hits,c.ranking.slice(0,3).filter(id=>c.grades[id]>=1).length)
    assert.equal(r.total,Object.values(c.grades).filter(g=>g>=1).length)
    assert.equal(r.score,known.recall.float)
    assert.equal(r.text,known.recall.fraction)
  }
  const planned=recallMean(rows,cases.aggregation_exercise.members,'defined')
  assert.equal(planned.mean,report.math_aggregation.macro_recall.fraction)
})

test('all subsets and policies agree with exact Python averages, selected IDs and denominators',()=>{
  const cases=proof.example.expected
  assert.equal(new Set(cases.map(x=>x.mask+'-'+x.policy)).size,64)
  for(const {mask,policy,included,mean} of cases){
    const selected=ids.filter((id,i)=>mask&(1<<i))
    for(const order of [selected,selected.slice().reverse()]){
      const result=recallMean(rows,order,policy)
      assert.equal(result.mean,mean)
      assert.equal(result.count,included.length)
      assert.deepEqual(result.rows.filter(r=>r.include).map(r=>r.id),included)
      assert.deepEqual(result.rows.filter(r=>r.wrong).map(r=>r.id),ids.filter(id=>selected.includes(id)&&
        ((id==='H03'&&policy==='zero')||(id==='H04'&&policy==='truth'))))
    }
  }
})

test('an empty selection, a missing denominator and a measured zero are distinct',()=>{
  assert.equal(recallMean(rows,[],'defined').mean,null)
  assert.equal(recallMean(rows,['H03'],'defined').mean,null)
  assert.equal(recallMean(rows,['H04'],'defined').mean,'0')
  assert.deepEqual(recallMean(rows,ids,'defined').terms,['2/3','1','0'])
  assert.deepEqual(['defined','truth','zero','text'].map(p=>recallMean(rows,ids,p).mean),['5/9','5/6','5/12','5/9'])
})

test('inconsistent inputs and unknown choices cannot silently change the score',()=>{
  for(const bad of [{score:false},{total:-1},{total:4},{hits:0.5},{hits:4},{score:null},{text:'0'}]){
    assert.throws(()=>recallMean([{...rows[0],...bad},...rows.slice(1)],ids,'defined'),TypeError)
  }
  assert.throws(()=>recallMean(rows,['H05'],'truth'),RangeError)
  assert.throws(()=>recallMean(rows,['H01','H01'],'truth'),RangeError)
  assert.throws(()=>recallMean(rows,ids,'other'),RangeError)
})

test('three lessons keep the executed Python snippets, including the deliberately short target',()=>{
  const files={
    'zero-or-missing':'docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md',
    'last-target':'docs/zh-cn/course/05-text-language/next-token-objective.md',
    'read-recall-records':'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'
  }
  for(const [id,file] of Object.entries(files)){
    const sections=read(file).split('{#'+id+'}')
    assert.equal(sections.length,2)
    const body=sections[1].split(/^#{1,4} /m)[0]
    const code=Array.from(body.matchAll(/^~~~python\n([\s\S]*?)\n~~~/gm),m=>sha(m[1]))
    assert.deepEqual(code,examples.snippets[id])
  }
  assert.equal(examples.tokens.documents,511)
  assert.equal(examples.tokens.strict,'ValueError')
  assert.equal(examples.tokens.shorter,examples.tokens.equallyShort)
  assert.deepEqual(examples.recall.runs.map(x=>x.lines.at(-1)),['3 5/9','2 5/6','3 5/9','3 5/9','2 5/6','3 5/9'])
})
