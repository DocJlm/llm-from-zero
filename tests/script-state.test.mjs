import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compileStyle, parse } from 'vue/compiler-sfc'
import { chooseKey, replay } from '../docs/.vitepress/theme/utils/scriptState.mjs'

const directory = new URL('../labs/200-script-state/', import.meta.url)
const { cases, sessions } = JSON.parse(readFileSync(new URL('observed.json',directory)))

test('the dark paper palette is scoped to the example after Vue compiles the selector',()=>{
  const filename='ScriptState.vue'
  const raw=readFileSync(new URL('../docs/.vitepress/theme/components/'+filename,import.meta.url),'utf8')
  const style=parse(raw,{filename}).descriptor.styles[0]
  const css=compileStyle({filename,id:'data-v-demo',scoped:style.scoped,source:style.content})
  assert.deepEqual(css.errors,[])
  assert.match(css.code,/\.dark\s+\.script-state\[data-v-demo\]\s*\{[^}]*--sheet:/)
  assert.doesNotMatch(css.code,/\.dark\s*\{[^}]*--sheet:/)
})

test('two keyword structures expose the difference between the stack and a full sort',()=>{
  assert.equal(cases.length,26)
  const different = cases.filter(c=>c.stack2!==c.sort2)
  assert.deepEqual(different.map(c=>c.keys.join(' ')),['LIKE MY IF','MY LIKE IF'])
  assert.ok(different.every(c=>!c.matches&&c.stack2==='MY'&&c.sort2==='IF'))
  for (const row of cases) {
    for (const my of [2,5]) for(const sorted of [true,false]) {
      assert.equal(chooseKey(row.keys,row.matches,my,sorted).winner,row[(sorted?'sort':'stack')+my])
    }
  }
})

test('all reader examples match independent Python traces and four turns in order',()=>{
  assert.equal(sessions.length,12)
  for(const s of sessions) {
    assert.equal(s.replies.length,4)
    for (const [i,expected] of s.replies.entries()) {
      const r = replay(s.scene,s.my,s.sort_all,i)
      assert.equal(r.words.join(' '),s.text)
      for(const k of ['steps','matches','rejected','winner','tail']) assert.deepEqual(r[k],s[k])
      assert.deepEqual({slot:r.slot,text:r.text},expected)
    }
  }
})
