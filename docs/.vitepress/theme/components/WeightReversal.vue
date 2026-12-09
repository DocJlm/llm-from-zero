<script setup>
import { computed, ref } from 'vue'
import { compareBinary } from '../utils/research-question.mjs'
import examples from '../data/research-question-examples.json'

const first = ref('11000000')
const second = ref('00001110')
const result = computed(() => compareBinary(examples.input, first.value, second.value))
const totals = computed(() => [
  { label:'八道题等权', score:result.value.question },
  { label:'三份材料等权', score:result.value.parent }
])
const sign = x => x==='0' ? '平手' : x.startsWith('-') ? 'A 领先' : 'B 领先'
const signed = x => String(x)==='0' ? '0' : String(x).startsWith('-') ? '−'+String(x).slice(1) : '+'+x
function flip (index, key) {
  const bits = key==='A' ? first : second
  const values = [...bits.value]
  values[index] = values[index]==='1' ? '0' : '1'
  bits.value = values.join('')
}
function setPair (a,b) {
  first.value=a
  second.value=b
}
</script>

<template>
  <section class="reversal" aria-label="编辑八题结果" :data-pair="first+'|'+second">
    <div class="title">
      <b>同一份答卷，谁领先？</b>
      <button type="button" @click="setPair('11000000','00001110')">复位</button>
    </div>
    <div class="scores" aria-live="polite" aria-atomic="true">
      <div v-for="item in totals" :key="item.label" :class="{negative:item.score.startsWith('-'),flat:item.score==='0'}">
        <span>{{ item.label }}</span>
        <strong>{{ signed(item.score) }}</strong>
        <b>{{ sign(item.score) }}</b>
      </div>
    </div>
    <div class="verdict" role="status">{{ result.reversed ? '两种算法选出了不同的领先方。' : sign(result.question)===sign(result.parent) ? '两种算法的判断一致。' : '一种算法算出平手，另一种有领先方。' }}</div>
    <div class="legend">点击 0 或 1 改一格。1 表示成功，0 表示完成但未成功。差值都按 B 减 A 计算。</div>
    <div class="grid head"><span>材料</span><span>题号</span><span>A</span><span>B</span><span>差值</span></div>
    <div class="grid body" v-for="parent in result.parents" :key="parent.id">
      <div class="parent" :style="{gridRow:'span '+parent.questions}">
        <b>{{ parent.id }}</b>
        <span>平均差</span>
        <strong>{{ signed(parent.difference) }}</strong>
      </div>
      <template v-for="row in result.rows.filter(r=>r.parent_id===parent.id)" :key="row.question_id">
        <span>{{ row.question_id }}</span>
        <button v-for="key in ['A','B']" :key="key" type="button"
                :aria-label="row.question_id+' 条件 '+key+' 成功'" :aria-pressed="row[key].success"
                @click="flip(Number(row.question_id.slice(1))-1,key)">
          {{ row[key].success ? 1 : 0 }}
        </button>
        <strong class="delta">{{ signed(row.difference) }}</strong>
      </template>
    </div>
    <div class="tools">
      <button type="button" @click="setPair(second,first)">交换 A 和 B</button>
      <button type="button" @click="setPair('00000000','00000000')">全部置零</button>
    </div>
    <div class="sequence">复算用的两行数字，按 Q1 到 Q8 排列</div>
    <div class="bits"><span>A {{ first }}</span><span>B {{ second }}</span></div>
  </section>
</template>

<style scoped>
.reversal{--blue:#175c92;--orange:#99461b;--tint:#e6f1fb;--warm:#fceee4;margin:24px 0;padding:clamp(12px,3vw,23px);border:1px solid var(--vp-c-divider);border-top:3px solid var(--blue);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:15px;line-height:1.5;font-variant-numeric:tabular-nums}
.dark .reversal{--blue:#a8d5ff;--orange:#ffc9a5;--tint:#1c344c;--warm:#492d20}
.title,.tools,.bits{display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap}
.title b{font-size:1.12em}
button{min-height:42px;background:var(--vp-c-bg);padding:6px 10px;border:1px solid var(--vp-c-divider);border-radius:5px;color:var(--vp-c-text-1);font-size:14px}
button:hover{border-color:var(--blue)}
button:focus-visible{outline:3px solid var(--blue);outline-offset:1px}
.title button{border:0;color:var(--blue)}
.scores{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;text-align:center;margin:12px 0}
.scores>div{display:flex;align-items:center;flex-direction:column;padding:12px 4px;border-radius:5px;color:var(--blue);background:var(--tint)}
.scores .negative{background:var(--warm);color:var(--orange)}
.scores .flat{color:var(--vp-c-text-1);background:var(--vp-c-bg-soft)}
.scores strong{font:650 clamp(22px,5vw,30px)/1.5 var(--vp-font-family-mono)}
.scores span,.scores b,.grid.head,.legend,.verdict{font-size:14px}
.verdict{text-align:center;font-weight:600}
.legend,.sequence{margin:16px 0 8px;color:var(--vp-c-text-2)}
.grid{display:grid;grid-template-columns:1.25fr .85fr 1fr 1fr .85fr;align-items:center;justify-items:stretch;gap:5px;text-align:center}
.grid.head{padding:8px 0;color:var(--vp-c-text-2)}
.grid.body{border-block-start:1px solid var(--vp-c-divider);padding:7px 0}
.parent{display:flex;flex-direction:column;align-self:stretch;justify-content:center;background:var(--vp-c-bg-soft);border-radius:4px}
.parent span,.sequence{font-size:12px;color:var(--vp-c-text-2)}
.grid strong,.bits{font:600 14px/1.6 var(--vp-font-family-mono)}
.grid button{font-size:16px;min-height:44px}
.grid button[aria-pressed="true"]{background:var(--blue);color:var(--vp-c-bg);border-color:var(--blue);font-weight:700}
.tools{padding-top:10px;border-top:1px solid var(--vp-c-divider)}
@media(max-width:450px){.grid{gap:4px}.title b{font-size:16px}.scores span,.scores b,.bits{font-size:13px}.tools button{padding:8px;font-size:13px}}
</style>
