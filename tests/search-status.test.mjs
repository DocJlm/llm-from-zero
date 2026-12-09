import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { bookBuildMemory } from '../docs/.vitepress/book-build-memory.mjs'
import { searchStatus } from '../docs/.vitepress/search-status.mjs'

const path = 'node_modules/vitepress/dist/client/theme-default/components/VPLocalSearchBox.vue'
const original = readFileSync(new URL('../'+path,import.meta.url),'utf8')

test('local search status is outside the selectable list in the production component only',()=>{
  const {code}=bookBuildMemory.transform(original,path)
  assert.equal(code,bookBuildMemory.transform(original,path.replaceAll('/','\\')).code)
  assert.equal(bookBuildMemory.transform(original,path+'?vue&type=style'),undefined)
  assert.equal(bookBuildMemory.transform(original,'example.vue'),undefined)
  assert.equal(code.match(/role="status"/g).length,1)
  assert.ok(code.indexOf('</form>')<code.indexOf('role="status"'))
  assert.ok(code.indexOf('role="status"')<code.indexOf('ref="resultsEl"'))
  assert.ok(code.includes('v-if="!searchIndex || bookWaiting || bookPartError"') && code.includes('bookSearchError.value = true'))
  assert.ok(code.includes('await index.search(filterTextValue)') && code.includes('if (!current()) return'))
  assert.ok(code.includes('bookPartError.value = true') && code.includes('bookQuery++'))
  assert.equal(code.match(/MiniSearch\.loadJSON/g).length,1)
  const listAndFooter = s => s.slice(s.indexOf('ref="resultsEl"'),s.lastIndexOf('</template>'))
  assert.ok(listAndFooter(code).includes('class="result"'))
  assert.equal(listAndFooter(code),listAndFooter(original))
})

test('the build fails explicitly if upstream loader or dialog structure changes',()=>{
  for(const key of ['ref="resultsEl"','<style scoped>','const searchIndex =','MiniSearch.loadJSON',
    'watch(filterText, () => {','.search(filterTextValue)']) {
    assert.throws(()=>searchStatus(original.replace(key,'')),/Review/)
  }
})
