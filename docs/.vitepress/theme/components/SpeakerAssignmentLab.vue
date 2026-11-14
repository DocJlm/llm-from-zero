<script setup>
import { computed, ref } from 'vue'
import scores from '../../../../labs/172-speaker-assignment/reference.json'

const selected = ref('one-turn-moved')
const chosen = ref(0)
const labels = {
  exact: '照原稿记录', renamed: '整场更换标签', 'one-turn-moved': '把第三句归给乙',
  merged: '两人合为一人', split: '一人拆成两人', 'word-omitted': '漏掉一次货品名',
  'wrong-term': '将 amber 听成 opal', 'extra-term': '结尾多写 opal'
}
const row = computed(() => scores.find(r => r.case === selected.value))
const original = scores[0].turns
const pairings = computed(() => row.value.candidate_labels.length === 2
  ? [[0, 1], [1, 0]]
  : [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]])
const assignment = computed(() => pairings.value[chosen.value])
const cost = computed(() => assignment.value.reduce((total, col, i) => total + row.value.cost_matrix[i][col], 0))
function name(label) { return label ?? '空' }
function changeCase(event) {
  chosen.value = 0
  selected.value = event.target.value
}
function pairs(p) {
  return p.map((c, i) => name(row.value.reference_labels[i]) + '→' + name(row.value.candidate_labels[c])).join('，')
}
</script>

<template>
  <section class="speaker-lab" aria-label="包裹交接转写实验">
    <label>候选转写
      <select :value="selected" @change="changeCase">
        <option v-for="r in scores" :key="r.case" :value="r.case">{{ labels[r.case] }}</option>
      </select>
    </label>
    <table class="turns">
      <caption>按发言先后对照</caption>
      <thead><tr><th scope="col">参考</th><th scope="col">候选</th></tr></thead>
      <tbody><tr v-for="([speaker, words], i) in row.turns" :key="i">
        <td>{{ original[i][0] }} · {{ original[i][1] }}</td><td>{{ speaker }} · {{ words }}</td>
      </tr></tbody>
    </table>
    <table class="costs">
      <caption>行是参考人，列是候选人；格内为词编辑次数</caption>
      <thead><tr><th scope="col">配对</th><th v-for="(label, j) in row.candidate_labels" :key="j" scope="col">{{ name(label) }}</th></tr></thead>
      <tbody><tr v-for="(values, i) in row.cost_matrix" :key="i">
        <th scope="row">{{ name(row.reference_labels[i]) }}</th>
        <td v-for="(v, j) in values" :key="j" :class="{ picked: assignment[i] === j }">{{ v }}</td>
      </tr></tbody>
    </table>
    <label>试一套配对
      <select v-model="chosen"><option v-for="(p, i) in pairings" :key="i" :value="i">{{ pairs(p) }}</option></select>
    </label>
    <div class="speaker-result" aria-live="polite">
      <p>当前配对共 {{ cost }} 次编辑；最少 {{ row.speaker_errors }} 次，有 {{ row.tied_best }} 套配对达到最少。</p>
      <p>普通词错率 {{ row.plain_errors }} / {{ row.reference_words }}，分人词错率 {{ row.speaker_errors }} / {{ row.reference_words }}。</p>
      <p>找回目标词 {{ row.target_types_recalled.length }} / {{ row.target_types }}：{{ row.target_types_recalled.join('、') }}。出现的干扰词：{{ row.distractor_types_present.join('、') || '无' }}。</p>
    </div>
  </section>
</template>

<style scoped>
.speaker-lab { margin: 1.3rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.speaker-lab label { display: grid; width: fit-content; max-width: 100%; gap: .25rem; }
.speaker-lab select { max-width: 100%; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .25em .45em; }
.speaker-lab table { display: table; width: 100%; table-layout: fixed; margin: .75rem 0; }
.speaker-lab caption { text-align: start; font-size: .9em; }
.speaker-lab :is(th,td) { padding: .2em .4em; overflow-wrap: anywhere; }
.costs td { text-align: center; }
.costs .picked { font-weight: bold; outline: 2px solid var(--vp-c-brand-1); outline-offset: -3px; }
.speaker-result p { margin: .65em 0; }
</style>
