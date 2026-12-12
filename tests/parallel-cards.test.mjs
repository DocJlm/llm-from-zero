import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parse, compileStyle } from 'vue/compiler-sfc'
import { compareCards } from '../docs/.vitepress/theme/utils/parallelCards.mjs'

const fromLab = name => JSON.parse(readFileSync(new URL('../labs/34-data-pipeline/parallel/'+name,import.meta.url)))
const cards = fromLab('cards.json')
const expected = fromLab('results.json').cards

test('every display agrees with the independent factorial search, including the two perfect label matches', () => {
  const actual = compareCards(cards)
  function numbers({links, ...values}) {
    return {rows:links.map(r=>r.row), ...values}
  }
  assert.deepEqual(numbers(actual.position), expected.position)
  assert.deepEqual(numbers(actual.byId), expected.by_id)
  assert.deepEqual(actual.sameWords.map(numbers), expected.same_words)
  assert.deepEqual(actual.sameWords.filter(v=>v.label===6).map(v=>v.id),[4,6])
  for (const view of [actual.position, actual.byId, ...actual.sameWords]) {
    for (const [i,r] of view.links.entries()) {
      assert.equal(r.left,cards.checks[i])
      assert.equal(r.right,cards.checks[cards.export[r.row-1]-1])
    }
  }
})

test('ID pairing survives a different export and rejects repeated row numbers or IDs',()=>{
  const reordered = compareCards({...cards,export:[6,5,4,3,2,1]})
  assert.equal(reordered.byId.id,6)
  assert.equal(reordered.sameWords.length,6)
  assert.throws(()=>compareCards({...cards, export:[1,2,3,4,5,5]}),/unique IDs/)
  assert.throws(()=>compareCards({...cards, checks:[cards.checks[1],...cards.checks.slice(1)]}),/unique IDs/)
})

test('dark tones only apply to the matching exercise',()=>{
  const filename = 'ParallelCards.vue'
  const raw = readFileSync(new URL('../docs/.vitepress/theme/components/'+filename,import.meta.url),'utf8')
  const style = parse(raw,{filename}).descriptor.styles[0]
  const css = compileStyle({filename,id:'data-v-match',scoped:style.scoped,source:style.content})
  assert.deepEqual(css.errors,[])
  assert.match(css.code,/\.dark\s+\.parallel-cards\[data-v-match\]\s*\{[^}]*--sheet:/)
  assert.doesNotMatch(css.code,/\.dark\s*\{[^}]*--sheet:/)
})
