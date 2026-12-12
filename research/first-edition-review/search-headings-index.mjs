// Compare the search archive against the sitemap, actual VitePress chunks and rendered anchors.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync, writeFileSync, existsSync } from 'node:fs'
import { join, dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { decodeHTML } from 'entities'
const here = dirname(fileURLToPath(import.meta.url))
const root = resolve(here, '../..')
const load = p => JSON.parse(readFileSync(p, 'utf8'))
const hash = data => createHash('sha256').update(data).digest('hex')
const sum = path => hash(readFileSync(path))
const record = n => join(here, 'search-headings-' + n + '.json')
const prior = n => join(here, 'meta-step-' + n + '.json')
const prefix = '/llm-from-zero/'
const origin = 'https://docjlm.github.io'
const catalog = join(root, 'docs/.vitepress/theme/data/catalog.json')
const articles = load(catalog)
const routes = new Map(articles.map(row => [prefix + row.link.slice(1), 'zh-cn/' + row.slug]))
const files = ['labs/104-audio/ORIGIN.md','labs/159-belief-query/contract.md','labs/159-belief-query/training-design.md']
const plan = load(record('titles'))
const cases = new Map(plan.map(r=>[r.target,r]))
const menu = new Set(['/zh-cn/#entrances-title','/zh-cn/#example-title'].map(s=>prefix + s.slice(1)))
const sort = a => [...a].sort()
const matchSet = (got,want) => assert.deepEqual(sort(got), sort(want))
const allRoutes = fresh => [[prefix, 'index'], ...routes, ...(fresh ? [] : files.map(file => {
  const page = 'public/' + file.slice(0,-3)
  return [prefix+page, page]
}))]
const expectedURL = ([link]) => origin+link
const compact = str => str.replace(/\s+/g,' ').trim()

async function audit(folder, fresh) {
  const source = allRoutes(fresh)
  const keys = load(join(folder, 'hashmap.json'))
  matchSet(Object.keys(keys), source.map(([,file])=>file.toLowerCase().replaceAll('/','_')+'.md'))
  const sitemap = readFileSync(join(folder, 'sitemap.xml'),'utf8')
  const urls = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>decodeHTML(m[1]))
  matchSet(urls, source.map(expectedURL))
  const attachments = {}
  for (const f of files) {
    const sha = sum(join(folder, f))
    assert.equal(sha, sum(join(root, 'docs/public', f)))
    assert.equal(existsSync(join(folder, 'public', f.slice(0,-3)+'.html')), !fresh)
    attachments[f] = sha
  }
  const chunks = join(folder, 'assets/chunks')
  const names = readdirSync(chunks).filter(n=>n.startsWith('@localSearchIndexroot.') && n.endsWith('.js'))
  assert.equal(names.length,1)
  const path = join(chunks, names[0])
  const db = JSON.parse((await import(pathToFileURL(path))).default)
  const indexed = new Map(Object.entries(db.documentIds).map(([i,id])=>[id,db.storedFields[i]]))
  assert.equal(indexed.size, db.documentCount)
  const byPage = Map.groupBy(indexed.keys(), x=>x.split('#')[0])
  matchSet(byPage.keys(), source.slice(1).map(row=>row[0]))
  const headings = new Set(), unexpected = [], differing = [], math = []
  let internal=0, titles=0, formulas=0
  for (const [url, file] of source.slice(1)) {
    const html = readFileSync(join(folder, file+'.html'), 'utf8')
    const body = html.match(/<main\b[^>]*>([\s\S]*?)<\/main>/)[1]
    assert.ok(!body.includes('class="katex-error"'), file)
    const ids = new Set()
    for (const [,kind,id,inside] of body.matchAll(/<h([1-6])\b[^>]*?\sid="([^"]+)"[^>]*>([\s\S]*?)<\/h\1>/g)) {
      assert.ok(!ids.has(id), [file,id].join('#'))
      ids.add(id)
      const key = url + '#' + id
      if (!inside.includes('class="header-anchor"') && key !== prefix+'zh-cn/#home-title') {
        if (/^(?:audio-)?v-\d/.test(id)) internal++
        else if (!menu.has(key)) unexpected.push(key)
        continue
      }
      headings.add(key)
      if (!indexed.has(key)) assert.ok(!fresh && cases.get(key)?.prior===null, 'Missing index entry: '+key)
      const indexedTitle = decodeHTML(indexed.get(key)?.title ?? '')
      const hasFormula = inside.includes('class="katex"')
      if (hasFormula) {
        math.push(key)
        assert.ok(cases.get(key)?.math,key)
        const n = (inside.match(/class="katex"/g)||[]).length
        formulas += n
        if (fresh) {
          assert.equal((inside.match(/class="ignore-header"/g)||[]).length, n)
          const aliases = [...inside.matchAll(/<span [^>]*hidden[^>]*aria-hidden="true"[^>]*>([^<]+)<\/span>/g)]
          assert.equal(aliases.length, n, key)
          assert.ok(aliases.every(m=>indexedTitle.includes(decodeHTML(m[1]))),key)
          const label = decodeHTML(inside.match(/class="header-anchor"[^>]*aria-label="([^"]+)"/)[1])
          assert.equal(label,'定位到“'+indexedTitle+'”')
        }
      } else if (url !== prefix+'zh-cn/') {
        const heading = decodeHTML(inside.replace(/<a [^>]*class="header-anchor"[\s\S]*?<\/a>/g,'').replace(/<[^>]+>/g,''))
        if (compact(heading)!==compact(indexedTitle)) differing.push([key,compact(heading),compact(indexedTitle)])
      }
      if (kind==='1') titles++
    }
  }
  assert.deepEqual(unexpected,[])
  assert.deepEqual(differing,[])
  matchSet(math,plan.filter(r=>r.math).map(r=>r.target))
  assert.equal(titles,source.length-1)
  assert.ok([...indexed.keys()].every(id=>headings.has(id)))
  if (fresh) matchSet(headings,indexed.keys())
  for (const r of plan) {
    if (!fresh && !r.prior) assert.ok(!indexed.has(r.target))
    else assert.equal(fresh ? decodeHTML(indexed.get(r.target).title) : indexed.get(r.target).title,
                      fresh ? r.title : r.prior, r.target)
  }
  const sorted = sort(indexed.keys()).map(k=>[k,indexed.get(k)])
  const summary = {sitemap:urls.length, map:Object.keys(keys).length, articles:routes.size,
    indexedPages:byPage.size, sections:indexed.size, articleAnchors:headings.size, componentHeadings:internal,
    formulas, mathTitles:math.length, checkedTitles:plan.length, attachments, index:sum(path),
    headingDigest:hash(JSON.stringify(sorted)), mapDigest:sum(join(folder,'hashmap.json')),
    sitemapDigest:hash(sitemap)}
  return {summary,indexed}
}

const [previous,work,stage] = process.argv.slice(2)
const original = await audit(previous, false)
const ordinary = await audit(join(work,'normal'),true)
const changed = [], removed = [], added = []
for (const [k, data] of original.indexed) {
  if (!ordinary.indexed.has(k)) removed.push(k)
  else if (JSON.stringify(ordinary.indexed.get(k)) !== JSON.stringify(data)) changed.push(k)
}
for (const k of ordinary.indexed.keys()) if (!original.indexed.has(k)) added.push(k)
assert.equal(removed.length,13)
assert.ok(removed.every(k=>k.startsWith(prefix+'public/labs/')))
matchSet(added,plan.filter(r=>r.prior===null).map(r=>r.target))
matchSet(changed,plan.filter(r=>r.math && r.prior).map(r=>r.target))
console.log(ordinary.summary)
if (stage) {
  const staged=await audit(join(stage,'pages'),true)
  assert.deepEqual(ordinary.indexed, staged.indexed)
  const old = load(prior('stage')), inputs = load(record('stage'))
  assert.equal(load(record('build')).commit, inputs.commit)
  assert.equal(inputs.manifest_sha256,sum(join(stage,'manifest.json')))
  const result = {driver:sum(fileURLToPath(import.meta.url)), catalog:sum(catalog), plan:sum(record('titles')),
    priorCommit:old.commit,commit:inputs.commit,source:original.summary,normal:ordinary.summary,pages:staged.summary,
    removed:sort(removed), added, changed:sort(changed)}
  writeFileSync(record('index'),JSON.stringify(result,null,2)+'\n')
}
