<script setup>
import { computed, ref } from 'vue'
import cards from '../../../../labs/34-data-pipeline/parallel/cards.json'
import { compareCards } from '../utils/parallelCards.mjs'

const choices = compareCards(cards)
const mode = ref('position')
const way = ref(0)
const active = computed(() => mode.value === 'sameWords' ? choices.sameWords[way.value] : choices[mode.value])
const labels = [['position', '按行号'], ['sameWords', '按英文'], ['byId', '按编号']]
const explanation = computed(() => {
  if (mode.value === 'position') return '乙表把第一张卡移到了末尾。照原行号读，每行都换了一张卡。'
  if (mode.value === 'byId') return '同一个编号只出现一次。找齐六个编号，乙表怎样换行都能配回去。'
  if (active.value.id === 6) return '这次恰好找回了原来的六张卡。只看英文，其他五种排法也说得通。'
  if (active.value.label === 6) return 'R1 和 R5 都写着“灯”。这两张卡互换了，核对译文也看不出来。'
  return '英文都能对上。看甲表第 3 行，它要找的“浅色”在乙表的哪一行？'
})
function selectMode(key) {
  if (mode.value !== key) way.value = 0
  mode.value = key
}
</script>

<template>
  <section class="parallel-cards" aria-label="给两份清单中的六张卡片配对">
    <div class="tools">
      <div role="group" aria-label="配对依据" class="modes">
        <button v-for="[key, title] in labels" :key="key" type="button"
          :aria-pressed="mode === key" @click="selectMode(key)">{{ title }}</button>
      </div>
      <label v-if="mode === 'sameWords'">英文相同的排法
        <select v-model.number="way">
          <option v-for="(_,i) in choices.sameWords" :key="i" :value="i">第 {{ i+1 }} 种</option>
        </select>
      </label>
    </div>
    <div class="report" aria-live="polite" aria-atomic="true">
      <div class="scores">
        <span>英文相同 <b>{{ active.word }}/6</b></span>
        <span>译文相同 <b>{{ active.label }}/6</b></span>
        <span>编号相同 <b>{{ active.id }}/6</b></span>
      </div>
      <div class="note">{{ explanation }}</div>
    </div>
    <div class="sheet">
      <div class="head"><span>甲表 · 原次序</span><span>乙表 · 找到的行</span></div>
      <div v-for="(pair,i) in active.links" :key="pair.left.id" class="pair"
        :class="{ matched: pair.left.id === pair.right.id }">
        <div v-for="(item,j) in [pair.left, pair.right]" :key="j" class="card">
          <span class="tag">{{ j ? '乙' : '甲' }} {{ j ? pair.row : i+1 }}</span>
          <span lang="en">{{ item.word }}</span>
          <span>{{ item.label }}</span>
          <b>{{ item.id }}</b>
        </div>
        <span class="verdict">{{ pair.left.id === pair.right.id ? '同一张' : '已错位' }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.parallel-cards {
  --ok: #065e51;
  --bad: #943e19;
  --tint: #e4f4ee;
  --sheet: #fffeFA;
  --line: #d9dfda;
  container-type: inline-size;
  margin: 1.4em 0;
  background: var(--sheet);
  border: 1px solid var(--line);
  border-radius: 10px;
  text-align: left;
  line-height: 1.55;
  color: var(--vp-c-text-1);
  font-variant-numeric: tabular-nums;
}
.dark .parallel-cards {
  --ok: #8ee6ce;
  --bad: #ffb58e;
  --tint: #183932;
  --sheet: #202427;
  --line: #485453;
}
.tools, .modes, label, .scores, .card { display: flex; align-items: center; flex-wrap: wrap; }
.tools, .scores { justify-content: space-between; gap: .5em 1em; }
.tools { background: var(--vp-c-bg-soft); padding: .65em 1em; border-radius: 10px 10px 0 0; }
.modes, label { gap: .45em; }
label, .tools button, .scores, .sheet { font-size: .91em; }
.tools button, select { min-height: 44px; border: 1px solid var(--line); border-radius: 6px; color: inherit; background: var(--sheet); cursor: pointer; }
.tools button { padding: .38em .68em; font-weight: 600; }
select { appearance: auto; padding: .25em .3em; max-width: 100%; }
button[aria-pressed="true"] { color: var(--sheet); background: var(--ok); border-color: var(--ok); }
:is(button,select):focus-visible { outline: 3px solid var(--ok); outline-offset: 2px; }
.report { padding: .9em 1em; }
.scores b { color: var(--ok); white-space: nowrap; }
.note { background: var(--tint); border-left: 3px solid var(--ok); margin-top: .68em; padding: .65em .85em; }
.sheet { padding: 0 1em .55em; }
.head, .pair { display: grid; grid-template-columns: minmax(0,1fr) 4.5em minmax(0,1fr); align-items: center; }
.head { margin-bottom: .4em; font-weight: 600; }
.pair { padding-block: .65em; border-top: 1px dashed var(--line); }
.card { gap: .2em .65em; min-width: 0; }
.head span:last-child, .card:nth-child(2) { grid-column: 3; }
.card b { color: var(--ok); }
.tag { color: var(--vp-c-text-2); white-space: nowrap; }
.verdict { grid-area: 1/2; color: var(--bad); justify-self: center; font-size: .88em; }
.matched .verdict { color: var(--ok); font-weight: bold; }
@container (max-width: 570px) {
  .card { display: grid; grid-template-columns: 1fr auto; gap: .15em .22em; }
  .card b { grid-area: 1/2; }
  .card [lang] { grid-area: 2/1; }
  .card span:nth-child(3) { grid-area: 2/2; }
  .tools, .report { padding: .75em; }
  .sheet { padding-inline: .8em; }
}
@container (max-width: 390px) {
  .scores { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: .2em; }
  .scores b { display: block; }
  .tools button { padding-inline: .45em; }
  .modes { gap: .34em; }
  .head, .pair { grid-template-columns: minmax(0,1fr) 3.6em minmax(0,1fr); }
  .head { font-size: .9em; }
}
@container (max-width: 270px) {
  .card { display: flex; flex-direction: column; align-items: flex-start; }
}
</style>
