// For the CPU setup edits no title, formula or sitemap changes were planned.
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { decodeHTML } from 'entities'

const dir = resolve(process.argv[2])
const file = name => new URL(name+'.json',import.meta.url)
const read = name => JSON.parse(readFileSync(file(name)))
const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const name = 'numpy-cpu-setup'
const prior = read('gate-restart-index')
const stamp = read(name+'-stage')
const lessons = read('../../docs/.vitepress/theme/data/catalog')
assert.equal(hash(readFileSync(join(dir,'manifest.json'))),stamp.manifest_sha256)

async function verify(folder) {
  const chunks = join(folder,'assets/chunks')
  const index = readdirSync(chunks).filter(n=>/^@localSearchIndexroot\.[^.]+\.js$/.test(n))
  assert.equal(index.length,1)
  const script = join(chunks,index[0])
  const db = JSON.parse((await import(pathToFileURL(script))).default)
  const headings = new Map(Object.entries(db.documentIds).map(([k,id])=>[id,db.storedFields[k]]))
  const headingDigest = hash(JSON.stringify([...headings.keys()].sort().map(k=>[k,headings.get(k)])))
  assert.equal(headings.size,db.documentCount)
  assert.equal(headings.size,prior.pages.sections)
  assert.equal(headingDigest,prior.pages.headingDigest)
  const seen = new Set()
  const tex = []
  let math=0,display=0
  for (const row of lessons) {
    const html = readFileSync(join(folder,'zh-cn',row.slug+'.html'),'utf8').match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
    assert.ok(!html.includes('class="katex-error"'),row.slug)
    for (const [,id,text] of html.matchAll(/<h[1-6]\b[^>]*?\sid="([^"]+)"[^>]*>([\s\S]*?)<\/h[1-6]>/g)) {
      const key = '/llm-from-zero'+row.link+'#'+id
      if (!text.includes('class="header-anchor"') && key!=='/llm-from-zero/zh-cn/#home-title') continue
      assert.ok(!seen.has(key) && headings.has(key),key)
      seen.add(key)
    }
    const formulas = [...html.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>m[1])
    assert.equal(formulas.length,(html.match(/class="katex"/g)||[]).length)
    math += formulas.length
    display += (html.match(/class="katex-display"/g)||[]).length
    tex.push([row.slug,formulas])
  }
  assert.deepEqual(seen,new Set(headings.keys()))
  const sitemap = readFileSync(join(folder,'sitemap.xml'),'utf8')
  const urls = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>decodeHTML(m[1]))
  assert.deepEqual(urls.sort(),['/',...lessons.map(row=>row.link)].map(path=>'https://docjlm.github.io/llm-from-zero'+path).sort())
  const result = {pages:lessons.length,urls:urls.length,math,display,tex:hash(JSON.stringify(tex)),headingDigest,sections:headings.size}
  for (const [key,value] of Object.entries(result)) assert.equal(value,prior.pages[key],key)
  return {...result,index:hash(readFileSync(script))}
}
const normal = await verify(join(dir,'../normal'))
const pages = await verify(join(dir,'pages'))
const receipt = {commit:stamp.commit,previous:prior.commit,driver:hash(readFileSync(new URL(import.meta.url))),
                 prior:hash(readFileSync(file('gate-restart-index'))),normal,pages}
writeFileSync(file(name+'-index'),JSON.stringify(receipt,null,2)+'\n')
console.log(pages)
