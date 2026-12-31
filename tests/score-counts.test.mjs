import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { compatibleCounts, scoreCounts, showScore } from '../docs/.vitepress/theme/utils/score-counts.mjs'

const read = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8')
const record = JSON.parse(read('research/manifests/task-variants-20261231.json'))

test('1112 百分数反查与逐个尝试所有整数答对数一致', () => {
  const all = []
  let checked = 0
  for (let n = 1; n <= 1319; n++) {
    const rows = scoreCounts(n)
    assert.deepEqual(rows.map(v => v.target), [6338, 6937])
    for (const { target, match, near } of rows) {
      const expected = []
      for (let k = 0; k <= n; k++) {
        if (n * (2 * target - 1) <= 20000 * k && 20000 * k < n * (2 * target + 1)) expected.push(k)
        checked++
      }
      assert.deepEqual(expected, match === null ? [] : [match])
      assert.equal(near.length, 2)
      assert.equal(near[0].count + 1, near[1].count)
      assert.ok(near[0].count * 10000 <= target * n && target * n <= near[1].count * 10000)
      for (const { count, points } of near) {
        assert.ok(n * (2 * points - 1) <= 20000 * count && 20000 * count < n * (2 * points + 1))
      }
    }
    if (rows.every(r => r.match !== null)) all.push([n, ...rows.map(r => r.match)])
  }
  assert.equal(checked, 1319 * 1322)
  assert.deepEqual(all, record.denominators)
  assert.deepEqual(compatibleCounts(), all.map(r => r[0]))
  assert.equal(all.length, 9)
  assert.deepEqual(all[0], [284, 180, 197])
  assert.deepEqual(all.at(-1), [1319, 836, 915])
})

test('1112 题数边界、两个相邻成绩、恰好在舍入边界的比例', () => {
  for (const n of [0, '256', 1320, 0.1, -2, NaN, Infinity]) assert.throws(() => scoreCounts(n), RangeError)
  for (const x of [-1, 10001, 13.1, NaN]) assert.throws(() => showScore(x), RangeError)
  assert.deepEqual([0, 1, 10000].map(showScore), ['0.00%', '0.01%', '100.00%'])
  assert.deepEqual(scoreCounts(256).map(row => row.near.map(x => showScore(x.points))),
    [['63.28%', '63.67%'], ['69.14%', '69.53%']])
  assert.equal(scoreCounts(32)[0].near[1].points, 6563)
  assert.equal(scoreCounts(71).filter(r => r.match !== null).length, 1)
})

test('1112 分母练习保留在正文与搜索中，连到实际存在的 1106 小节', async () => {
  assert.deepEqual(record.trials.map(r => [r.fileRows, r.cap, r.scored, r.correct]), [
    [4,2,4,2], [4,3,4,2], [2,2,2,2], [4,2,4,2], [4,2,3,2], [257,256,257,2]
  ])
  const prefix = 'zh-cn/course/11-reinforcement/'
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const render = async (name, search) => {
    const relativePath = prefix + name + '.md'
    const src = read('docs/' + relativePath)
    const env = { relativePath, cleanUrls: true }
    return search ? config.themeConfig.search.options._render(src, env, md) : md.renderAsync(src, env)
  }
  for (const search of [false, true]) {
    const html = await render('evaluating-reasoning-training', search)
    const other = await render('group-relative-objectives', search)
    const [, anchor] = html.match(/group-relative-objectives#([^"]+)"/)
    assert.ok(other.includes('id="' + anchor + '"'))
    assert.equal(html.split('id="score-counts"').length, 2)
    for (const text of ['63.375%', '63.385%', '从 50% 到 100%', '重新打开文件', '836 和 915 题'])
      assert.ok(html.includes(text),text)
    assert.ok(!html.includes('katex-error'))
  }
})
