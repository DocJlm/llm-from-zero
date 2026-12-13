import assert from 'node:assert/strict'
import test from 'node:test'
import MiniSearch from 'minisearch'
import { tokenizeSearch } from '../docs/.vitepress/search-tokenizer.mjs'

function createIndex() {
  const options = { fields: ['title', 'text'], storeFields: ['title'], tokenize: tokenizeSearch,
    searchOptions: { combineWith: 'AND', prefix: true, fuzzy: false, boost: { title: 4 } } }
  const index = new MiniSearch(options)
  index.addAll([
    { id: 'lab', title: '做一个练习记录检查器：从数据文件到可信的报告', text: '空输入与零分不同。报告不覆盖已有文件。' },
    { id: 'size', title: '模型规模与开放', text: '总参数和激活参数不同。SmolLM3 使用分组查询注意力。' },
    { id: 'cli', title: '命令行与配置', text: 'argparse 的 target_rate 不能把零当成缺省值。' },
    { id: 'other', title: '检查环境', text: '与练习记录相关，但没有那个完整工具名称。' }
  ])
  return { index, options }
}

test('Chinese substrings in longer titles and body text can be retrieved', () => {
  const { index } = createIndex()
  for (const query of ['练习记录检查器', '记录检查', '零分', '不覆盖已有文件']) {
    assert.equal(index.search(query)[0]?.id, 'lab', query)
  }
  assert.equal(index.search('激活参数')[0]?.id, 'size')
  assert.equal(index.search('检查器从数据文件')[0]?.id, 'lab')
  assert.equal(index.search('模型规模与开放')[0]?.id, 'size')
  assert.equal(index.search('不同报告').length, 0)
  for (const field of ['text', 'titles', undefined]) {
    assert.equal(tokenizeSearch('甲，乙', field).includes('甲乙'), false)
  }
  for (const text of ['甲，乙','甲 、 乙','甲?!乙','甲，乙、甲，乙','甲，乙和甲乙']) {
    assert.equal(tokenizeSearch(text,'title').filter(t=>t==='甲乙').length, 1)
  }
  for (const text of ['甲_乙','甲，GPU乙','甲 乙','甲，3乙','甲\n乙']) {
    assert.equal(tokenizeSearch(text,'title').includes('甲乙'), false)
  }
  assert.ok(tokenizeSearch('甲、乙、丙','title').includes('乙丙'))
  assert.ok(tokenizeSearch('𠀀：乙','title').includes('𠀀乙'))
  assert.equal(index.search('猫').length, 0)
  assert.ok(index.search('零').length > 0)
})

test('mixed Latin names, identifiers, and serialized index use the same tokenizer', () => {
  const { index, options } = createIndex()
  const restoredTokenizer = Function('return ' + tokenizeSearch.toString())()
  const restored = MiniSearch.loadJSON(JSON.stringify(index), { ...options, tokenize: restoredTokenizer })
  assert.deepEqual(restoredTokenizer('甲、乙、丙','title'), tokenizeSearch('甲、乙、丙','title'))
  for (const query of ['smollm3 分组查询', 'ARGPARSE', 'target_rate', '检查器从数据文件']) {
    assert.deepEqual(restored.search(query), index.search(query))
    assert.equal(restored.search(query).length, 1)
  }
  assert.deepEqual(restored.search('   '), [])
})

test('Chinese body text remains searchable when adjacent to Latin names and numbers', () => {
  const options = {
    fields: ['title', 'titles', 'text'], storeFields: ['title', 'titles'], tokenize: tokenizeSearch,
    searchOptions: { combineWith: 'AND', prefix: true, fuzzy: false }
  }
  const index = new MiniSearch(options)
  index.addAll([
    { id: 'attention', title: '注意力系统', titles: ['推理'], text: 'PagedAttention单个注意力kernel比FasterTransformer多20。' },
    { id: 'memory', title: '资源估算', titles: ['推理'], text: 'INT4量化与GPU显存预算，target_rate控制到达率。' }
  ])
  const restored = MiniSearch.loadJSON(JSON.stringify(index), {
    ...options, tokenize: Function('return ' + tokenizeSearch.toString())()
  })
  const cases = [
    ['单个注意力', 'attention'], ['PagedAttention单个注意力', 'attention'],
    ['PagedAttention 单个注意力', 'attention'], ['kernel比', 'attention'], ['多20', 'attention'],
    ['显存预算', 'memory'], ['GPU显存预算', 'memory'], ['GPU 显存预算', 'memory'],
    ['target_rate控制', 'memory'], ['量', 'memory']
  ]
  for (const [query, expected] of cases) {
    assert.deepEqual(index.search(query).map(result => result.id), [expected], query)
    assert.deepEqual(restored.search(query), index.search(query), query)
  }
  assert.deepEqual(restored.search('GPU纠错'), [])
})

test('a decimal in a query must occur together even if separate digits match by prefix', () => {
  const options = { fields: ['title','text'], tokenize: tokenizeSearch,
    searchOptions: {combineWith:'AND',prefix:true,fuzzy:false,boost:{title:4}} }
  const index = new MiniSearch(options)
  index.addAll([
    {id:'translation',title:'表 2 和表 3 为什么差了 1.5 分',text:'英德开发集和测试集'},
    {id:'other',title:'重算出来为什么差了 0.1 分',text:'每多 500 个字符扣 1.47 分'},
    {id:'unrelated',title:'为什么差了 5 分',text:'数字 1 与 5，比例 21.5 和 1.05'}
  ])
  const restored = MiniSearch.loadJSON(JSON.stringify(index),
    {...options,tokenize:Function('return '+tokenizeSearch.toString())()})
  for (const [query,expected] of [
    ['为什么差了 1.5 分',['translation']],['为什么差了0.1分',['other']],
    ['1.05',['unrelated']],['5.1',[]],['1.4',['other']]
  ]) {
    assert.deepEqual(index.search(query).map(r=>r.id),expected,query)
    assert.deepEqual(restored.search(query),index.search(query))
  }
})

test('decimal terms supplement existing names, component numbers and dotted version fragments', () => {
  const portable = Function('return '+tokenizeSearch.toString())()
  for (const field of ['title','text','titles',undefined]) {
    assert.deepEqual(portable('1.5B',field),['1','5b','1.5'])
    assert.deepEqual(portable('v2.6',field),['v2','6','2.6'])
    assert.deepEqual(portable('3.12.16',field),['3','12','16','3.12','12.16'])
    assert.deepEqual(portable('1. 5 / 1..5',field),['1','5','1','5'])
    assert.deepEqual(portable('10.50',field),['10','50','10.50'])
    assert.ok(portable('得分0.8。',field).includes('0.8'))
  }
})
