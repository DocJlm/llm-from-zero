// Locate the two assignment containers in each fixed article and render their bounded excerpts.
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'
import { createMarkdownRenderer } from 'vitepress'

const root = resolve('.references/datawhalechina/easy-vibe')
const read = path => JSON.parse(readFileSync(path,'utf8'))
const files = read('research/manifests/datawhalechina--easy-vibe.json')
const index = new Map(files.files.map(f=>[f.path,f]))
const renderer = await createMarkdownRenderer(resolve(root,'docs'))
const installed = read('node_modules/vitepress/package.json').version
assert.equal(installed,read(resolve(root,'package-lock.json')).packages['node_modules/vitepress'].version)
const results=[]
for (const locale of ['zh-cn','ar-sa','de-de','en','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw']) {
  const path = 'docs/'+locale+'/stage-1/appendix-a-product-thinking/index.md'
  const bytes = readFileSync(resolve(root,path))
  assert.equal(createHash('sha256').update(bytes).digest('hex'),index.get(path).sha256)
  const lines = bytes.toString('utf8').split(/\r?\n/)
  const cards=[]
  for (const [i,s] of lines.entries()) {
    if (!s.trim().startsWith('<StageAssignmentCard ')) continue
    const j = lines.findIndex((line,k)=>k>i && line.includes('</StageAssignmentCard>'))
    assert.ok(j>i)
    const excerpt = lines.slice(i,j+1)
    const headings = excerpt.filter(x=>x.startsWith('# '))
    const html = renderer.render(excerpt.join('\n'),{path:resolve(root,path),relativePath:path.slice(5)})
    assert.ok(html.includes('<StageAssignmentCard') && html.includes('</StageAssignmentCard>'))
    const inside = html.split('<StageAssignmentCard')[1].split('</StageAssignmentCard>')[0]
    const rendered = [...inside.matchAll(/<h1\b[^>]*?\bid="([^"]+)"/g)].map(m=>m[1])
    cards.push({range:[i+1,j+1],next_section_headings:headings,rendered_h1_ids:rendered})
  }
  assert.equal(cards.length,2)
  results.push({locale,path,blob:index.get(path).blob_sha,cards})
}
console.log(JSON.stringify({commit:files.commit,renderer:installed,results},null,2))
