// Preserve every existing heading and hierarchy. Validate any additions against rendered lesson headings.
import { createHash } from 'node:crypto'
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
const [folderArg,name,previous] = process.argv.slice(2)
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
for(const field of ['pages','urls','math','display','tex'])assert.equal(pages[field],old.pages[field])
const receipt={localPreview:stage,commit:stage.commit,previous:old.commit,driver:sha(readFileSync(new URL(import.meta.url))),
  prior:sha(readFileSync(file(previous+'-index'))),added:[...delta],normal,pages}
writeFileSync(file(name+'-index'),JSON.stringify(receipt,null,2)+'\n')
console.log(pages)
