<script setup>
import { computed, ref } from 'vue'
import source from '../data/recall-denominator.json'
import { recallMean } from '../utils/recall-denominator.mjs'

const options = [
  ['defined', '排除空值', 'if value is not None'],
  ['truth', '只留真值', 'if value'],
  ['zero', '空值补零', 'value or 0'],
  ['text', '判断文字', 'if text']
]
const policy = ref('defined')
const all = source.rows.map(r => r.id)
const selected = ref([...all])
const result = computed(() => recallMean(source.rows, selected.value, policy.value))
const correct = computed(() => recallMean(source.rows, selected.value, 'defined'))
const hint = computed(() => {
  if (!selected.value.length) return '还没有选题。先勾选一道或多道题。'
  if (result.value.rows.some(r => r.wrong)) {
    return policy.value === 'truth'
      ? 'H04 本该计入。数字 0.0 在条件中算假，漏掉了这一题。'
      : 'H03 没有相关项。补一个零，平均数的分母也会多一题。'
  }
  if (policy.value === 'text' && selected.value.includes('H04')) {
    return 'H04 的分数字段是非空字符串 "0"，所以仍被计入。换成数字判断就会漏掉。'
  }
  if (!result.value.count) return '所选题目都没有可计算的召回率，无法求平均。'
  if (policy.value !== 'defined') return '当前选题算出的数相同。把 H03 和 H04 都勾上，再比较规则。'
  return '每道有相关项的题各占一份。空榜也能得到明确的零分。'
})
function reset() {
  selected.value = [...all]
  policy.value = 'defined'
}
</script>

<template>
  <section class="study recall" aria-label="零分和空值怎样影响宏平均召回率">
    <div class="kv title">
      <strong>哪些题要算进平均分？</strong>
      <button class="reset" type="button" @click="reset">恢复四题</button>
    </div>
    <div class="rules" role="group" aria-label="计入规则">
      <button v-for="[id, label, sample] in options" :key="id" type="button"
              :aria-pressed="policy === id" @click="policy = id">
        <span>{{ label }}</span>
        <code>{{ sample }}</code>
      </button>
    </div>
    <div class="legend quiet">勾选题目，观察哪些题被计入。命中数只看前三名。</div>
    <div class="questions" role="group" aria-label="待汇总的题目">
      <label v-for="row in result.rows" :key="row.id" class="item" :class="{ off: !row.checked }">
        <span class="id"><input type="checkbox" v-model="selected" :value="row.id" :aria-label="row.id">{{ row.id }}</span>
        <span class="hit">{{ row.total ? '命中 ' + row.hits + ' 份，共 ' + row.total + ' 份相关' : '没有相关项' }}</span>
        <b class="value">{{ row.text ?? '空值' }}</b>
        <span class="reason" :class="{ warn: row.wrong }">{{ row.reason }}</span>
      </label>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="kv">
        <span>计入 <b>{{ result.count }}</b> 题</span>
        <strong class="answer">宏平均 {{ result.mean ?? '无定义' }}</strong>
      </div>
      <div v-if="result.count" class="formula">({{ result.terms.join(' + ') }}) ÷ {{ result.count }} = {{ result.mean }}</div>
      <div class="hint">{{ hint }}</div>
      <div v-if="result.mean !== correct.mean" class="reference">同样的选题，按本节约定应为 {{ correct.mean ?? '无定义' }}。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.recall{--mark:#126452;--tint:#edf6f2}
.dark .recall{--mark:#91e3c2;--tint:#17332d}
.title{gap:.5em;margin-bottom:.75em}
.reset{font-size:.87em}
.rules{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.45em}
.rules button{display:grid;text-align:left;align-content:start;gap:.18em;padding:.56em .65em;min-width:0}
.rules button[aria-pressed=true]{background:var(--tint);border-color:var(--mark);box-shadow:inset 0 0 0 1px var(--mark)}
.rules code{color:var(--vp-c-text-2);font-size:.82em;background:none;white-space:normal;padding:0;line-height:1.45;overflow-wrap:normal}
.legend{margin:.9em 0 .45em}
.questions{border-top:1px solid var(--vp-c-divider)}
.item{display:grid;grid-template-columns:auto 1fr auto auto;gap:.15em .9em;align-items:center;padding:.6em 0;border-bottom:1px solid var(--vp-c-divider);cursor:pointer}
.id{display:flex;align-items:center;gap:.42em;font-weight:600}
.id input{margin:0;width:1.1em;height:1.1em;accent-color:var(--mark);cursor:pointer}
.id input:focus-visible{outline:2px solid var(--mark);outline-offset:3px}
.hit,.reason{font-size:.9em}
.reason{text-align:right;min-width:6.2em}
.value{white-space:nowrap}
.off,.hit{color:var(--vp-c-text-2)}
.warn{color:var(--alt);font-weight:600}
.result{border-radius:.38em}
.answer,.reference{color:var(--mark)}
.answer{white-space:nowrap}
.formula{margin-top:.25em;font-variant-numeric:tabular-nums}
.hint,.reference{margin-top:.35em;font-size:.94em}
@container (max-width:32em){
  .item{grid-template-columns:1fr auto}
  .hit{grid-row:2;grid-column:1}
  .value,.reason{grid-column:2;text-align:right}
  .reason{min-width:0}
}
@container (max-width:20em){
  .rules{grid-template-columns:1fr}
  .hit{grid-column:1/-1}
  .item .value{grid-row:1}
  .reason{grid-column:1/-1;text-align:left}
}
</style>
