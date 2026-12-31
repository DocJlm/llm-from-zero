import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'

const read = file => readFileSync(new URL('../'+file, import.meta.url),'utf8')
const prefix = 'zh-cn/course/02-computer-python/'
const evidence = JSON.parse(read('research/first-edition-review/part02-goals-20261229-cases.json'))

test('every new Part II answer is visible in the regular and search renderers', async()=>{
  const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  for(const [name,id,phrase] of [
    ['files-paths-terminal','two-notes','第一次应该只显示'],
    ['python-install-environments','script-or-cwd','read_here.py'],
    ['variables-branches-loops','retry-score','第三次也填'],
    ['text-files-and-json','check-copy','检查程序只读它'],
    ['exceptions-and-debugging','first-log-setting','先设置 WARNING 筛选命中 0 条'],
    ['notebooks-and-scripts','log-in-kernel','刚才装好的处理器仍在'],
    ['command-line-and-config','audit-directory','筛选后只统计小林的两行'],
    ['command-line-and-config','exit-code','依次应该得到']
  ]) {
    const relativePath=prefix+name+'.md'
    const env=()=>({relativePath,cleanUrls:true})
    const raw=read('docs/'+relativePath)
    for(const html of [await md.renderAsync(raw,env()),await config.themeConfig.search.options._render(raw,env(),md)]) {
      assert.equal(html.split('id="'+id+'"').length,2,name)
      assert(html.includes(phrase),name)
    }
  }
})

test('both downloads carry the audit tests named in the lesson and the same input contract',()=>{
  const lab=read('docs/zh-cn/labs/practice-audit.md')
  const names=[...read('labs/04-practice-audit/test_audit.py').matchAll(/^    def (test_\w+)\(/gm)].map(x=>x[1]).sort()
  assert.equal(names.length,12)
  assert(lab.includes('Ran '+names.length+' tests'))
  for(const id of names.filter(x=>x.includes('one_short')||x.includes('decimal_target'))) assert(lab.includes(id))
  const manifest=read('docs/public/labs/archive-checksums.txt')
  for(const data of Object.values(evidence.packages)){
    assert.deepEqual([...data.tests].sort(), names)
    assert(manifest.includes(data.sha256))
  }
  assert.equal(evidence.commands.length,2)
  for(const run of evidence.commands){
    assert.deepEqual(run.exitCodes,[2,1,0])
    assert.equal(run.selected.met_count,1)
    assert.equal(run.met_at_eight,2)
    assert.equal(run.zero.met_count,4)
    assert.equal(run.zero.accuracy,28/40)
  }
})

test('score entry can accept zero even on the final attempt and never asks a fourth question',()=>{
  assert.equal(evidence.retries.length,7)
  for(const [inputs,attempts,value] of evidence.retries){
    const first=inputs.findIndex(x=>/^\d+$/.test(x)&&Number(x)<=10)
    assert.equal(attempts,first<0?3:first+1)
    assert.equal(value,first<0?null:Number(inputs[first]))
  }
  assert(evidence.retries.some(([,n,x])=>n===3&&x===0))
  assert(evidence.retries.some(([,n,x])=>n===3&&x===null))
})
