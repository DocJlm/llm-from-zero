import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { windowScores } from '../docs/.vitepress/theme/utils/window-scores.mjs'

const read = file => readFileSync(new URL('../'+file,import.meta.url),'utf8')
const prefix = 'research/first-edition-review/part05-goals-20261229-'
const evidence = JSON.parse(read(prefix+'examples.json'))
const pack = JSON.parse(read(prefix+'labs.json'))
const catalog = JSON.parse(read('docs/.vitepress/theme/data/catalog.json'))
const close = (a,b) => assert(Math.abs(a-b)<1e-12, a+' vs '+b)
const path = n=>'zh-cn/'+catalog.find(x=>x.kind==='course'&&x.order===n).slug+'.md'

test('each step size assigns each new target to its first window, including both omissions',()=>{
  const refs=evidence.scoring.scenarios
  assert.deepEqual(refs.map(r=>r.stride),[1,2,3,4])
  for(const ref of refs){
    const actual=windowScores(ref.stride)
    assert.deepEqual(actual.missing,ref.missing_text_positions)
    assert.equal(actual.scored,ref.stats.valid_tokens)
    assert.equal(actual.rows.length,8)
    close(actual.total,ref.stats.nll_sum)
    close(actual.mean,ref.stats.mean_nll)
    close(actual.ppl,ref.stats.perplexity)
    assert.equal(actual.bytes,22)
    if(ref.stride===4)assert.equal(actual.bpb,null)
    else close(actual.bpb,ref.stats.bits_per_byte)
    for(const row of actual.rows){
      const window=ref.windows.find(w=>w.begin<=row.pos&&row.pos<w.end)
      const target=ref.rows.find(r=>r.position===row.pos)
      assert.equal(row.start,window.begin)
      assert.equal(row.end,window.end)
      assert.equal(row.target,ref.sequence[row.pos])
      if(target){
        assert.deepEqual(row.context,target.context.map(t=>t==='<BOS>'?'BOS':t))
        close(row.nll,target.nll)
        close(row.p,Math.exp(-target.nll))
      }else{
        assert.deepEqual(row.context,[])
        assert.equal(row.p,null)
        assert.equal(row.nll,null)
      }
    }
  }
})

test('identical PPL can conceal a different history, and omitted targets can supply context',()=>{
  const a=windowScores(2),b=windowScores(3),c=windowScores(4)
  assert.equal(a.ppl,b.ppl)
  assert.deepEqual(a.rows[3].context,['学','AI'])
  assert.deepEqual(b.rows[3].context,['AI'])
  assert.deepEqual(c.missing,[4,8])
  assert.deepEqual(c.rows[4].context,['。'])
  assert.equal(c.rows[4].p,.03)
  close(evidence.scoring.filtered[0],.03)
  assert.equal(evidence.scoring.filtered[1],0)
  for(const bad of [-1,0,1.5,5,'1',true,NaN])assert.throws(()=>windowScores(bad),RangeError)
})

test('all six chapters retain worked examples and jump targets in normal and search rendering',async()=>{
  const md=await createMarkdownRenderer(resolve('docs'),config.markdown,config.base)
  const expected=[
    [501,'normalization-boundary','拼接得到的码点序列'],
    [502,'split-merge','只数长度和检查往返'],
    [503,'copy-update','它们才分别走到 1.7 和 1.8'],
    [504,'verify-step','input_bos_gradient'],
    [505,'after-period','0.072436'],
    [506,'before-filter','0.03'],
    [506,'score-windows','漏计的句号还能用来预测']
  ]
  for(const [n,id,phrase] of expected){
    const relativePath=path(n)
    const raw=read('docs/'+relativePath)
    const env=()=>({relativePath,cleanUrls:true})
    const article=await md.renderAsync(raw,env())
    const search=await config.themeConfig.search.options._render(raw,env(),md)
    for(const html of [article,search]){
      assert.equal(html.split('id="'+id+'"').length,2,id)
      assert(html.includes(phrase),phrase)
      assert(!html.includes('katex-error'),id)
    }
    if(n!==501)assert(article.includes('下载 '+pack.bytes+' 字节，解压后 '+pack.members+' 个文件'),id)
    assert(!search.includes('zip-space'),id)
  }
})

test('the loss and BOS row in 504 come from the reader verification command',()=>{
  const page=read('docs/'+path(504))
  const r=pack.starter.recomputed
  assert.equal(r.input_bos_count,3)
  for(const n of [r.loss_before,r.loss_after,...r.input_bos_gradient]){
    assert(page.includes(n.toFixed(6)),String(n))
  }
  const cmd=pack.starter.commands.find(s=>s.includes('verify_step.py'))
  for(const target of [page,read('labs/21-language-objectives/README.md')])assert(target.includes(cmd))
})
