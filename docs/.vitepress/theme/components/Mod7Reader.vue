<script setup>
import { computed, ref, watch } from 'vue'
import data from '../data/mod7-test.json'
import { modes, observe } from '../utils/mod7-reader.mjs'

const index = ref(0)
const count = ref(4)
const mode = ref('clean')
const selected = ref(null)
const revealed = ref(false)
const question = computed(()=>data.questions[index.value])
const result = computed(()=>observe(question.value,count.value,mode.value))
const visible = computed(()=>result.value.visible)
const guessLabel = computed(()=>{
  if (selected.value===null) return '核对答案'
  if (mode.value==='rotate_y') {
    if (selected.value===question.value.answer) return '符合原题'
    if (selected.value===visible.value.target) return '符合眼前的演示'
    return '与原题不符'
  }
  return selected.value===question.value.answer ? '猜对了' : '再算一次'
})
watch([index,count,mode],()=>{ revealed.value=false; selected.value=null })
function changeCount(k) {
  if (k<2) mode.value='clean'
  count.value=k
}
function reset() {
  index.value=0
  count.value=4
  mode.value='clean'
  selected.value=null
  revealed.value=false
}
</script>

<template>
  <section class="mod7" aria-label="模 7 测试题逐题对照">
    <div class="top">
      <strong>测试题 {{ index+1 }} / {{ data.questions.length }}</strong>
      <button type="button" class="plain" @click="reset">复位</button>
    </div>
    <div class="move">
      <button type="button" :disabled="!index" @click="index--">上一题</button>
      <select v-model.number="index" aria-label="选择测试题">
        <option v-for="(row,i) in data.questions" :key="i" :value="i">规则 {{ Math.floor(i/7)+1 }} · 问 {{ row.q }}</option>
      </select>
      <button type="button" :disabled="index===data.questions.length-1" @click="index++">下一题</button>
    </div>
    <div role="group" aria-label="演示条数" class="options">
      <span>演示条数</span>
      <button type="button" v-for="k in [0,1,2,4]" :key="k" :aria-pressed="k===count" @click="changeCount(k)">{{ k }}</button>
    </div>
    <div class="options treatments" role="group" aria-label="怎样给演示">
      <button type="button" v-for="(text,key) in modes" :key="key" :aria-pressed="key===mode"
        :disabled="key!=='clean' && count<2" @click="mode=key">{{ text }}</button>
    </div>
    <div class="slip" aria-live="polite">
      <div v-if="count" class="pairs">
        <span v-for="([x,y],i) in result.pairs" :key="i">{{ x }} → {{ y }}</span>
      </div>
      <div v-else>这一题只给查询，没有演示。</div>
      <div v-if="mode==='rotate_y'" class="note">答案向左挪了一格。原题仍按旧规则判分，下面另查这些演示能否同时成立。</div>
      <div v-else-if="count<2" class="note">给两条或四条演示，才能改变顺序。</div>
      <div class="ask">输入 {{ question.q }}，你猜输出几？</div>
      <div class="guess" role="group" aria-label="选择你的答案">
        <button type="button" v-for="n in 7" :key="n" :aria-pressed="selected===n-1"
          @click="selected=n-1; revealed=true">{{ n-1 }}</button>
      </div>
    </div>
    <button v-if="!revealed" type="button" class="show" @click="revealed=true">直接看五次预测</button>
    <div v-if="revealed" class="answers" aria-live="polite">
      <div class="rule">
        <strong>{{ guessLabel }}</strong>
        按原题，算（{{ question.a }} × {{ question.q }} + {{ question.b }}）除以 7，余数为 <b>{{ question.answer }}</b>。
      </div>
      <div class="compatible">
        <div>每读一条演示，还剩多少条规则？</div>
        <div class="trail" :aria-label="'符合演示的规则数，' + visible.counts.join('，')">
          <span v-for="(n,i) in visible.counts" :key="i"><small v-if="i">→</small>{{ n }}</span>
        </div>
        <div v-if="!visible.outputs.length" class="deduced">没有一条规则能同时满足这些演示，无法据此给出新答案。第 {{ visible.counts.indexOf(0) }} 条让最后一条候选出局。</div>
        <div v-else-if="visible.rule" class="deduced">
          按眼前的演示，算（{{ visible.rule.a }} × {{ question.q }} + {{ visible.rule.b }}）除以 7，余数为 <b>{{ visible.target }}</b>。
          <template v-if="mode==='rotate_y'">{{ visible.target===question.answer?'两条规则不同，这一题的答案却相同。':'这一题的两个答案不同。' }}</template>
        </div>
        <div v-else class="deduced">还不能唯一确定。可能的答案有 {{ visible.outputs.join('、') }}。</div>
      </div>
      <div class="note">排除出现过的答案，还剩 {{ result.remaining.join('、') }}。</div>
      <div class="seeds">
        <div v-for="(r,i) in result.responses" :key="i" :class="{hit:r.hit}">
          <span>种子 {{ data.seeds[i] }}</span>
          <strong>{{ r.value }}</strong>
          <span>{{ r.hit?'答对':'答错' }}</span>
          <span v-if="mode!=='clean'" class="was">{{ r.changed?'原选 '+r.original:'未改' }}</span>
        </div>
      </div>
      <div class="summary">按原题，五次中答对 {{ result.hits }} 次。<template v-if="mode==='rotate_y' && result.visibleHits!==null">按眼前的演示，答对 {{ result.visibleHits }} 次。</template><template v-if="mode!=='clean'">和原顺序相比，有 {{ result.changes }} 次改变选择。</template></div>
    </div>
  </section>
</template>

<style scoped>
.mod7 {
  --ink: #1555a0;
  --hit: #04634d;
  container-type: inline-size;
  margin: 24px 0;
  padding: clamp(12px,4%,22px);
  border: 1px solid var(--vp-c-divider);
  border-top: 3px solid var(--ink);
  font-size: clamp(15px,.94em,19px);
  font-variant-numeric: tabular-nums;
  line-height: 1.65;
}
.dark .mod7 { --ink: #8fcaff; --hit: #6fdfbf; }
.top,.move,.options,.guess,.seeds { display:flex; align-items:center; gap:6px; }
.top { justify-content:space-between; margin-bottom:6px; color:var(--ink); }
button,select { min-height:44px; border:1px solid var(--vp-c-divider); border-radius:6px; background:var(--vp-c-bg); color:var(--vp-c-text-1); font:inherit; }
button { padding:0 8px; }
button:enabled:hover,select:hover { border-color:var(--ink); }
button:disabled { opacity:.5; cursor:default; }
button[aria-pressed=true],button.show { color:white; background:#0758a5; border-color:#0758a5; }
button.plain { color:var(--ink); border-color:transparent; }
:is(button,select):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
select { flex:1; min-width:0; padding:4px; appearance:auto; }
.options { margin-top:12px; }
.options button,.guess button { flex:1; min-width:0; padding:0 2px; }
.options span { margin-right:6px; }
.slip { margin-top:18px; padding:16px 12px; background:var(--vp-c-bg-soft); border-block:1px dashed var(--vp-c-divider); }
.pairs { display:flex; justify-content:center; flex-wrap:wrap; gap:6px 20px; font-size:1.12em; font-weight:600; color:var(--ink); }
.pairs span { white-space:nowrap; }
.ask { text-align:center; font-weight:600; margin:16px 0 10px; }
.show { display:block; margin:16px auto 0; padding-inline:18px; }
.note,.summary,.rule { margin-top:12px; }
.note { color:var(--vp-c-text-2); }
.compatible { margin-top:12px; background:var(--vp-c-bg-soft); padding:12px; border-left:3px solid var(--ink); }
.trail { display:flex; gap:6px; flex-wrap:wrap; margin:6px 0; font-weight:700; color:var(--ink); }
.trail small { margin-right:6px; font-weight:400; color:var(--vp-c-text-2); }
.rule b, .compatible b { color:var(--ink); }
.seeds { margin-top:14px; align-items:stretch; gap:1px; }
.seeds div { flex:1; text-align:center; background:var(--vp-c-bg-soft); padding:9px 0; font-size:.92em; }
.seeds strong { display:block; font-size:1.55em; }
.seeds .hit { color:var(--hit); box-shadow:inset 0 3px var(--hit); }
.was { display:block; color:var(--vp-c-text-2); }
@container (max-width: 370px) {
  .move { display:grid; grid-template-columns:1fr 1fr; }
  select { grid-column:1/-1; grid-row:1; }
  .guess { display:grid; grid-template-columns:repeat(4,1fr); }
  .seeds { display:grid; gap:3px; }
  .seeds div { display:grid; grid-template-columns:1.4fr .65fr 1fr 1fr; text-align:left; align-items:center; padding:4px 9px; }
  .seeds .hit { box-shadow:inset 3px 0 var(--hit); }
  .seeds strong { font-size:1.2em; }
  .treatments { display:grid; grid-template-columns:repeat(2,1fr); }
  .treatments button:first-child { grid-column:1/-1; }
}
</style>
