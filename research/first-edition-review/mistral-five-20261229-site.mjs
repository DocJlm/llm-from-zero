// Use the client loader and the exact bundle whose full-title checks were recorded.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join, resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const hash = bytes => createHash('sha256').update(bytes).digest('hex')
const work = resolve(process.argv[2])
const load = name => JSON.parse(readFileSync(join(work, name+'.json')))
const info = load('rebuilt-search')
const [dir] = readdirSync(work).filter(name=>name.startsWith('pages-'))
const folder = join(work, dir)
assert.equal(hash(readFileSync(join(folder,'manifest.json'))), info.manifest)
const pages = join(folder,'pages')
const chunks = join(pages,'assets','chunks')
const names = readdirSync(chunks).filter(n=>/^@localSearchIndexroot\..+\.js$/.test(n))
assert.equal(names.length, 1)
const source = join(chunks,names[0])
assert.equal(hash(readFileSync(source)),info.entry)
const loader = makeLoader(globalThis,part=>{
  const raw=readFileSync(join(pages,part.fileName))
  assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
  return JSON.parse(raw)
})
const engine = loader.loadJSON((await import(pathToFileURL(source))).default,{
  fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}
})
const build=load('build')
assert.equal(info.commit,build.source)
assert.equal(build.uploaded,false)
const model='models/mistral-general-models#mistral-five-overlap'
const paper='papers/mistral-general#large4-two-kinds'
const lab='labs/revision-ledger#'
const queries=[
  ['两个词元各选十个专家',model],
  ['3,342,336',model],
  ['专家输入宽度',model],
  ['谁挑了历史位置',paper],
  ['挑位置和取内容',paper],
  ['索引器的查询投影',paper],
  ['用三个位置分清',lab+'positions-versus-values'],
  ['read_two',lab+'positions-versus-values'],
  ['两个词元重复选中几个专家',lab+'two-sets'],
  ['420, 336, 28',lab+'two-sets']
]
const rows=[]
try{
  for (const [query,path] of queries) {
    const target='/llm-from-zero/zh-cn/'+path
    const hits=await engine.search(query)
    const rank=hits.findIndex(r=>r.id===target)+1
    rows.push({query,path,rank,hits:hits.length,first:hits[0]?.id ?? null})
    console.log(query,rank,hits.length,hits[0]?.id)
  }
} finally {
  loader.clear()
}
writeFileSync(join(work,'three-lessons.json'), JSON.stringify({manifest:info.manifest,entry:info.entry,
  driver:hash(readFileSync(new URL(import.meta.url))),rows},null,2)+'\n')
