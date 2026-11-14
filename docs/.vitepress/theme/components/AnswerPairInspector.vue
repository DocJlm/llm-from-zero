<script setup>
import { computed, ref } from 'vue'
import prompts from '../../../../labs/187-answer-order/prompts.json'
import comparisons from '../../../../labs/187-answer-order/comparisons.json'
import scalar from '../../../../labs/187-answer-order/scalar.json'

const promptId = ref('cups')
const left = ref('B')
const right = ref('D')
const question = computed(() => prompts.find(item => item.id === promptId.value))
const rows = computed(() => comparisons.filter(item => item.prompt === promptId.value))
function findPair(a, b) {
  return rows.value.find(row => row.left === a && row.right === b)
}
const forward = computed(() => findPair(left.value, right.value))
const reverse = computed(() => findPair(right.value, left.value))
const single = computed(() => Object.fromEntries(scalar.rows
  .filter(row => row.prompt === promptId.value)
  .map(row => [row.answer, row.score])))
const format = value => value.toFixed(3)
const same = computed(() => left.value === right.value)
const total = computed(() => Object.keys(question.value.answers).map(id => {
  let net = 0
  let wins = 0
  for (const row of rows.value) {
    if (row.left === row.right) continue
    if (row.left === id) {
      net += row.margin
      wins += Number(row.margin > 0)
    } else if (row.right === id) {
      net -= row.margin
      wins += Number(row.margin < 0)
    }
  }
  return { id, net, wins }
}))
const rule = ref('net')
const ranking = computed(() => [...total.value].sort((a, b) => b[rule.value] - a[rule.value] || a.id.localeCompare(b.id)))
function swap() {
  const previous = left.value
  left.value = right.value
  right.value = previous
}
</script>

<template>
  <section class="answer-pair" aria-label="回答顺序实验">
    <label>题目<select v-model="promptId"><option value="cups">还剩几只杯子？</option><option value="hours">维修台几点开放？</option></select></label>
    <p lang="en" class="instruction">{{ question.instruction }}</p>
    <div class="pair-answers">
      <div><label>左边的回答<select v-model="left"><option v-for="(_, id) in question.answers" :key="id">{{ id }}</option></select></label>
        <p lang="en" class="left-answer">{{ question.answers[left] }}</p></div>
      <div><label>右边的回答<select v-model="right"><option v-for="(_, id) in question.answers" :key="id">{{ id }}</option></select></label>
        <p lang="en" class="right-answer">{{ question.answers[right] }}</p></div>
    </div>
    <button type="button" :disabled="same" @click="swap">交换左右回答</button>
    <p class="pair-verdict" aria-live="polite"><strong>左分减右分 {{ format(forward.margin) }}</strong>
      <span v-if="same">同一回答放在两边。这个差值只用来检查位置影响。</span>
      <span v-else-if="forward.margin === 0">本次两个回答同分。</span>
      <span v-else>这次模型偏向{{ forward.margin > 0 ? '左' : '右' }}边的 {{ forward.margin > 0 ? left : right }}。</span></p>
    <details><summary>核对两端分数和反向结果</summary>
      <p class="pair-heads">左 {{ format(forward.left_head) }}，右 {{ format(forward.right_head) }}。提示、左、右三个标记的位置依次为 {{ forward.markers.join('、') }}（从 0 数）。</p>
      <p class="pair-reverse">反过来放的原始分差为 {{ format(reverse.margin) }}。统一从当前左侧回答看，两次的平均优势为 {{ format((forward.margin - reverse.margin) / 2) }}。</p>
      <p class="scalar-scores">OpenAssistant 单独给 {{ left }} 打 {{ format(single[left]) }} 分，给 {{ right }} 打 {{ format(single[right]) }} 分。左减右为 {{ format(single[left] - single[right]) }}。</p>
      <p lang="en" class="reference"><strong lang="zh-CN">人工参考要求</strong> {{ question.reference }}</p>
    </details>
    <label class="ranking-label">四个回答怎样排名<select v-model="rule"><option value="net">按净分</option><option value="wins">按胜场</option></select></label>
    <ol class="pair-ranking"><li v-for="item in ranking" :key="item.id">{{ item.id }} · {{ rule === 'net' ? format(item.net) : item.wins + ' 胜' }}</li></ol>
  </section>
</template>

<style scoped>
.answer-pair { border-block: 2px solid var(--vp-c-brand-1); padding: 1rem .15rem; }
.answer-pair label { display: grid; gap: .22rem; font-weight: 600; min-width: 0; }
.answer-pair select { appearance: auto; width: 100%; min-width: 0; padding: .25em .45em; border: 1px solid var(--vp-c-divider); border-radius: .25rem; font: inherit; background: var(--vp-c-bg); }
.answer-pair .instruction { margin: .7em 0; }
.pair-answers { display: grid; gap: .5rem; grid-template-columns: repeat(auto-fit,minmax(min(100%,10.75rem),1fr)); }
.pair-answers > div { background: var(--vp-c-bg-soft); padding: .6em .7em; min-width: 0; }
.pair-answers p { margin: .5em 0 0; }
.answer-pair button { margin-top: .7em; padding: .25em .8em; color: var(--vp-c-brand-1); border: 1px solid currentColor; border-radius: .3rem; font: inherit; }
.answer-pair button:disabled { color: var(--vp-c-text-3); }
.answer-pair :is(select,button,summary):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.pair-verdict { display: grid; border-inline-start: 3px solid var(--vp-c-brand-1); padding-inline-start: .65em; }
.ranking-label { margin-block: 1em .4em; }
.pair-verdict,.pair-ranking,.pair-heads,.pair-reverse { font-variant-numeric: tabular-nums; }
</style>
