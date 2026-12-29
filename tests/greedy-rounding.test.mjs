import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createMarkdownRenderer } from 'vitepress'
import { resolve } from 'node:path'
import config from '../docs/.vitepress/config.mjs'
import { greedyDecision } from '../docs/.vitepress/theme/utils/greedy-rounding.mjs'
import { filterProbabilities, selectInterval } from '../docs/.vitepress/theme/utils/sampling.mjs'

const read = file => readFileSync(new URL('../'+file, import.meta.url),'utf8')
const evidence = JSON.parse(read('research/first-edition-review/greedy-rounding-20261229.json'))

test('505 saved probability ties agree with the seven-ID CPU rows for either winner and exact ties', () => {
  const combinations = new Set()
  let extraTies = 0, flips = 0
  for (const expected of evidence.rows) {
    const { higher, temperature, bits, reference, ...result } = expected
    combinations.add(JSON.stringify([higher,temperature,bits]))
    const { reference: computed, ...actual } = greedyDecision(higher,temperature,bits)
    assert.deepEqual(actual,result)
    assert(computed.every((p,i) => Math.abs(p-reference[i]) < 1e-15))
    if (actual.kept.length === 2 && higher !== null) extraTies++
    if (actual.savedID !== actual.scoreID) flips++
  }
  assert.equal(combinations.size,12)
  assert.equal(extraTies,2)
  assert.equal(flips,1)
  assert.equal(greedyDecision(6,1,16).saved.reduce((a,b) => a+b),.999755859375)
  for (const args of [[false,1,16],[0,4,16],[6,2,16],[1,4,8],[6,4,'16']])
    assert.throws(()=>greedyDecision(...args),RangeError)
})

test('every draw on the existing 505 slider stays in its displayed half-open interval', () => {
  let count = 0
  for (const t of [.5,1,2]) for (const k of [0,1,2,3,4]) for (const p of [1,.9,.75,.6,.5]) {
    const v = filterProbabilities([.5,.25,.15,.1],t,k,p).final
    for(let step=0;step<100;step++) {
      const draw = step/100, id = selectInterval(v,draw)
      const left = v.slice(0,id).reduce((a,b)=>a+b,0)
      assert(draw >= Number(left.toFixed(4)) && draw < Number((left+v[id]).toFixed(4)))
      count++
    }
  }
  assert.equal(count,7500)
})

test('505 and 1408 retain the worked example, reciprocal anchors and formulae in the search renderer', async () => {
  const md = await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  const samples = [
    ['05-text-language/sampling','greedy-rounding','比较存下来的数','calibration-rounding'],
    ['14-evaluation-reliability/calibrating-confidence','calibration-rounding','下游读到的两个值','greedy-rounding']
  ]
  for(const [path,anchor,phrase,destination] of samples) {
    const relativePath = 'zh-cn/course/'+path+'.md'
    const page = read('docs/'+relativePath)
    const env = () => ({relativePath,cleanUrls:true})
    for(const html of [await md.renderAsync(page,env()),await config.themeConfig.search.options._render(page,env(),md)]) {
      assert.equal(html.split('id="'+anchor+'"').length,2)
      assert(html.includes(phrase) && html.includes('#'+destination))
      assert(html.includes('katex-html') && !html.includes('katex-error'))
    }
  }
})
