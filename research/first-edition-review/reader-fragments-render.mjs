// Re-render the seven changed sources at both Git revisions with the textbook's VitePress settings.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
import matter from 'gray-matter'
import {decodeHTML} from 'entities'
import {createMarkdownRenderer} from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import {readerSources} from '../../docs/.vitepress/theme/utils/reader-sources.mjs'

const git=(...argv)=>execFileSync('git',argv,{maxBuffer:8<<20})
const hash=bytes=>createHash('sha256').update(bytes).digest('hex')
const baseline=JSON.parse(readFileSync(new URL('reader-links-evidence.json',import.meta.url))).commit
const commit=git('rev-parse','HEAD').toString().trim()
const files=git('diff','--name-only',baseline,commit,'--','docs/zh-cn').toString().trim().split('\n')
assert.equal(files.length,7)
const cat='docs/.vitepress/theme/data/catalog.json'
const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
const readCatalog=rev=>new Map(JSON.parse(git('show',rev+':'+cat)).map(r=>[r.id,r]))
const prior=readCatalog(baseline)
const current=readCatalog(commit)
assert.deepEqual(git('show',commit+':'+cat),readFileSync(cat))

function inspect(rev,catalog,path){
  const bytes=git('show',rev+':'+path)
  if(rev===commit)assert.deepEqual(bytes,readFileSync(path))
  const {content,data}=matter(bytes.toString())
  const page=catalog.get(data.id)
  const sources=readerSources(data.sources,data.id)
  assert.deepEqual(sources,readerSources(page.sources,page.id))
  const html=md.render(content,{path:resolve(path),relativePath:path.slice(5)})
  assert.ok(!html.includes('katex-error'))
  const body=[...html.matchAll(/<a\b[^>]*?\shref="(https?:\/\/[^"]+)"/g)].map(m=>decodeHTML(m[1]))
  const links=body.concat(sources.map(s=>s.url))
  const headings=[...html.matchAll(/<h[1-6]\b[^>]*?\sid="([^"]*)"/g)].map(m=>m[1])
  const formulas=[...html.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m=>m[1])
  assert.ok(headings.length>0)
  return {id:data.id,sha256:hash(bytes),links,headings,formulas,render:hash(html),entries:sources.length}
}
const pages=[]
for(const path of files){
  const earlier=inspect(baseline,prior,path)
  const now=inspect(commit,current,path)
  assert.deepEqual(now.formulas,earlier.formulas)
  assert.deepEqual(now.headings,earlier.headings)
  assert.equal(now.id,earlier.id)
  assert.equal(now.entries,earlier.entries)
  assert.notDeepEqual(now.links,earlier.links)
  assert.notEqual(now.sha256,earlier.sha256)
  pages.push({path,id:now.id,source:now.sha256,old_source:earlier.sha256,old_links:earlier.links,links:now.links,
      formulas:now.formulas.length,headings:now.headings.length,entries:now.entries})
}
const result={commit,baseline,driver:hash(readFileSync(new URL(import.meta.url))),catalog:hash(readFileSync(cat)),
    pages,full_build:false,uploaded:false}
writeFileSync(new URL('reader-fragments-render.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(pages.map(p=>[p.id,p.headings,p.formulas,p.links.length]))
