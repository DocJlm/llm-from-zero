// Size comparison on the frozen, pre-split production asset. No network timing here.
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import { splitPostings } from '../../docs/.vitepress/search-split.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const root = resolve(process.argv[2])
const read = file => JSON.parse(readFileSync(new URL(file,import.meta.url)))
const frozen = read('./search-status-index.json')
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
assert.equal(sha(readFileSync(root)),frozen.asset.sha256)
const packed = JSON.parse((await import(pathToFileURL(root))).default)
const queries = frozen.checks.map(s=>s.query)
const examples = ['十秒为什么','模型卡上的','只认文档编号','GPU显存','单','p','1B 训练']
const trials=[]
for(const kib of [16,32,64,96,128,256]){
  const sizes=new Map()
  const data=splitPostings(packed,({fileName,source})=>sizes.set(fileName,Buffer.byteLength(source)),kib*1024)
  const header=Buffer.byteLength(JSON.stringify(data))
  const sum=nums=>nums.reduce((a,b)=>a+b,0)
  const estimate=q=>{
    const keys=[...new Set(tokenizeSearch(q).map(t=>t[0]))]
    const needed=data.parts.filter(r=>keys.some(k=>r.initials.includes(k)))
    return {q,requests:needed.length,bytes:header+sum(needed.map(p=>sizes.get(p.fileName)))}
  }
  const samples=queries.map(estimate)
  trials.push({kib,header,parts:data.parts.length,total:header+sum([...sizes.values()]),
    largest:Math.max(...sizes.values()),mean_requested_bytes:Math.round(sum(samples.map(s=>s.bytes))/samples.length),
    max_parts:Math.max(...samples.map(s=>s.requests)),examples:examples.map(estimate)})
}
writeFileSync(new URL('./search-parts-plan.json',import.meta.url),JSON.stringify({input:frozen.asset,terms:packed.rows.length,
  query_count:queries.length,script:sha(readFileSync(new URL(import.meta.url))),trials,
  scope:'沿用 250 条查询，按单次无缓存计算 JSON 正文和分组文件总字节，排除模块包装、HTTP 头和压缩。没有计时，不能换算成更快的秒数。'},null,2)+'\n')
for(const {kib,parts,total,mean_requested_bytes,max_parts,examples} of trials)console.log(kib,parts,total,mean_requested_bytes,max_parts,examples.map(x=>x.bytes))
