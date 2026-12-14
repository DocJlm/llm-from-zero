<script setup>
import { computed, ref } from 'vue'
import records from '../data/fraction-rewards.json'
import { compareRewards } from '../utils/fraction-rewards.mjs'

const choices = records.filter(r => r.field !== '8/2')
const mode = ref('parts')
const second = ref('4/2')
const result = computed(() => compareRewards(records, second.value, mode.value))
const mark = n => (n < 0 ? '−' : '') + Math.abs(n)
const why = computed(() => {
  if (mode.value === 'lab') {
    if (second.value === '4/0') return '分母为零，乙没有可比较的数值，格式分也拿不到。'
    if (second.value === '4e1') return '这套语法不收科学计数法。乙在解析时就停了。'
    if (result.value.rows[1].sum === 1.1) return '两份答案都能完整读出，化简后都是 4。'
    return '两份都能读成数。乙的值与 4 不同，只得到格式分。'
  }
  if (second.value === '4/2' || second.value === '4/1' || second.value === '4/0') {
    return '整段比较都读不懂斜杠。第三项只看见甲的 8 和乙的 4，乙多得 5 分。'
  }
  if (second.value === '4e1') return '整段比较读出 40，第三项却只读到 4。两项在给不同的数打分。'
  if (second.value === '5') return '第三项都没给正分。整段比较能读出 5，却读不懂 8/2，乙反而少扣 2 分。'
  if (second.value === '4.0') return '整段比较先比文字。4.0 和 4 写法不同，转成小数后才得到部分分。'
  return '乙和参考答案逐字相同。甲虽然也等于 4，却没有被当成一个完整的数。'
})
</script>

<template>
  <section class="study fraction-rewards" aria-label="两份答案怎样打分">
    <div class="kv question"><b>2 + 2 = ?</b><span>参考答案 <strong>4</strong></span></div>
    <div class="rules" role="group" aria-label="检查规则">
      <button v-for="[rule, label] of [['parts','三项相加'],['lab','Lab63 规则']]"
              type="button" :key="rule" :aria-pressed="mode === rule" @click="mode = rule">{{ label }}</button>
    </div>
    <div class="tools">
      <label>乙的答案
        <select v-model="second">
          <option v-for="row of choices" :key="row.field" :value="row.field">{{ row.field }}</option>
        </select>
      </label>
      <button type="button" @click="second='4/2'; mode='parts'">重来</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="quiet legend">{{ mode === 'lab' ? '下划线标出整段数值检查的范围。' : '下划线标出第三项实际抓到的数字。' }}</div>
      <div class="sheet">
        <div class="line" v-for="r of result.rows" :key="r.name">
          <div class="example">
            <b>{{ r.name }}</b>
            <span class="field" :aria-label="r.field"><span class="read">{{ r.read }}</span>{{ r.rest }}</span>
            <span class="quiet">{{ r.note }}</span>
          </div>
          <div class="parts">
            <span v-for="(value, i) of r.parts" :key="i" class="cell">
              <span class="quiet">{{ result.labels[i] }}</span>
              <b :class="{minus:value<0}">{{ mark(value) }}</b>
            </span>
            <span class="cell total"><span>总分</span><b>{{ mark(r.sum) }}</b></span>
          </div>
        </div>
      </div>
      <div class="result"><b>{{ result.winner }}</b>{{ why }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.fraction-rewards { --ink:#006657; --pen:#a33f1f; }
.dark .fraction-rewards { --ink:#79e7c8; --pen:#ffb38d; }
.question b, .field { font-family:var(--vp-font-family-mono); font-size:1.22em; }
.question strong, .result b { color:var(--ink); }
.rules { margin:.7em 0; display:flex; flex-wrap:wrap; gap:.4em; }
.rules button { min-height:44px; flex:1 0 auto; }
.rules button[aria-pressed=true] { background:var(--ink); border-color:var(--ink); color:var(--vp-c-bg); }
.tools { justify-content:space-between; }
.tools button, .tools select { min-height:44px; }
.tools select { padding:.22em .4em; min-width:4.5em; }
.legend { margin:1em 0 .45em; }
.line { display:grid; grid-template-columns:minmax(7.2em,1fr) minmax(0,1.8fr); gap:.7em; align-items:center;
        border-top:1px solid var(--vp-c-divider); padding:.78em 0; }
.example { display:grid; grid-template-columns:auto 1fr; gap:.22em .65em; align-items:baseline; }
.example .quiet { grid-column:1/-1; }
.field { letter-spacing:.035em; font-weight:650; white-space:nowrap; }
.read { color:var(--ink); border-bottom:.14em solid; background:var(--vp-c-brand-soft); }
.parts { display:flex; align-items:stretch; }
.cell { flex:1; display:grid; gap:.18em; align-content:start; text-align:center; }
.cell .quiet, .total span { font-size:.84em; }
.cell b { font-size:1.09em; line-height:1.4; }
.total { color:var(--ink); border-left:1px solid var(--vp-c-divider); }
.minus { color:var(--pen); }
.result { margin-top:0; border-left:.22em solid var(--ink); }
.result b { margin-right:.65em; }
@container (max-width:30em) {
  .line { grid-template-columns:1fr; }
  .example { display:flex; flex-wrap:wrap; }
  .example .quiet { margin-left:auto; }
}
@container (max-width:15em) {
  .parts { display:grid; grid-template-columns:1fr 1fr; gap:.35em .2em; }
  .cell { display:flex; align-items:baseline; justify-content:space-between; padding:.1em .3em; }
  .total { border:0; background:var(--vp-c-brand-soft); }
}
@media (forced-colors:active) {
  .rules button[aria-pressed=true] { outline:2px solid Highlight; }
}
</style>
