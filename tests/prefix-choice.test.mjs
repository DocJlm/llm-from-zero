import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { candidates, comparePrefixes } from '../docs/.vitepress/theme/utils/prefix-choice.mjs'

const read = file => readFileSync(new URL('../'+file, import.meta.url), 'utf8')
const folder = 'zh-cn/course/01-understanding-models/'

test('102 the four ranges match the expanded vocabulary and the 100 tickets in the printed table', () => {
  const lesson = read('docs/'+folder+'text-and-next-token.md')
  assert.deepEqual(candidates.map(c => [c.id, c.text, c.count, c.start, c.end]), [
    [4,'Python',55,1,55], [5,'数学',30,56,85], [8,'英语',10,86,95], [6,'。',5,96,100]
  ])
  for (const c of candidates) {
    assert(lesson.includes('| '+c.text+' | '+c.count+'% | '+c.start+' 到 '+c.end+' |'))
    assert(lesson.includes(c.id === 8 ? '“英语”（编号 8）' : '| '+c.id+' | '+c.text+' |'))
  }
  assert(lesson.includes('“的”（编号 9）'))
  assert(lesson.includes('| 7 | `<结束>` |'))
})

test('102 switching the reference, draw and greedy rule independently covers 400 states', () => {
  for (const target of [4,5]) for (const method of ['ticket','greedy']) {
    const counts = new Map()
    for (let n=1; n<=100; n++) {
      const state = comparePrefixes(target, method, n)
      const id = method==='greedy' || n<=55 ? 4 : n<=85 ? 5 : n<=95 ? 8 : 6
      assert.equal(state.target.id, target)
      assert.equal(state.chosen.id, id)
      assert.equal(state.same, target===id)
      counts.set(id, 1+(counts.get(id)??0))
    }
    assert.deepEqual([...counts],method==='greedy' ? [[4,100]] : [[4,55],[5,30],[8,10],[6,5]])
  }
  for (const n of [0,101,5.5,NaN,'2',null]) assert.throws(()=>comparePrefixes(4,'ticket',n), RangeError)
  assert.throws(()=>comparePrefixes(6,'ticket',1), RangeError)
  assert.throws(()=>comparePrefixes(4,'unknown',1), RangeError)
})

test('108 the stated increase is per scored token in one fixed sentence', () => {
  const log = JSON.parse(read('docs/public/data/pythia-checkpoint-observer.json'))
  const text = read('docs/'+folder+'choose-learning-route.md')
  assert.deepEqual(log.checkpoints.map(c => c.step),[0,3000,143000])
  const rows = log.checkpoints.map(c => c.examples.find(s => s.id==='zh-file'))
  for (const x of rows) {
    assert.equal(x.scored_tokens,16)
    assert.deepEqual(x.input_token_ids,rows[0].input_token_ids)
    assert.equal(x.nll_sum/16,x.mean_nll)
  }
  assert(rows[1].mean_nll < rows[2].mean_nll)
  assert(text.includes('从约 '+rows[1].mean_nll.toFixed(4)+' 升到 '+rows[2].mean_nll.toFixed(4)))
})

test('opening chapter checks and worked solutions are readable in the book and local search', async () => {
  const md = await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  for (const [slug,anchor,answer] of [
    ['model-parameters-training','third-box','加法程序'],
    ['text-and-next-token','prefix-choice','改用第二句原文'],
    ['prompt-retrieval-finetuning','handbook-plan','故意留一份旧通知'],
    ['model-and-product','tool-return','拒绝原因'],
    ['model-size-and-openness','expert-counts','两千万字节'],
    ['evidence-and-evaluation','count-mistakes','误报普通反馈'],
    ['choose-learning-route','choose-start','4.2429']
  ]) {
    const relativePath=folder+slug+'.md'
    const env = () => ({relativePath,cleanUrls:true})
    const raw=read('docs/'+relativePath)
    for (const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]) {
      assert.equal(html.split('id="'+anchor+'"').length,2,slug)
      assert(html.includes(answer) && !html.includes('katex-error'),slug)
      if (slug==='model-parameters-training') assert(html.includes('#tool-return'))
    }
  }
})
