// Parse the same frozen 13 tutorials with the locked VitePress Markdown renderer.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'

const root=resolve('.references/datawhalechina/easy-vibe')
const json=p=>JSON.parse(readFileSync(p,'utf8'))
const manifest=json('research/manifests/datawhalechina--easy-vibe.json')
const files=new Map(manifest.files.map(f=>[f.path,f]))
const snapshot='65e32331db5fdf2deacc0cd5e1327861dcfe1b27'
const pending=JSON.parse(execFileSync('git',['show',snapshot+':research/reading-audit-20261108/text-queue.json'],
  {maxBuffer:8*1024*1024})).pending
const routes=[...new Set(pending.map(x=>x.path.split('/').slice(2).join('/')))].sort()
assert.equal(routes.length,13)
const md=await createMarkdownRenderer(resolve(root,'docs'))
const version=json('node_modules/vitepress/package.json').version
assert.equal(version,json(resolve(root,'package-lock.json')).packages['node_modules/vitepress'].version)
const results=[]
function summarize(path) {
  const bytes=readFileSync(resolve(root,path))
  assert.equal(createHash('sha256').update(bytes).digest('hex'),files.get(path).sha256)
  const source=bytes.toString('utf8').replace(/^\uFEFF/,'')
  const lines=source.split(/\r?\n/)
  const body=source.replace(/^---\r?\n[\s\S]*?\r?\n---(?=\r?\n)/,s=>'\n'.repeat(s.split('\n').length-1))
  const tokens=md.parse(body,{path:resolve(root,path),relativePath:path.slice(5)})
  const headings=tokens.filter(t=>t.type==='heading_open').map(t=>t.tag)
  const fences=tokens.filter(t=>t.type==='fence').map(t=>{
    const last=lines[t.map[1]-1]?.replace(/^\s*(?:>\s*)*/,'').trim()
    return {lines:[t.map[0]+1,t.map[1]],type:t.info.trim(),closed:t.map[1]-t.map[0]>1 && last?.startsWith(t.markup) && /^(`+|~+)$/.test(last),empty:!t.content.trim()}
  })
  const images=[...source.matchAll(/!\[[^\]]*\]\(([^\s)]+)\)/g)].map(m=>m[1].split('/').at(-1))
  return {path,blob:files.get(path).blob_sha,headings,fences,images}
}
for (const route of routes) {
  const canonical=summarize('docs/zh-cn/'+route)
  for(const row of pending.filter(x=>x.path.endsWith('/'+route))) {
    const x=summarize(row.path)
    assert.equal(row.blob,x.blob)
    results.push({path:x.path,blob:x.blob,canonical:canonical.path,canonical_blob:canonical.blob,
      headings:x.headings.length,canonical_headings:canonical.headings.length,
      same_heading_levels:x.headings.join(',')===canonical.headings.join(','),
      fences:x.fences.length,canonical_fences:canonical.fences.length,unclosed:x.fences.filter(q=>!q.closed),
      markdown_images:x.images.length,canonical_markdown_images:canonical.images.length,
      same_image_names_in_order:JSON.stringify(x.images)===JSON.stringify(canonical.images)})
  }
}
assert.equal(results.length,113)
console.log(JSON.stringify({snapshot,upstream:manifest.commit,renderer:version,results},null,2))
