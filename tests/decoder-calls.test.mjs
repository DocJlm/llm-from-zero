import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createHash } from 'node:crypto'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const read = name => readFileSync(new URL('../'+name,import.meta.url),'utf8').replaceAll('\r\n','\n')
const evidence = JSON.parse(read('research/first-edition-review/decoder-calls-20261229.json'))

test('Lab28 keeps the eight-wide hidden axis until projection on the seven-item vocabulary', () => {
  assert.deepEqual(evidence.lab28.filter(([k])=>k.endsWith('.ffn')).map(([,v])=>v),[[2,4,8],[2,4,8]])
  assert.deepEqual(evidence.lab28.at(-1),['head',[2,4,7]])
  const [,pop,sample] = evidence.lesson.layerNorm
  assert.equal(pop, (2/3/(2/3+1e-5)).toFixed(6))
  assert.equal(sample,(1/(2/3+1e-5)).toFixed(6))
})

test('one mask and two fresh masks have different distributions but the same mean', () => {
  const { once,twice,same_mask: repeated } = evidence.exact
  assert.deepEqual(once.counts, {5:10,95:90})
  assert.deepEqual(twice.counts,{5:19,105:81})
  assert.equal(once.mean,twice.mean)
  assert.notEqual(twice.mean,repeated.mean)
  assert.equal(evidence.lesson.evaluation,'86.0')
})

test('605 and 606 keep their reciprocal examples and maths in both rendering paths', async () => {
  const md = await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  for (const [slug,id,other,needle] of [
    ['residual-normalization-ffn','variance-divisor','count-dropout-calls','两个检查各把同一份平方和除以几'],
    ['decoder-block','count-dropout-calls','variance-divisor','同一个模块可以被调用两次']
  ]) {
    const relativePath='zh-cn/course/06-transformer/'+slug+'.md'
    const input=read('docs/'+relativePath)
    const codes=[...input.matchAll(/^```python\n([\s\S]*?)^```/gm)].map(m=>m[1])
    const examples = id==='variance-divisor'?codes:[codes.at(-1)]
    const hashes = examples.map(s=>createHash('sha256').update(s).digest('hex'))
    assert.deepEqual(hashes,id==='variance-divisor'?evidence.lesson.snippets.slice(0,2):evidence.lesson.snippets.slice(2))
    const env=()=>({relativePath,cleanUrls:true})
    for (const html of [await md.renderAsync(input,env()),await config.themeConfig.search.options._render(input,env(),md)]) {
      assert.equal(html.split('id="'+id+'"').length,2)
      assert(html.includes('#'+other) && html.includes(needle))
      assert(html.includes('katex-html') && !html.includes('katex-error'))
    }
  }
})
