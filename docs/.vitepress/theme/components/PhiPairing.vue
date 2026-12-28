<script setup>
import { computed, ref } from 'vue'
import { experiments, overlapRange, pairedCounts } from '../utils/phi-pairing.mjs'

const names = ['有近邻', '无近邻']
const selected = ref(0)
const groups = computed(() => experiments[selected.value].groups)
const ranges = computed(() => groups.value.map(overlapRange))
const overlap = ref([])
function setEnd(key) {
  overlap.value = ranges.value.map(range => range[key])
}
function select(event) {
  selected.value = Number(event.target.value)
  setEnd('max')
}
setEnd('max')
const rows = computed(() => groups.value.map((group, i) => pairedCounts(group, overlap.value[i])))
const total = computed(() => rows.value[0].changes + rows.value[1].changes)
const sum = field => groups.value[0][field] + groups.value[1][field]
const fields = { both:'两次都对', lost:'对变错', gained:'错变对', neither:'两次都错' }
</script>

<template>
  <section class="pairing" aria-label="通过数固定，试着给两次成绩配对">
    <div class="choices">
      <label>语法树匹配率阈值
        <select :value="selected" @change="select">
          <option v-for="(e,i) in experiments" :key="e.threshold" :value="i">{{ e.threshold }}</option>
        </select>
      </label>
      <div class="ends">
        <button type="button" @click="setEnd('max')">最少翻转</button>
        <button type="button" @click="setEnd('min')">最多翻转</button>
      </div>
    </div>
    <div class="groups">
      <div v-for="([n,a,b],i) in groups" :key="selected + '-' + i" class="group">
        <strong>{{ names[i] }} · {{ n }} 题</strong>
        <div>原来通过 {{ a }} 题，后来通过 {{ b }} 题。</div>
        <label>
          <span>两次都对 <b>{{ overlap[i] }}</b> 题</span>
          <input type="range" v-model.number="overlap[i]" :min="ranges[i].min" :max="ranges[i].max"
            :aria-label="names[i] + '组两次都对的题数'" :aria-valuetext="overlap[i]+' 题'">
        </label>
        <dl>
          <div v-for="(label,field) in fields" :key="field" :class="{ flip: field==='lost'||field==='gained' }">
            <dt>{{ label }}</dt><dd>{{ rows[i][field] }}</dd>
          </div>
        </dl>
      </div>
    </div>
    <div class="answer" aria-live="polite" aria-atomic="true">
      通过数 {{ sum(1) }} → {{ sum(2) }}。两组翻转 {{ rows[0].changes }} + {{ rows[1].changes }} = <strong>{{ total }} 题</strong>。
    </div>
    <small>这里试排的是符合表中数字的情形。原报告没有给出这两组的逐题配对。</small>
  </section>
</template>

<style scoped>
.pairing { border: 1px solid var(--vp-c-divider); border-radius: .65rem; padding: clamp(.65rem,2vw,1.15rem); font-variant-numeric: tabular-nums; }
.choices,.ends { display:flex; flex-wrap:wrap; align-items:center; gap:.45rem; }
.choices { justify-content:space-between; }
.choices label { display:flex; flex-wrap:wrap; align-items:center; gap:.35rem; }
.choices :is(select,button) { border:1px solid var(--vp-c-divider); padding:.3em .55em; color:var(--vp-c-text-1); font:inherit; border-radius:.4rem; background:var(--vp-c-bg); }
.choices select { appearance:auto; }
.choices button:hover { background:var(--vp-c-brand-soft); }
.pairing :focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.groups { display:grid; gap:.8rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr)); margin:.9rem 0; }
.group { background:var(--vp-c-bg-soft); padding:.7rem; border-radius:.45rem; }
.group label { display:grid; gap:.1rem; margin:.55rem 0; }
.group input { width:100%; min-width:0; margin:0; accent-color:var(--vp-c-brand-1); height:1.6rem; }
.pairing dl { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.3rem; margin:0; text-align:center; }
.pairing dl div { padding:.2em; border-radius:.3rem; }
.pairing dd { font-weight:600; margin:0; }
.flip { color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); }
.answer strong { color:var(--vp-c-brand-1); }
.pairing small { display:block; line-height:1.6; margin-top:.35rem; color:var(--vp-c-text-2); }
.pairing :is(select,button,input[type="range"]) { min-height:44px; }
.group > div,.answer { text-wrap:balance; }
.answer strong { white-space:nowrap; }
</style>
