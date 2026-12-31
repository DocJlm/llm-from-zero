import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {resolve} from 'node:path'
import {createMarkdownRenderer} from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const file = name => readFileSync(new URL('../'+name,import.meta.url))
const data = JSON.parse(file('docs/.vitepress/theme/data/position-rows.json'))
const hash = name => createHash('sha256').update(file(name)).digest('hex')
const evidence = JSON.parse(file('research/manifests/notebook-pairs-20261231.json'))
const first = 'zh-cn/course/05-text-language/next-token-objective'
const second = 'zh-cn/course/06-transformer/decoder-block'

test('Two strides, eight targets, and a second window that needs another token',()=>{
  const pair=evidence.pairs.find(p=>p.name.endsWith('/dataloader.ipynb'))
  assert.deepEqual(pair.setup.map(v=>[v.stride,v.shuffle,v.parameters]),[[4,true,262144],[5,false,1024]])
  for (const n of [9,10]) for (const stride of [4,5]) {
    const tokens=Array.from({length:n},(_,i)=>i)
    const rows=[]
    for(let i=0;i<n;i+=stride){
      const chunk=tokens.slice(i,i+5)
      if(chunk.length===5)rows.push(chunk.slice(1))
    }
    const row=evidence.examples[n][stride]
    assert.deepEqual(row.targets,rows)
    assert.equal(row.batches,Math.floor(rows.length/2))
    if(n===10)assert.deepEqual(tokens.slice(1).filter(id=>!rows.flat().includes(id)),[stride===4?9:5])
  }
})

test('Lab28 position-table comparison preserves the prefix and accounts for all 32 extra weights',()=>{
  assert.equal(hash('labs/28-transformer-block/decoder.py'),data.decoder)
  assert.equal(hash('research/first-edition-review/position-rows-20261231.py'),data.driver)
  assert.deepEqual(data.capacities,[4,8])
  assert.deepEqual(data.parameters,data.capacities.map(n=>1744+56+n*8+16+56))
  assert.deepEqual(data.columns,['before','gradient','plain','decayed'])
  assert.deepEqual(data.samples.map(t=>t.length),[1,2,3,4])
  assert.deepEqual([data.batch,data.width,data.rate,data.decay],[2,8,1/8,1/4])
  for(const {length,rows,shape} of data.samples){
    assert.deepEqual(shape,[2,length,7])
    assert.equal(rows.length,8)
    for(const [i,[w,g,plain,decayed]] of rows.entries()){
      assert.equal(g===0,i>=length)
      const step=data.rate*g/(Math.abs(g)+1e-8)
      assert.ok(Math.abs(w-step-plain)<1e-14)
      assert.ok(Math.abs(w*(1-data.rate*data.decay)-step-decayed)<1e-14)
      assert.equal(w,data.samples[0].rows[i][0])
    }
    assert.deepEqual(rows[6],[8,0,8,7.75])
  }
})

test('504 and 606 retain their paired questions in normal and search rendering',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  for(const [slug,id,to,term] of [
    [first,'window-holes',second+'#unused-position-rows','剩下的第一条也交不出去'],
    [second,'unused-position-rows',first+'#window-holes','第 6 号行的梯度是 0']
  ]){
    const relativePath=slug+'.md'
    const body=file('docs/'+relativePath).toString('utf8')
    const env=()=>({relativePath,path:resolve('docs',relativePath),cleanUrls:true})
    for(const html of [await md.renderAsync(body,env()),await config.themeConfig.search.options._render(body,env(),md)]){
      assert.equal(html.split('id="'+id+'"').length,2)
      assert.ok(html.includes(to.split('#')[1])&&html.includes(term))
      assert.ok(html.includes('katex-html')&&!html.includes('katex-error'))
    }
  }
})
