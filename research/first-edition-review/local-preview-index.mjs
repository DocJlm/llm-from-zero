// Preserve every existing heading and hierarchy. Validate any additions against rendered lesson headings.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync,readdirSync,writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { decodeHTML } from 'entities'
import assert from 'node:assert/strict'

const file = name => new URL(name+'.json',import.meta.url)
const read = name => JSON.parse(readFileSync(file(name)))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const hierarchy = headings => sha(JSON.stringify([...headings.keys()].sort().map(k=>[k,headings.get(k)])))
const base = '/llm-from-zero'
const lessons = read('../../docs/.vitepress/theme/data/catalog')
const [folderArg,name,previous,reference] = process.argv.slice(2)
assert.ok(!reference || /^[a-z][a-z0-9-]+$/.test(reference))
assert.ok(folderArg && [name,previous].every(t=>typeof t==='string' && /^[a-z][a-z0-9-]+$/.test(t)))
const old = read(previous+'-index')
const known=read(previous+'-search-cases')
const next=read(name+'-search-cases')
assert.deepEqual(next.targets.slice(0,known.targets.length),known.targets)
assert.equal(next.baseline,known.baseline)
const newKeys=next.targets.slice(known.targets.length)
const delta = new Set(newKeys.map(t=>t.target))
assert.equal(delta.size,newKeys.length)
const folder=resolve(folderArg)
import { localPreview } from './local-preview-stamps.mjs'
const stage=localPreview(folder)

// An expanded edition needs a prior, committed prediction. It cannot be computed
// from these two builds or used to waive the full previous heading comparison.
let expected = null
if (reference) {
  const key = reference+'-expected'
  const get = (...args) => execFileSync('git',args,{encoding:'utf8'}).trim()
  const frozen = execFileSync('git',['show',stage.commit+':research/first-edition-review/'+key+'.json'])
  assert.ok(frozen.equals(readFileSync(file(key))))
  const prediction = JSON.parse(frozen)
  assert.equal(prediction.fullRebuild,false)
  assert.equal(prediction.prior,old.commit)
  assert.match(prediction.revision,/^[0-9a-f]{40}$/)
  const inputs=['docs','labs','scripts','package.json','package-lock.json','preview.config.mjs']
  assert.equal(get('diff','--name-only',prediction.revision,stage.commit,'--',...inputs),'')
  const changed=get('diff','--name-only',old.commit,stage.commit,'--','docs/zh-cn').split('\n')
  assert.deepEqual(changed,prediction.changed)
  assert.equal(prediction.expected.sections,old.pages.sections+delta.size)
  expected={sha256:sha(frozen),key,fields:prediction.expected}
}

async function verify(dir) {
  const chunks=join(dir,'assets/chunks')
  const name=readdirSync(chunks).filter(n=>/^@localSearchIndexroot\.[^.]+\.js$/.test(n))
  assert.equal(name.length,1)
  const script=join(chunks,name[0])
  const db=JSON.parse((await import(pathToFileURL(script))).default)
  const headings=new Map(Object.entries(db.documentIds).map(([k,id])=>[id,db.storedFields[k]]))
  assert.equal(headings.size,db.documentCount)
  const prior=new Map([...headings].filter(([k])=>!delta.has(k)))
  assert.equal(hierarchy(prior),old.pages.headingDigest)
  assert.equal(prior.size,old.pages.sections)
  const unique=new Set()
  let math=0,display=0
  const expressions=[]
  for(const row of lessons){
    const path=join(dir,'zh-cn',row.slug+'.html')
    const html=readFileSync(path,'utf8').match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
    assert.ok(!html.includes('class="katex-error"'),row.slug)
    for(const [,id,text] of html.matchAll(/<h[1-6]\b[^>]*?\sid="([^"]+)"[^>]*>([\s\S]*?)<\/h[1-6]>/g)){
      const key=base+row.link+'#'+id
      if(!text.includes('class="header-anchor"')&&key!==base+'/zh-cn/#home-title')continue
      assert.ok(!unique.has(key)&&headings.has(key),key)
      unique.add(key)
      if(delta.has(key)){
        const visible=decodeHTML(text.replace(/<a [^>]*class="header-anchor"[\s\S]*?<\/a>/g,'').replace(/<[^>]+>/g,'')).trim()
        assert.equal(visible,decodeHTML(headings.get(key).title))
        assert.ok(visible.includes(newKeys.find(t=>t.target===key).query))
      }
    }
    const formulas=[...html.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>m[1])
    assert.equal(formulas.length,(html.match(/class="katex"/g)||[]).length)
    math+=formulas.length
    display+=(html.match(/class="katex-display"/g)||[]).length
    expressions.push([row.slug,formulas])
  }
  assert.deepEqual(unique,new Set(headings.keys()))
  const sitemap=readFileSync(join(dir,'sitemap.xml'),'utf8')
  const urls=[...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>decodeHTML(m[1]))
  assert.deepEqual(urls.sort(),['/',...lessons.map(p=>p.link)].map(part=>'https://docjlm.github.io'+base+part).sort())
  return {pages:lessons.length,urls:urls.length,math,display,tex:sha(JSON.stringify(expressions)),
    headingDigest:hierarchy(headings),oldSections:prior.size,sections:headings.size,index:sha(readFileSync(script))}
}
const normal=await verify(join(folder,'normal'))
const pages=await verify(join(folder,'pages'))
assert.deepEqual({...normal,index:null},{...pages,index:null})
for (const field of ['pages','urls','math','display','tex']) {
  assert.equal(pages[field],(expected?.fields ?? old.pages)[field],field)
}
if (expected) {
  for (const field of ['sections','headingDigest']) assert.equal(pages[field],expected.fields[field],field)
}
const receipt={localPreview:stage,commit:stage.commit,previous:old.commit,driver:sha(readFileSync(new URL(import.meta.url))),
  prior:sha(readFileSync(file(previous+'-index'))),...(expected ? {expected} : {}),added:[...delta],normal,pages}
writeFileSync(file(name+'-index'),JSON.stringify(receipt,null,2)+'\n')
console.log(pages)
