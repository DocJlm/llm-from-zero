// Recheck the seven edits in the author tree without expanding another download archive.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createMarkdownRenderer } from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import { renderForSearch } from '../../docs/.vitepress/search-markdown.mjs'

const self=fileURLToPath(import.meta.url)
const root=resolve('docs')
const source='b3be711c3a2be9f7feb7880771914dba13cdc197'
const sha=raw=>createHash('sha256').update(raw).digest('hex')
const md=await createMarkdownRenderer(root,config.markdown,config.base)
const pages={
  'papers/mistral-general':['topk_group=1','四个概率','路由缩放因子为 1'],
  'labs/label-window':['3520','83.33%','两次空答案'],
  'labs/revision-ledger':['2670','22887','4053'],
  'labs/codec-packing':['sample_frames','默认文件名相同'],
  'papers/voxtral-tts':['3.386','4.994','1.608'],
  'papers/phi-speech-inputs':['480399','480400','第 376 个位置'],
  'labs/graph-paths':['合唱团也搬到松木教室','先核对证据']
}
const preview=process.argv[2]==='--preview'
const overrides=preview?JSON.parse(readFileSync(0,'utf8')):{}
const files={}
const anchors=html=>[...html.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
const allLinks=[]
const catalog=new Set(JSON.parse(readFileSync(join(root,'.vitepress/theme/data/catalog.json'))).map(v=>v.link))
for(const [slug,fragments] of Object.entries(pages)){
  const relativePath='zh-cn/'+slug+'.md', path=join(root,relativePath)
  const env={relativePath,path,cleanUrls:true}
  const key='docs/'+relativePath
  const before=execFileSync('git',['show',source+':'+key],{encoding:'utf8'})
  const after=preview?overrides[key]:readFileSync(path,'utf8')
  assert.notEqual(before,after)
  assert.equal(before.split('\n---\n')[0],after.split('\n---\n')[0])
  const prior=await md.renderAsync(before,{...env})
  const html=await md.renderAsync(after,{...env})
  const search=await renderForSearch(after,{...env},md)
  for(const input of [html,search]){
    assert.ok(!input.includes('katex-error'))
    for(const q of fragments)assert.ok(input.includes(q),slug+' '+q)
  }
  const original=anchors(prior)
  const changed=anchors(html)
  assert.ok(original.length>=2)
  assert.equal(changed.length,new Set(changed).size)
  assert.deepEqual(changed.filter(h=>h!=='audio-boundary'),original)
  assert.deepEqual(anchors(search),changed)
  assert.equal(changed.includes('audio-boundary'),slug==='papers/phi-speech-inputs')
  const links=[...after.matchAll(/\]\((\/zh-cn\/[^)]+)\)/g)].map(m=>m[1])
  for(const link of links)assert.ok(catalog.has(link.split('#')[0]),link)
  allLinks.push(...links)
  const count=s=>s.split('class="check-question"').length-1
  assert.equal(count(after),count(before))
  files[key]={before:sha(before),source:sha(after),html:sha(html),search:sha(search),headings:changed.length,
    anchors:sha(JSON.stringify(changed)),links:links.length,questions:count(after)}
}
const result={program:sha(readFileSync(self)),source,files,links:allLinks.length,scope:'markdown and search render only'}
const receipt=self.replace(/\.mjs$/,'.json')
if(!preview){
  if(process.argv[2]==='--write') writeFileSync(receipt,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
  else assert.deepEqual(result,JSON.parse(readFileSync(receipt)))
}
console.log(Object.keys(files).length,allLinks.length,sha(JSON.stringify(result)))
