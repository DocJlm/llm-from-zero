// Three exact-section searches using the shipped sharded index.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync, writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {makeLoader} from '../../docs/.vitepress/search-reuse.mjs'
import {tokenizeSearch} from '../../docs/.vitepress/search-tokenizer.mjs'

const questions=[
  ['文件名不同，为什么内容一样','resources/','material-evidence'],
  ['文件名一样，为什么摘要不同','resources/','lab-package-revisions'],
  ['报告里的目录和我的不同，怎么办','resources/','recorded-paths']
]
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
const root=resolve(process.argv[2])
const meta=JSON.parse(readFileSync(join(root,'checked-queries.json'))).info
const dirs=readdirSync(root).filter(n=>n.startsWith('pages-'))
assert.equal(dirs.length,1)
const stage=join(root,dirs[0])
assert.equal(sha(readFileSync(join(stage,'manifest.json'))),meta.manifest)
const pages=join(stage,'pages')
const chunks=join(pages,'assets/chunks')
const choices=readdirSync(chunks).filter(f=>f.startsWith('@localSearchIndexroot.')&&f.endsWith('.js'))
assert.equal(choices.length,1)
const index=join(chunks,choices[0])
assert.equal(sha(readFileSync(index)),meta.index)
const loader=makeLoader(globalThis,part=>{
  const raw=readFileSync(join(pages,part.fileName))
  assert.equal(part.fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
  return JSON.parse(raw)
})
const engine=loader.loadJSON((await import(pathToFileURL(index))).default,{
  fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}
})
const rows=[]
try{
  for(const [query,page,id] of questions){
    const results=await engine.search(query)
    const first=results[0]?.id
    console.log(query,results.length,first)
    assert.equal(first,'/llm-from-zero/zh-cn/'+page+'#'+id)
    rows.push({query,first,hits:results.length})
  }
}finally{loader.clear()}
writeFileSync(join(root,'sections.json'),JSON.stringify({...meta,rows,script:sha(readFileSync(new URL(import.meta.url)))},null,2)+'\n')
