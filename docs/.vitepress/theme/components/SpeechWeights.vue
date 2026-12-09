<script setup>
import { computed, ref } from 'vue'
import { compareSpeechErrors } from '../utils/speech-weights.mjs'

const basis = ref('language')
const copies = ref(1)
const result = computed(() => compareSpeechErrors(copies.value, basis.value))
const options = [['language','每种语言等权'], ['word','每个词等权']]
function reset() {
  basis.value = 'language'
  copies.value = 1
}
</script>

<template>
  <section class="speech-weights" aria-label="三种语言的词错率">
    <div class="head"><b>三组手算数据</b><button type="button" class="reset" @click="reset">复位</button></div>
    <div class="counts">
      <span>语言</span><span>词数</span><span>A 错误</span><span>B 错误</span>
      <template v-for="row in result.groups" :key="row.name">
        <b>{{ row.name }}</b><span>{{ row.words }}</span><span>{{ row.a }}</span><span>{{ row.b }}</span>
      </template>
    </div>
    <div class="weights" role="group" aria-label="汇总方法">
      <button v-for="[value,name] in options" :key="value" type="button"
        :aria-pressed="basis===value" @click="basis=value">{{ name }}</button>
    </div>
    <div aria-live="polite" aria-atomic="true" class="scores">
      <div v-for="key in ['a','b']" :key="key" class="score">
        <div class="head"><b>{{ key.toUpperCase() }}</b><strong>{{ result[key].percent.toFixed(2) }}%</strong></div>
        <div class="rail" aria-hidden="true"><div :style="{ width: (10*result[key].percent)+'%' }" /></div>
        <div v-if="basis==='language'">（{{ result[key].rates.join('% + ') }}%）÷ 3</div>
        <div v-else>{{ result[key].edits }} 次错误 ÷ {{ result.words }} 个词</div>
      </div>
      <div class="head"><small>条长从 0 到 10%</small><b>{{ result.verdict }}</b></div>
    </div>
    <label class="head">丙组共用几份
      <select v-model.number="copies">
        <option v-for="n in 5" :key="n" :value="n">{{ n }} 份</option>
      </select>
    </label>
    <div class="note">词数按参考文字计算，错误按编辑次数计算。每份丙组有 10 个参考词，重复使用相同记录只改变权重。</div>
  </section>
</template>

<style scoped>
.speech-weights { --a: #1757a4; --b: #9a470c; font-variant-numeric: tabular-nums; margin: 1.5rem 0; padding: 0.6em clamp(10px, 3vw, 22px) 1.1em; border: 1px solid var(--vp-c-divider); border-top: 3px solid var(--a); overflow-wrap: anywhere; }
.dark .speech-weights { --a: #8ec3ff; --b: #ffb575; }
.head,.weights { display:flex; align-items:center; justify-content:space-between; gap:6px; flex-wrap:wrap; }
button,select { padding: 0.25em 0.55em; min-height:44px; font:inherit; color: var(--vp-c-text-1); background:var(--vp-c-bg); border-radius:6px; border:1px solid var(--vp-c-divider); }
button:hover,select:hover { border-color: var(--a); }
button:focus-visible,select:focus-visible { outline: 2px solid var(--a); outline-offset:2px; }
.reset { color:var(--a); border-color:transparent; }
.counts { display:grid; grid-template-columns: 0.65fr repeat(3,1fr); margin:0.3em 0 1em; text-align:center; }
.counts > * { border-bottom:1px solid var(--vp-c-divider); min-width:0; padding:0.3em 1px; }
.counts > :nth-child(-n+4),small,.note { font-size:0.88em; color:var(--vp-c-text-2); }
.counts > :nth-child(4n+3) { color:var(--a); }
.counts > :nth-child(4n+4) { color:var(--b); }
.weights button { flex:1 1 8em; }
.weights button[aria-pressed="true"] { background:var(--a); border-color:var(--a); color:var(--vp-c-bg); font-weight:600; }
.scores { margin:0.8em 0; background:var(--vp-c-bg-soft); padding:0.65em 0.75em; }
.score { margin-bottom:0.6em; }
.score .head { color:var(--a); font-size:1.1em; }
.score + .score .head { color:var(--b); }
.rail { background:var(--vp-c-divider); height:7px; margin:0.3em 0; }
.rail div { background:var(--a); height:100%; }
.score + .score .rail div { background:var(--b); }
.note { margin-top:0.45em; }
</style>
