import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import reader from '../docs/.vitepress/theme/data/reader-catalog.data.js'
import { groupedEntries, jointEntries } from '../docs/.vitepress/theme/utils/attention-entries.mjs'

const read = path => readFileSync(path, 'utf8')
const models = JSON.parse(read('research/manifests/family-december-20261228.json')).models
const catalog = JSON.parse(read('docs/.vitepress/theme/data/catalog.json'))
const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
const search = config.themeConfig.search.options._render

test('家族目录保留版本字段供检索，其他目录不增加此字段', async () => {
  const entries = await reader.load(['docs/.vitepress/theme/data/catalog.json'])
  assert.deepEqual(entries.filter(e => e.kind === 'model').map(e => e.versions),
    catalog.filter(e => e.kind === 'model').map(e => e.versions))
  assert.ok(entries.every(e => e.kind === 'model' || !('versions' in e)))
})

test('两遍有一处重叠，指数分数共用分母', () => {
  for (const [k, answer] of [[1, 8], [2, 50/6], [4, 8.75], [8, 110/12]]) {
    const { rows, output } = jointEntries(k)
    assert.equal(output, answer)
    assert.deepEqual(rows.filter(r => r.position === 4).map(r => r.value), [6, 10])
    assert.ok(Math.abs(rows.reduce((s, r) => s + r.share, 0) - 1) < 1e-12)
    assert.ok(Math.abs(rows.reduce((s, r) => s + r.value * r.share, 0) - answer) < 1e-12)
  }
  assert.throws(() => jointEntries(3), RangeError)
  for (const key of ['glm', 'gb', 'gf']) {
    const {loop, gates, main_indexers} = models[key].sample
    const [front, region, passes, tail, window, layers] = loop
    assert.equal(front + region + tail, layers)
    assert.equal(front + region * passes + tail, 106)
    assert.equal(window, 128)
    assert.equal(main_indexers.length, 21)
    assert.equal(Object.values(gates).reduce((s, t) => s + t[2], 0), 2 * 12290)
  }
})

test('每开一组留足四个位置，前面最多取 511 组', () => {
  for (let n = 1; n <= 4097; n++) {
    const {current, used, empty, skipped} = groupedEntries(n)
    assert.equal(current, n % 4 || 4)
    assert.equal(used, Math.min(n, 2044 + current))
    assert.equal(used + skipped, n)
    assert.equal(used + empty, 2048)
  }
  for (const n of [0, -1, 0.5, NaN]) assert.throws(() => groupedEntries(n), RangeError)
  for (const key of ['hy', 'hq']) {
    const {sparse, draft, table_bytes, tables} = models[key].sample
    assert.deepEqual(sparse, [0, 1, 5, 9, 13, 17, 21, 25, 29, 33, 37, 41])
    assert.deepEqual(draft, [0, 1, 2, 3, 4])
    assert.equal(table_bytes, 126721231872)
    assert.equal(Object.values(tables).reduce((s, t) => s + t[1][0] * 96 * 2, 0), table_bytes)
  }
  assert.equal((models.hq.sample.table_bytes / models.hq.files_bytes * 100).toFixed(1), '58.8')
})

test('查询投影的主体、附表、文件头和助手分开核算', () => {
  for (const [k, expected] of [['mg',54525952],['mi',14057472],['mn',15335428]]) {
    const m = models[k]
    assert.equal(Object.values(m.sample.q_proj).reduce((s, t) => s + t[2], 0), expected)
    assert.equal(Object.values(m.headers).reduce((s, h) => s + h.header_bytes, m.payload_bytes), m.files_bytes)
    assert.equal(m.index_total_size, k === 'mn' ? m.files_bytes : m.payload_bytes)
    const c = m.sample
    const stride = 2 * c.head_dim * c.kv_heads * 2
    assert.equal(c.attention.full_attention * c.max_positions * stride, 13 * 2 ** 30)
    assert.equal(c.attention.sliding_attention * c.window * stride, 78 * 2 ** 20)
  }
  assert.equal(models.mn.files_bytes - models.mi.files_bytes, 1381193304)
  assert.equal(models.ma.files_bytes, 5544328424)
})

for (const [slug, version, ids, phrases] of [
  ['glm53', 'GLM-5.4', ['loop-banks','loop-softmax'], ['106 次','8.75']],
  ['hunyuan-hy4', 'Hy4.1 Flash', ['flash-budget','flash-tables'], ['2,049','126,721,231,872']],
  ['meta-muse', 'Glimmer 1.5', ['glimmer-storage'], ['1,381,193,304','15,335,428']]
]) {
  test(version + ' 目录、正文和检索保留计算条件', async () => {
    const item = catalog.find(p => p.slug === 'models/' + slug)
    assert.ok(item.versions.includes(version))
    const relativePath = 'zh-cn/' + item.slug + '.md'
    const source = read('docs/' + relativePath)
    const env = () => ({ relativePath, cleanUrls: true })
    for (const html of [await md.renderAsync(source, env()), await search(source, env(), md)]) {
      assert.doesNotMatch(html, /katex-error/)
      for (const id of ids) assert.equal(html.split('id="' + id + '"').length, 2, id)
      for (const word of phrases) assert.ok(html.includes(word), word)
    }
  })
}
