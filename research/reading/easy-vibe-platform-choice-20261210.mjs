// Inspect the two internal links in the introduction using the locked Markdown renderer.
import { strict as assert } from 'node:assert'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'

const root = resolve('.references/datawhalechina/easy-vibe')
const read = path => JSON.parse(readFileSync(path, 'utf8'))
const manifest = read('research/manifests/datawhalechina--easy-vibe.json')
const index = new Map(manifest.files.map(f => [f.path, f]))
const installed = read('node_modules/vitepress/package.json').version
const locked = read(resolve(root, 'package-lock.json')).packages['node_modules/vitepress'].version
assert.equal(installed, locked)
const renderer = await createMarkdownRenderer(resolve(root, 'docs'))
const runs = []
for (const lang of ['ar-sa','de-de','en','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw']) {
  const file = 'docs/'+lang+'/stage-3/cross-platform/choose-platform/index.md'
  const raw = readFileSync(resolve(root,file))
  assert.equal(createHash('sha256').update(raw).digest('hex'), index.get(file).sha256)
  const parts = raw.toString('utf8').split(/\r?\n/)
  const selected = [6,160,461].map(n => parts[n-1]).join('\n\n')
  const html = renderer.render(selected, {path:resolve(root,file),relativePath:file.slice(5)})
  const jumps = [...html.split('</p>')[0].matchAll(/href="#([^"]+)"/g)].map(m=>decodeURIComponent(m[1]))
  const ids = [...html.matchAll(/<h2\b[^>]*?\bid="([^"]+)"/g)].map(m=>m[1])
  assert.equal(jumps.length,2)
  assert.equal(ids.length,2)
  const cards = [...raw.toString('utf8').matchAll(/<NavCard\s+href="([^"]+)"/g)].map(m => m[1])
  assert.equal(cards.length,8)
  assert.ok(cards.every(url => url.startsWith('/'+lang+'/') && index.has('docs'+url+'index.md')))
  runs.push({lang, jumps, ids, matches:jumps.map((j,i)=>j===ids[i]), cards:cards.length})
}
console.log(JSON.stringify({source:manifest.commit, vitepress:installed, runs},null,2))
