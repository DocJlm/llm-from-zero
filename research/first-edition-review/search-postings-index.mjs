// Run the same pinned MiniSearch on both sides of the transport format.
import { strict as assert } from 'node:assert'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import MiniSearch from 'minisearch'
import { bookBuildMemory } from '../../docs/.vitepress/book-build-memory.mjs'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const phase = process.argv[2]
assert.ok(['before','after'].includes(phase))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const evidence = JSON.parse(readFileSync('research/proof-pages-v1/production-search.json')).asset
const file = resolve('docs/.vitepress/dist/assets/chunks', evidence.name)
assert.equal(sha(readFileSync(file)), evidence.sha256)
const input = (await import(pathToFileURL(file))).default
const packed = phase === 'after' ? input : JSON.parse(bookBuildMemory.transform(
  'export default '+JSON.stringify(input), '/@localSearchIndexroot'
).code.slice('export default '.length))
const obj = JSON.parse(packed)
assert.equal(obj.bookPostings, 1)
const plain = openPostings(obj)()
const raw = JSON.stringify(plain)
assert.equal(sha(raw),obj.sourceSHA256)
if (phase==='before') assert.equal(raw,input)
assert.equal(plain.documentCount, evidence.documents)
const options = {
  fields: ['title','titles','text'], storeFields:['title','titles'], tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false, prefix:true, combineWith:'AND', boost:{title:4,text:2,titles:1}}
}
const full = MiniSearch.loadJS(plain,options)
const loader = makeLoader()
const partial = loader.loadJSON(packed,options)
const probes = ['十秒为什么','模型卡上的','把脚本名换回','只认文档编号','显存','GPU显存','单个注意力',
  '单','单 单个','token','token tokeniz','0','8B','p','100','人','argparse','target_rate','VQ-VAE',
  'RAG','LoRA','Claude','Kimi','KDA','Agent','模型','模型 模型','1B 训练','单个注意力kernel',
  'DeepSeek','CS336','PPO','DDIM','的','？','  ','zzzzzzzznosuchbooksection227']
// Sample additional terms at fixed offsets including rare terms in this build.
for (let i=19;i<plain.index.length;i+=1721) probes.push(plain.index[i][0])
const checks = []
for (const query of probes) {
  const expected = full.search(query)
  const actual = partial.search(query)
  assert.deepEqual(actual,expected,query)
  checks.push({query,hits:actual.length,sha256:sha(JSON.stringify(actual))})
}
loader.clear()
const result = {asset:evidence,phase,raw_sha256:sha(raw),raw_bytes:Buffer.byteLength(raw),
  packed_bytes:Buffer.byteLength(packed),terms:plain.index.length,queries:checks.length,checks,
  checker:sha(readFileSync(new URL(import.meta.url))),
  scope:'本构建内将还原后的所有词条与打包前序列化值比对。每条查询核对全部返回对象，含顺序、分数、命中词与字段。不同构建的内部文档编号可能变化。'}
writeFileSync(new URL('search-postings-index-'+phase+'.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(result.raw_bytes,result.packed_bytes,result.terms,result.queries)
