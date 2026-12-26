// Reconstruct every serialized posting and check its search fragment against rendered HTML.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {openPostings} from '../../docs/.vitepress/search-postings.mjs'
import {splitPostings} from '../../docs/.vitepress/search-split.mjs'

const file=path=>readFileSync(path)
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const read=path=>JSON.parse(file(path))
const stage=resolve(process.argv[2])
const [folder,...rest]=readdirSync(stage).filter(n=>n.startsWith('pages-'))
assert.equal(rest.length,0)
const root=join(stage,folder,'pages')
const build=read(join(stage,'build.json'))
assert.equal(build.uploaded,false)
assert.equal(build.manifest,sha(file(join(stage,folder,'manifest.json'))))
const path=join(root,'assets/chunks')
const entries=readdirSync(path).filter(n=>n.startsWith('@localSearchIndexroot.')&&n.endsWith('.js'))
assert.equal(entries.length,1)
const entry=join(path,entries[0])
const index=JSON.parse((await import(pathToFileURL(entry))).default)
const {parts,...header}=index
const rows=[]
let bytes=0
assert.deepEqual(parts.map(x=>x.fileName).sort(),readdirSync(join(root,'assets/search')).map(n=>'assets/search/'+n).sort())
for(const p of parts) {
  assert.match(p.fileName,/^assets\/search\/[a-f0-9]{32}\.json$/)
  const b=file(join(root,p.fileName))
  assert.equal(p.fileName,'assets/search/'+sha(b).slice(0,32)+'.json')
  assert.equal(p.integrity,'sha256-'+createHash('sha256').update(b).digest('base64'))
  const group=JSON.parse(b)
  assert.equal(p.count,group.length)
  rows.push(...group)
  bytes+=b.length
}
const complete={...header,rows}
const emitted=[]
const again=splitPostings(complete,asset=>{
  emitted.push(asset.fileName)
  assert.equal(asset.source,file(join(root,asset.fileName)).toString('utf8'))
})
assert.deepEqual(again,index)
assert.equal(emitted.length,parts.length)
const reconstructed=openPostings(complete)()
assert.equal(reconstructed.index.length,rows.length)
const raw=JSON.stringify(reconstructed)
assert.equal(sha(raw),header.sourceSHA256)
const byPath=new Map()
for(const id of Object.values(header.documentIds)){
  assert.ok(id.startsWith('/llm-from-zero/zh-cn/'))
  const [route,anchor]=id.slice('/llm-from-zero/'.length).split('#')
  assert.ok(anchor && route && !route.includes('..'))
  const filename=route+(route.endsWith('/')?'index.html':'.html')
  if(!byPath.has(filename)) byPath.set(filename,[])
  byPath.get(filename).push(decodeURIComponent(anchor))
}
let anchors=0
for(const [name,ids] of byPath){
  const html=file(join(root,name)).toString('utf8')
  const actual=new Set(Array.from(html.matchAll(/\bid="([^"]+)"/g),m=>m[1]))
  for(const id of ids)assert.ok(actual.has(id),name+'#'+id)
  anchors+=ids.length
}
const catalog=read(new URL('../../docs/.vitepress/theme/data/catalog.json',import.meta.url))
assert.equal(byPath.size,560)
assert.deepEqual(new Set(byPath.keys()),new Set(catalog.map(row=>'zh-cn/'+row.slug+'.html')))
assert.equal(anchors,header.documentCount)
assert.ok(anchors>9577)
const report={commit:build.source,manifest:build.manifest,entry:sha(file(entry)),parts:parts.length,
  bytes,terms:rows.length,documents:anchors,pages:byPath.size,sourceSHA256:sha(raw),
  rawBytes:Buffer.byteLength(raw),script:sha(file(new URL(import.meta.url)))}
writeFileSync(join(stage,'rebuilt-search.json'),JSON.stringify(report,null,2)+'\n')
console.log(report)
