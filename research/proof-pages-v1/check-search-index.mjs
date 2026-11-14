import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFile, readdir, writeFile } from 'node:fs/promises'
import { resolve, relative } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = fileURLToPath(new URL('.',import.meta.url))
const root = resolve(here,'../..')
const dist = resolve(root,'docs/.vitepress/dist')
const chunks = resolve(dist,'assets/chunks')
const candidates = (await readdir(chunks)).filter(f=>f.includes('localSearchIndex') && f.endsWith('.js'))
const indices = []
for (const name of candidates) {
  const file = resolve(chunks,name)
  const mod = await import(pathToFileURL(file))
  if (typeof mod.default !== 'string') continue
  const index = JSON.parse(mod.default)
  if (typeof index.documentCount !== 'number' || !index.documentIds) continue
  const bytes = await readFile(file)
  const url = 'http://127.0.0.1:4267/llm-from-zero/'+relative(dist,file).replaceAll('\\','/')
  const response = await fetch(url)
  assert.equal(response.status,200)
  assert(bytes.equals(Buffer.from(await response.arrayBuffer())))
  indices.push({name,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex'),
    documents:index.documentCount, routes:new Set(Object.values(index.documentIds).map(id=>id.split('#')[0]))})
}
assert.equal(indices.length,1)
const [{routes,...asset}] = indices
const catalog = JSON.parse(await readFile(resolve(root,'docs/.vitepress/theme/data/catalog.json'),'utf8'))
const found = catalog.filter(row=>routes.has('/llm-from-zero'+row.link))
const missing = catalog.filter(row=>!routes.has('/llm-from-zero'+row.link)).map(({kind,link})=>({kind,link}))
const evidence = {asset, articles:catalog.filter(r=>r.kind!=='navigation').length,
  indexedArticles:found.filter(r=>r.kind!=='navigation').length, indexedNavigation:found.filter(r=>r.kind==='navigation').length,missing}
await writeFile(resolve(here,'production-search.json'),JSON.stringify(evidence,null,2)+'\n')
assert.equal(evidence.indexedArticles,evidence.articles,JSON.stringify(missing))
console.log(evidence)
