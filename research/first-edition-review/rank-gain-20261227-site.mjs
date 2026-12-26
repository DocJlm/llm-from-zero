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
const {info} = load('checked-queries')
const [dir] = readdirSync(work).filter(name=>name.startsWith('pages-'))
const folder = join(work, dir)
assert.equal(hash(readFileSync(join(folder,'manifest.json'))), info.manifest)
const pages = join(folder,'pages')
const chunks = join(pages,'assets','chunks')
const names = readdirSync(chunks).filter(n=>/^@localSearchIndexroot\..+\.js$/.test(n))
assert.equal(names.length, 1)
const source = join(chunks,names[0])
assert.equal(hash(readFileSync(source)),info.index)
const loader = makeLoader(globalThis,part=>{
  const raw=readFileSync(join(pages,part.fileName))
  assert.equal(part.fileName,'assets/search/'+hash(raw).slice(0,32)+'.json')
  return JSON.parse(raw)
})
const engine = loader.loadJSON((await import(pathToFileURL(source))).default,{
  fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}
})
const rows=[]
const prefix='/llm-from-zero/zh-cn/'
const lesson='course/15-applications/retrieval-answer-evaluation#same-three'
const paper='papers/bge-m3#query-weights'
const lab='labs/code-file-retrieval#binary-gain'
const speech='papers/minimax-speech#weights'
const shared='每种语言等权'
const cases=[
  ['前三名是同三份资料，谁会赢？',lesson],
  ['临界值约为 3.819',lesson],
  ['276 对',lesson],
  ['同一行成绩，为什么算出了两个平均分',paper],
  [shared,paper],
  ['MIRACL '+shared,paper],
  ['词错率 '+shared,speech],
  ['按开发题数加权',paper],
  ['把增益规则换成指数',lab],
  ['为什么还要看名次',lab]
]
try {
  for (const [query,target] of cases) {
    const results=await engine.search(query)
    const rank=results.findIndex(r=>r.id===prefix+target)+1
    rows.push({query,rank,hits:results.length,first:results[0]?.id,target:prefix+target,
      ...(query===shared ? {matches:results.map(r=>[r.id,r.title]),originalFirstGoalMet:rank===1} : {})})
    console.log(query,rank,results.length,results[0]?.id)
  }
} finally { loader.clear() }
const general=rows.find(r=>r.query===shared)
// This phrase appears verbatim in two MiniMax subsections and in the new BGE table.
// Preserve the missed first-place prediction. Test each topic separately as well.
assert.equal(general.first,prefix+speech)
assert.equal(general.rank,3)
assert.equal(general.matches[general.rank-1][0],prefix+paper)
const preferred=rows.filter(r=>r.query!==shared)
for (const row of preferred) assert.equal(row.rank,1,row.query)
writeFileSync(join(work,'gain-sections.json'),JSON.stringify({
  ...info,rows,originalQueries:8,originalMisses:[shared],separateTopics:2,
  script:hash(readFileSync(new URL(import.meta.url)))
},null,2)+'\n')
