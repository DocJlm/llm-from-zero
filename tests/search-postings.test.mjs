import { test } from 'node:test'
import assert from 'node:assert/strict'
import MiniSearch from 'minisearch'
import { bookBuildMemory } from '../docs/.vitepress/book-build-memory.mjs'
import { openPostings, packSearch } from '../docs/.vitepress/search-postings.mjs'
import { makeLoader } from '../docs/.vitepress/search-reuse.mjs'
import { tokenizeSearch } from '../docs/.vitepress/search-tokenizer.mjs'

const options = { fields: ['title','titles','text'], storeFields: ['title','titles'], tokenize: tokenizeSearch,
  searchOptions: { prefix: true, fuzzy: false, combineWith: 'AND', boost: { title: 4, titles: 1, text: 2 } } }
const original = new MiniSearch(options)
original.addAll([
  {id:'a', title:'GPU显存',titles:['测试'],text:'目录 𠀀一 目标 target_rate with without'},
  {id:'b', title:'GPU显存',titles:['测试'],text:'目录 𠀀二 目标 target_rate with without'},
  {id:'c', title:'量化',titles:['显存'],text:'GPU 目标 '.repeat(1000)+'GPU'}
])
const json = JSON.stringify(original)
const data = JSON.parse(json)
const packed = packSearch(data)

test('root locale transport is reversible, unrelated files and locale map are untouched',()=>{
  const plugin = bookBuildMemory, id = '/@localSearchIndexroot'
  for (const other of ['/@localSearchIndex','/@localSearchIndexfr','entry.js']) {
    assert.equal(plugin.transform('export default {}',other),undefined)
  }
  const result = plugin.transform('export default '+JSON.stringify(json),id)
  const compressed = JSON.parse(JSON.parse(result.code.slice('export default '.length)))
  assert.deepEqual(openPostings(compressed)(),data)
  assert.throws(()=>plugin.transform('alert(1)',id))
  assert.throws(()=>packSearch({...data,serializationVersion:3}))
  assert.throws(()=>packSearch({...data,dirtCount:1}))
  assert.throws(()=>openPostings({...packed,bookPostings:2}))
})

test('posting deltas handle large gaps, repeated counts, multiple fields and invalid codes',()=>{
  const fields = {0:{0:1,1:2,31:32,100000:1001},2:{0:3,15:12345,16:1,9999:1}}
  const sample = {...data,index:[['样',fields]]}
  assert.deepEqual(openPostings(packSearch(sample))(),sample)
  for(const broken of ['0','0*','0_','010','0300','0___________0']) {
    assert.throws(()=>openPostings({...packed,rows:[['样',broken]]})())
  }
})

test('selection decodes matching prefixes only, without duplicating overlapping matches',()=>{
  const unpack = openPostings({...packed, rows:[...packed.rows,['unrelated','!']]})
  assert.deepEqual(unpack(['wi','with','wi']).index,data.index.filter(([s])=>s.startsWith('wi')))
  assert.equal(unpack([]).index.length,0)
  assert.throws(()=>unpack(['un']))
})

test('dialog search keeps complete result order, scores and matches including ties and mixed queries',()=>{
  const loader=makeLoader()
  try {
    const ref=MiniSearch.loadJSON(json,options)
    const actual=loader.loadJSON(JSON.stringify(packed),options)
    for(const query of ['𠀀','𠀀二','显','GPU显存','GPU GPU','测试','with wi','target_r','目标','', '   ','不存在']) {
      assert.deepEqual(actual.search(query),ref.search(query))
    }
    assert.deepEqual(actual.search('witp',{fuzzy:1}),ref.search('witp',{fuzzy:1}))
    assert.deepEqual(actual.search(MiniSearch.wildcard),ref.search(MiniSearch.wildcard))
    for(const o of [{...options,searchOptions:{fuzzy:1}},{...options,processTerm:()=> 'gpu'}]) {
      assert.deepEqual(loader.loadJSON(JSON.stringify(packed),o).search('gup'),MiniSearch.loadJSON(json,o).search('gup'))
    }
  } finally { loader.clear() }
})
