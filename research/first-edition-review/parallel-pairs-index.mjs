// Check every live heading against the actual index and preserve the previous title hierarchy.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join, dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { decodeHTML } from 'entities'

const here = dirname(fileURLToPath(import.meta.url))
const root = resolve(here, '../..')
const read = path => JSON.parse(readFileSync(path,'utf8'))
const receipt = tag => join(here, 'parallel-pairs-' + tag + '.json')
const hash = data => createHash('sha256').update(data).digest('hex')
const sum = path => hash(readFileSync(path))
const last = read(join(here, 'search-headings-index.json'))
const catalog = join(root, 'docs/.vitepress/theme/data/catalog.json')
const routes = new Map(read(catalog).map(p=>['/llm-from-zero'+p.link,'zh-cn/'+p.slug]))
const planned = read(receipt('search-cases')).targets.slice(-4)
const additions = new Set(planned.map(p=>p.target))
const math = read(join(here, 'search-headings-titles.json')).filter(p=>p.math)
const normalize = s => decodeHTML(s).replace(/\s+/g,' ').trim()
const entriesHash = index => hash(JSON.stringify([...index.keys()].sort().map(k=>[k,index.get(k)])))

async function inspect(folder) {
  const src = [['/llm-from-zero/','index'], ...routes]
  const keys = Object.keys(read(join(folder,'hashmap.json')))
  assert.deepEqual(keys.sort(),src.map(([,s])=>s.replaceAll('/','_').toLowerCase()+'.md').sort())
  const sitemap = readFileSync(join(folder,'sitemap.xml'),'utf8')
  const urls = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>decodeHTML(m[1]))
  assert.deepEqual(urls.sort(),src.map(([url])=>'https://docjlm.github.io'+url).sort())
  const chunks = join(folder,'assets/chunks')
  const files = readdirSync(chunks).filter(n=>n.startsWith('@localSearchIndexroot.')&&n.endsWith('.js'))
  assert.equal(files.length,1)
  const path = join(chunks,files[0])
  const db = JSON.parse((await import(pathToFileURL(path))).default)
  const index = new Map(Object.entries(db.documentIds).map(([i,id])=>[id,db.storedFields[i]]))
  assert.equal(index.size,db.documentCount)
  const old = new Map([...index].filter(([key])=>!additions.has(key)))
  assert.equal(entriesHash(old),last.pages.headingDigest)
  assert.equal(old.size,last.pages.sections)
  const headings = new Set(), equations = new Set()
  let pages = 0, expressions = 0
  for (const [url,slug] of routes) {
    const html = readFileSync(join(folder,slug+'.html'),'utf8')
    const body = html.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
    assert.ok(!body.includes('class="katex-error"'),url)
    const ids = new Set()
    let h1 = 0
    for (const [,k,id,inner] of body.matchAll(/<h([1-6])\b[^>]*?\sid="([^"]+)"[^>]*>([\s\S]*?)<\/h\1>/g)) {
      const key=url+'#'+id
      assert.ok(!ids.has(id),key)
      ids.add(id)
      if (!inner.includes('class="header-anchor"') && key !== '/llm-from-zero/zh-cn/#home-title') {
        assert.ok(/^(?:audio-)?v-\d/.test(id) || url==='/llm-from-zero/zh-cn/'&&['entrances-title','example-title'].includes(id),key)
        continue
      }
      if (k==='1') h1++
      headings.add(key)
      assert.ok(index.has(key),key)
      const title=normalize(index.get(key).title)
      if (inner.includes('class="katex"')) {
        equations.add(key)
        const labels = [...inner.matchAll(/<span [^>]*hidden[^>]*aria-hidden="true"[^>]*>([^<]+)<\/span>/g)]
        assert.equal(labels.length,(inner.match(/class="katex"/g)||[]).length)
        expressions += labels.length
        assert.ok(labels.every(m=>title.includes(normalize(m[1]))))
        assert.equal(normalize(inner.match(/class="header-anchor"[^>]*aria-label="([^"]+)"/)[1]),'定位到“'+title+'”')
      } else if (url!=='/llm-from-zero/zh-cn/') {
        const visible=inner.replace(/<a [^>]*class="header-anchor"[\s\S]*?<\/a>/g,'').replace(/<[^>]+>/g,'')
        assert.equal(normalize(visible),title,key)
      }
    }
    assert.equal(h1,1,url)
    pages++
  }
  assert.deepEqual(equations,new Set(math.map(p=>p.target)))
  assert.deepEqual(headings,new Set(index.keys()))
  for (const {target,query} of planned) assert.ok(index.get(target).title.includes(query))
  return {pages, sitemap:urls.length, sections:index.size, math:equations.size, expressions,
    oldSections:old.size, oldDigest:entriesHash(old), headingDigest:entriesHash(index), asset:sum(path)}
}

const stage = resolve(process.argv[2])
const normal = await inspect(join(stage,'../normal'))
console.log(normal)
const stamp=read(receipt('stage'))
assert.equal(sum(join(stage,'manifest.json')),stamp.manifest_sha256)
const pages = await inspect(join(stage,'pages'))
assert.equal(pages.headingDigest,normal.headingDigest)
const result = {commit:stamp.commit,priorCommit:last.commit,driver:sum(fileURLToPath(import.meta.url)),
  catalog:sum(catalog),normal,pages,added:[...additions]}
writeFileSync(receipt('index'),JSON.stringify(result,null,2)+'\n')
console.log(pages)
