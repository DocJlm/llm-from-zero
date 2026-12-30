/** Join all numbered review rows to the frozen course sources and rendered-page receipts. */
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'
import matter from 'gray-matter'

const pin='aa5314b0617d5e0a3d73ec1466eb0391a6a09505'
const base='research/first-edition-review/'
const dir=fileURLToPath(new URL('../../',import.meta.url))
const run=(args,input)=>execFileSync('git',args,{cwd:dir,input,maxBuffer:96*1024*1024})
const hash=raw=>createHash('sha256').update(raw).digest('hex')
const book='docs/.vitepress/theme/data/catalog.json'
const manifest=run(['show',pin+':'+book])
const catalog=JSON.parse(manifest)
const lessons=catalog.filter(p=>p.kind==='course')
const files=run(['ls-tree','-r','--name-only','-z',pin,base]).toString().split('\0')
const notes=files.filter(path=>/\/part\d\d[a-z]?-goals-202612(?:29|30)\.md$/.test(path))
const paths=[...notes,...notes.map(n=>n.slice(0,-3)+'-site.json'),...lessons.map(c=>'docs/zh-cn/'+c.slug+'.md')]
const blob=run(['cat-file','--batch'],paths.map(p=>pin+':'+p+'\n').join(''))
const content=new Map()
let offset=0
for(const name of paths){
  const end=blob.indexOf(10,offset)
  assert.ok(end>offset)
  const [oid,kind,length]=blob.toString('ascii',offset,end).split(' ')
  assert.equal(kind,'blob',name)
  const raw=blob.subarray(end+1,end+1+Number(length))
  assert.equal(raw.length,Number(length))
  offset=end+1+raw.length
  assert.equal(blob[offset++],10)
  assert.ok(!content.has(name))
  content.set(name,raw)
}
assert.equal(offset,blob.length)
const expected=new Map(),seen=new Set(),records=[],byLesson=new Map()
for(const c of lessons){
  const path='docs/zh-cn/'+c.slug+'.md'
  const raw=content.get(path)
  const {data,content:text}=matter(raw.toString())
  assert.equal(data.order,c.order)
  assert.equal(data.id,c.id)
  assert.deepEqual(data.goals,c.goals)
  assert.ok(!byLesson.has(c.order))
  byLesson.set(c.order,{path,digest:hash(raw),text})
  c.goals.forEach((goal,i)=>expected.set(c.order+'.'+(i+1),goal))
}
assert.equal(byLesson.size,180)
assert.equal(expected.size,906)
const assignment=new Map()
let extras=[]
for(const note of notes){
  const part=Number(note.match(/part(\d\d)/)[1]),hit=new Set()
  const evidence=content.get(note.slice(0,-3)+'-site.json')
  const h=JSON.parse(evidence)
  assert.ok(h.released&&h.fixtureOnly&&!h.uploaded&&!h.errors.length)
  const rows=content.get(note).toString().split('\n').filter(l=>l.startsWith('| ['))
  assert.ok(rows.length)
  for(const row of rows){
    const [_,code,path,anchor,problem,answer]=row.match(/^\| \[(\d+\.\d+)\]\(\.\.\/\.\.\/([^)]*)\) \| (.+?) \| (.+?) \| (.+?) \|$/)
    assert.ok(expected.has(code)&&!seen.has(code),code)
    seen.add(code)
    const order=Number(code.split('.')[0])
    assert.equal(Math.floor(order/100),part)
    const page=byLesson.get(order)
    assert.equal(page.path,path)
    assert.equal(page.digest,h.inputs[path],path)
    if(part<=2)assert.ok(page.text.includes(anchor),code+' '+anchor)
    else assert.equal(anchor,expected.get(code),code)
    assert.ok(problem.trim()&&answer.trim())
    hit.add(order)
  }
  const cells=new Set()
  for(const [w,x,y,overflow] of h.visits){
    const [n,px]=part===1?[x,y]:[y,x]
    assert.equal(overflow,0)
    if(!hit.has(n)){extras.push([part,n,w,px]);continue}
    const key=[n,w,px].join('.')
    assert.ok(!cells.has(key))
    cells.add(key)
  }
  for(const n of hit){
    assert.ok(!assignment.has(n),String(n))
    assignment.set(n,note)
    for(const width of [320,1280])for(const px of [17,22])assert.ok(cells.has([n,width,px].join('.')))
  }
  assert.equal(cells.size,hit.size*4)
  records.push({part,note:note.slice(base.length),lessons:hit.size,goals:rows.length,views:cells.size,noteHash:hash(content.get(note)),siteHash:hash(evidence)})
}
assert.equal(records.length,110)
assert.equal(assignment.size,180)
assert.equal(seen.size,906)
assert.equal(extras.length,4)
assert.ok(extras.every(([part,n])=>part===2&&n===4))
const summary=Array.from({length:17},(_,i)=>{
  const part=i+1,items=records.filter(r=>r.part===part)
  assert.ok(items.length)
  const total=k=>items.reduce((a,b)=>a+b[k],0)
  return {part,lessons:total('lessons'),goals:total('goals'),views:total('views'),ledgers:items.length}
})
const output={pin,catalog:hash(manifest),driver:hash(readFileSync(new URL(import.meta.url))),summary,extras,records}
const dest=new URL('./course-goals-20261230.json',import.meta.url)
if(process.argv.includes('--record'))writeFileSync(dest,JSON.stringify(output,null,2)+'\n',{flag:'wx'})
else assert.deepEqual(output,JSON.parse(readFileSync(dest)))
console.log(JSON.stringify({summary,extras}))
