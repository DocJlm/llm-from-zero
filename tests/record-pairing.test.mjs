import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { pairing } from '../docs/.vitepress/theme/utils/record-pairing.mjs'

const read = file => readFileSync(new URL('../'+file,import.meta.url),'utf8')
const cases = JSON.parse(read('research/first-edition-review/part03-goals-20261229-examples.json')).basic.pairing

test('six ways to line up records agree with the executed NumPy examples',()=>{
  assert.equal(new Set(cases.map(c=>[c.swap,c.mode].join())).size,6)
  for(const {swap,mode,differences,sumSquares} of cases){
    const {columns,rows,squares,total,mismatch,shape}=pairing(swap,mode)
    const selected=rows.flatMap(row=>row.cells.filter(x=>x.selected))
    assert.deepEqual(columns.map(x=>x.value),swap?[6,8,4]:[8,6,4])
    assert.deepEqual(selected.map(x=>x.difference),differences.flat())
    assert.deepEqual(squares,differences.flat().map(x=>x**2))
    assert.equal(total,sumSquares)
    assert.equal(shape,mode==='broadcast'?'(3, 3)':'(3,)')
    assert.equal(mismatch,mode==='broadcast'?6:swap&&mode==='position'?2:0)
    for(const row of rows) row.cells.forEach((cell,j)=>{
      assert.equal(cell.same,row.name===columns[j].name)
      if(mode==='id')assert.equal(cell.selected,cell.same)
    })
  }
})

test('an unchanged sum and the right number of pairs can hide a permutation',()=>{
  for(const swap of [false,true]){
    const {rows,total}=pairing(swap,'position')
    assert.equal(rows.reduce((s,row)=>s+row.cells.find(x=>x.selected).difference,0),-2)
    assert.equal(total,swap?10:2)
    assert.equal(pairing(swap,'id').total,2)
  }
  assert.throws(()=>pairing('false','position'),RangeError)
  assert.throws(()=>pairing(false,'row'),RangeError)
})

test('Part III targets are unique in both article and local search renderers',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  const catalog=JSON.parse(read('docs/.vitepress/theme/data/catalog.json'))
  const pages={
    202:['检查-现在到底在用谁'],301:['row-order'],302:['match-by-id'],
    303:['one-projection'],304:['choose-group'],305:['均值一样-波动可以完全不同','predict-next-card'],
    306:['labels-in-order'],307:['unchanged-prediction'],308:['two-predictions'],
    309:['wrong-pairs','constant-input'],310:['identical-features'],311:['reopen-prediction'],
    312:[],313:['cancelled-bins'],314:['waiting-clock']
  }
  for(const [key,ids] of Object.entries(pages)){
    const slug=catalog.find(x=>x.kind==='course'&&x.order===Number(key)).slug
    const relativePath='zh-cn/'+slug+'.md'
    const env=()=>({relativePath,cleanUrls:true})
    const raw=read('docs/'+relativePath)
    for(const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]){
      for(const id of ids)assert.equal(html.split('id="'+id+'"').length,2,key+' '+id)
      if(key==='312')assert(html.includes('同样有两份文档跨组'),key)
      assert(!html.includes('katex-error'),key)
    }
  }
})
