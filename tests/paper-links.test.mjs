import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import data from '../docs/.vitepress/theme/data/reader-catalog.data.js'
import { extraPaperLinks } from '../docs/.vitepress/theme/utils/paper-links.mjs'

const file = fileURLToPath(new URL('../docs/.vitepress/theme/data/catalog.json', import.meta.url))
const papers = JSON.parse(readFileSync(file)).filter(p => p.kind === 'paper')
const link = (primary, ...urls) => extraPaperLinks({
  id:'trial', kind:'paper', originalUrl:primary, sources:urls.map(url=>({url}))
})

test('Full text candidates require the exact cited arXiv identifier and version', () => {
  const p = 'https://arxiv.org/abs/2507.13264v1'
  const html = p.replace('/abs/','/html/')
  const pdf = p.replace('/abs/','/pdf/')
  assert.deepEqual(link(p,html,pdf).map(v=>v.url), [html,pdf])
  assert.deepEqual(link(p,html+'0',pdf.replace('v1','v2'),pdf.replace('v1',''),pdf+'?rev=1'), [])
  assert.deepEqual(link(p.replace('v1',''),html,pdf), [])
})

test('A journal copy or paired reading must be a unique, usable source of this article', () => {
  const row = { id:'trial',kind:'paper',originalUrl:'https://example.org/paper' }
  const trial = (url,directoryLabel) => extraPaperLinks({...row,sources:[{url,directoryLabel}]})
  const ok='https://example.org/scan.pdf'
  assert.deepEqual(trial(ok,'Full paper'),[{url:ok,label:'Full paper'}])
  for (const [url,label] of [[row.originalUrl,'copy'],[ok,' '],[ok,false],['file:///scan.pdf','PDF']]) {
    assert.throws(()=>trial(url,label),/Invalid extra/)
  }
})

test('Every extra original comes from the cited sources and remains in the compact reader catalog', async () => {
  const all=await data.load([file])
  const index=new Map(all.map(item=>[item.id,item]))
  let count=0
  for(const p of papers){
    const companion=extraPaperLinks(p)
    const compact=index.get(p.id)
    assert.deepEqual(compact.otherReadings||[],companion)
    assert.equal(compact.originalUrl,p.originalUrl)
    assert.equal(compact.originalTitle,p.originalTitle)
    assert.ok(!('sources' in compact))
    for(const item of companion){
      count++
      assert.notEqual(item.url,p.originalUrl)
      assert.ok(p.sources.some(s=>s.url===item.url))
    }
  }
  assert.equal(count,32)
  assert.equal(all.filter(r=>r.otherReadings).length,32)
  assert.equal(index.get('paper-eliza').originalUrl,'https://doi.org/10.1145/365153.365168')
  assert.ok(index.get('paper-eliza').otherReadings[0].url.endsWith('/weizenbaum.eliza.1966.pdf'))
  assert.equal(index.get('paper-flash-task-time').originalTitle,'Kimi K3.2 Flash：我们第一个 Flash 模型')
  assert.equal(index.get('paper-flash-task-time').otherReadings[0].url,'https://api-docs.deepseek.com/news/news261214/')
})

test('Seedance chapters open the report edition each chapter teaches', async()=>{
  const index=new Map((await data.load([file])).map(p=>[p.id,p]))
  for(const [id,title,version] of [
    ['paper-seedance','Seedance 1.0','2506.09113v2'],
    ['paper-seedance-audio-video','Seedance 1.5 pro','2512.13507v3'],
    ['paper-seedance-evaluation','Seedance 2.0','2604.14148v1']
  ]){
    const compact=index.get(id)
    assert.equal(compact.originalTitle.split(':')[0],title)
    assert.equal(compact.originalUrl,'https://arxiv.org/abs/'+version)
    assert.ok(papers.find(row=>row.id===id).sources.some(s=>s.url===compact.originalUrl))
  }
})
