// Fetch each unique search destination and check all its fragments in the rendered HTML.
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'

const [phase, dir] = process.argv.slice(2)
assert.ok(['ordinary','staged'].includes(phase))
const normal = phase==='ordinary'
const local = name => new URL('./han-titles-'+name+'.json',import.meta.url)
const read = name => JSON.parse(readFileSync(local(name)))
const sha = b => createHash('sha256').update(b).digest('hex')
const base = 'http://127.0.0.1:' + (normal ? 4275 : 4268)
const asset = read(normal ? 'index' : 'pages').asset
const path = join(dir, 'assets/chunks', asset.name)
assert.equal(sha(readFileSync(path)), asset.sha256)
const {documentIds,documentCount} = JSON.parse((await import(pathToFileURL(path))).default)
assert.equal(documentCount, new Set(Object.values(documentIds)).size)
const routes = new Map()
const ids = Object.values(documentIds).sort()
for (const ref of ids) {
  const u = new URL(ref, base)
  assert.equal(u.origin,base)
  assert.ok(u.pathname.startsWith('/llm-from-zero/') && u.hash.length>1 && !u.search)
  if (!routes.has(u.pathname)) routes.set(u.pathname, [])
  routes.get(u.pathname).push(decodeURIComponent(u.hash.slice(1)))
}
const problems=[], evidence=[]
const urls=[...routes.keys()]
async function check(url){
  const file=decodeURIComponent(url.slice('/llm-from-zero/'.length))+(url.endsWith('/')?'index':'')+'.html'
  const response=await fetch(base+url,{redirect:'error'})
  assert.equal(response.status,200,url)
  const data=Buffer.from(await response.arrayBuffer())
  assert.ok(data.equals(readFileSync(join(dir,file))),file)
  const html=data.toString('utf8')
  const found=new Map()
  for (const m of html.matchAll(/\sid="([^"]+)"/g))found.set(m[1],(found.get(m[1])||0)+1)
  const targets=routes.get(url)
  for (const id of targets) if (found.get(id)!==1) problems.push([url,id,found.get(id)??0])
  return [file,sha(data),targets.length]
}
for (let i=0;i<urls.length;i+=4) evidence.push(...await Promise.all(urls.slice(i,i+4).map(check)))
const summary={commit:read('build').commit,phase,asset:asset.sha256,checker:sha(readFileSync(new URL(import.meta.url))),
  targets:documentCount, pages:urls.length, ids:sha(JSON.stringify(ids)),responses:sha(JSON.stringify(evidence)),
  problems:problems.sort(), scope:'Every distinct route returned HTTP 200 and matched the HTML file. Count each fragment ID in the static document, without assuming a successful scroll.'}
console.log(summary.targets, summary.pages, summary.problems.length, summary.problems.slice(0,4))
writeFileSync(local(phase+'-targets'),JSON.stringify(summary,null,2)+'\n')
assert.equal(problems.length,0)
