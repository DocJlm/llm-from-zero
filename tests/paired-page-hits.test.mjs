import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { depths, pairedPageHits } from '../docs/.vitepress/theme/utils/paired-page-hits.mjs'

const read = file => readFileSync(file, 'utf8')
const saved = JSON.parse(read('research/manifests/rag-chunk-order-20261228.json'))
const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
const search = config.themeConfig.search.options._render

test('四列各自枚举可能的共同命中数，净差不变，题目变化数按两题递增', () => {
  assert.equal(saved.rows - saved.dropped_empty, 110)
  assert.deepEqual(depths, saved.same_settings.map(row => row.k))
  for (const [i, bounds] of saved.same_settings.entries()) {
    const m = saved.counts['chunk_mode_recall.csv'].recursive_chunk[i]
    const l = saved.counts['chunksize_recall.csv'].chunk_200[i]
    const feasible = []
    for (let n = 0; n <= 110; n++) {
      const counts = [n, m-n, l-n, 110-m-l+n]
      if (counts.some(c => c < 0)) {
        assert.throws(() => pairedPageHits(bounds.k, n), RangeError)
        continue
      }
      const x = pairedPageHits(bounds.k, n)
      assert.deepEqual([x.both,x.methodOnly,x.lengthOnly,x.neither], counts)
      assert.equal(x.method, m)
      assert.equal(x.length, l)
      assert.equal(x.total, 110)
      assert.equal(x.gap, l-m)
      assert.equal(x.different, x.total - x.both - x.neither)
      assert.deepEqual([x.low, x.high], bounds.both)
      feasible.push(x.different)
    }
    assert.equal(pairedPageHits(bounds.k).both, bounds.both[1])
    assert.deepEqual([Math.min(...feasible),Math.max(...feasible)], bounds.different)
    assert.ok(feasible.every((v,j) => v === feasible[0]-2*j))
  }
  assert.equal(pairedPageHits(3, 70).different, 22)
  for (const bad of [51, 77, 60.5, '70', null, NaN]) assert.throws(() => pairedPageHits(3, bad), RangeError)
  for (const bad of [0, 2, 9, '3', NaN]) assert.throws(() => pairedPageHits(bad), RangeError)
})

test('固定依赖下旧卡多占一个位置的记录和小实验脚本一致', () => {
  const file = 'research/first-edition-review/chunk-order-20261228'
  const report = JSON.parse(read(file+'.json'))
  assert.equal(createHash('sha256').update(readFileSync(file+'.py')).digest('hex'), report.script_sha256)
  assert.equal(report.independent_runs_per_case, 2)
  assert.equal(report.versions.distribution_versions.chromadb, '0.4.14')
  const {alone, named, same, reverse, rebind} = report.cases
  assert.deepEqual(alone[0].top, named[1].top)
  assert.deepEqual(same[1].top, reverse[1].top)
  assert.deepEqual([alone[0], same[1], named[1]].map(r=>[r.count, r.top[0][1], r.page_hit]),
    [[2,6,false],[4,8,true],[2,6,false]])
  assert.deepEqual(rebind.map(r=>r.unique_ids), [2,4,6])
  assert.deepEqual(rebind[2].top.slice(0,2), [['A',8,1],['A',8,1]])
})

test('第 1510 课独立重查与截取同一张榜单的差别可从页号手算', () => {
  const result=JSON.parse(read('research/reading/rag-prefix-20261230.json'))
  assert.equal(result.earlier,createHash('sha256').update(readFileSync('research/manifests/rag-chunk-order-20261228.json')).digest('hex'))
  assert.deepEqual(result.totals,saved.counts['chunk_mode_recall.csv'].recursive_chunk.slice(0,2))
  assert.equal(result.upstreamExecuted,false)
  assert.equal(result.observedIndividualRankings,false)
  assert.equal(result.possible.length,35)
  for(const [lost,row] of result.possible.entries()){
    assert.equal(lost,row.lost)
    assert.equal(row.both+lost,69)
    assert.equal(row.both+row.gained,76)
    assert.equal(row.gained-lost,7)
    assert.equal(row.neither+row.both+lost+row.gained,110)
  }
  const page=read('docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md')
  const steps=[0,0,0,0]
  for(const [i,pageNumber,first,later] of result.example){
    assert.ok(page.includes('甲乙丙'[i-1]+'要找第 '+pageNumber+' 页。** 只取一条得到 '+first[0]+'，重查三条得到 '+later.join('、')+'。'))
    steps[0]+=Number(first.includes(pageNumber))
    steps[1]+=Number(later.includes(pageNumber))
    steps[2]+=Number(later[0]===pageNumber)
    steps[3]+=Number(first.includes(pageNumber)&&!later.includes(pageNumber))
  }
  assert.deepEqual(steps,[1,2,0,1])
  assert.equal(result.rerun.gained,2)
  assert.equal(result.rerun.lost,1)
  assert.equal(result.prefix.gained,2)
  assert.equal(result.prefix.lost,0)
  assert.deepEqual(result.possible[5],{both:64,lost:5,gained:12,neither:29})
  assert.match(page,/留下.*榜单/)
  assert.match(page,/新命中 2 题，丢失 1 题/)
  assert.match(page,/只保住 64 题。要到 76 题，需要新命中 12 题/)
})

test('第 1505、1510 课在站内搜索和正文都能沿锚点来回核对', async () => {
  for (const [name, ids, targets] of [
    ['traceable-index',['chunk-comparison'],['paired-hits','fresh-index']],
    ['retrieval-answer-evaluation',['paired-hits','prefix-or-rerun','fresh-index'],['chunk-comparison']]
  ]) {
    const relativePath = 'zh-cn/course/15-applications/' + name + '.md'
    const src = read('docs/' + relativePath)
    const env = () => ({relativePath, cleanUrls:true})
    for (const html of [await md.renderAsync(src,env()),await search(src,env(),md)]) {
      assert.doesNotMatch(html,/katex-error/)
      for (const id of ids) assert.equal(html.split('id="'+id+'"').length,2,id)
      for (const t of targets) assert.ok(html.includes('#'+t),t)
      if (name.startsWith('retrieval')) {
        for (const t of ['110','76','86','58 题','6 + 16 = 22','Chroma 0.4.14','chunk_mode_recall.csv','chunksize_recall.csv'])
          assert.ok(html.includes(t),t)
      }
    }
  }
})
