<script setup>
import { ref, computed } from 'vue'
import inventory from '../data/music3-weights.json'
import { storageTotals } from '../utils/weight-bytes.mjs'

const rows = inventory.components
const selected = ref(['transformer'])
const summary = computed(()=>storageTotals(rows,selected.value))
const comma = x=>String(x).replace(/\B(?=(\d{3})+(?!\d))/g, ',')
const gib = bytes=>(bytes / 2**30).toFixed(3)
const presets = [
  ['仅看主干',['transformer']],
  ['仅看语言模型',['language_model']],
  ['五项全选',rows.map(row=>row.key)]
]
const current = keys=>selected.value.length===keys.length && keys.every(k=>selected.value.includes(k))
</script>

<template>
  <section class="storage" aria-label="按组件核对文件大小">
    <div class="presets" role="group" aria-label="选择统计范围">
      <button v-for="[name,keys] in presets" :key="name" type="button" :aria-pressed="current(keys)" @click="selected=keys.slice()">{{ name }}</button>
    </div>
    <div class="entries" role="group" aria-label="纳入计算的组件">
      <label v-for="row in rows" :key="row.key">
        <input type="checkbox" v-model="selected" :value="row.key" :aria-label="row.label">
        <span>{{ row.label }}<small>{{ row.files }} 个文件 · {{ row.dtype }}</small></span>
        <b>{{ gib(row.payload) }} GiB</b>
      </label>
    </div>
    <div class="ledger" aria-live="polite" aria-atomic="true">
      <div class="caption">{{ summary.files }} 个文件 · {{ comma(summary.tensors) }} 个张量</div>
      <div class="number">{{ comma(summary.elements) }} <span>个元素</span></div>
      <div class="breakdown" aria-hidden="true">
        <i :style="{width:(100*summary.bf16/(summary.payload||1))+'%'}" />
        <i :style="{width:(100*summary.f32/(summary.payload||1))+'%'}" />
      </div>
      <div class="types"><b>BF16 · {{ gib(summary.bf16) }} GiB</b><b>F32 · {{ gib(summary.f32) }} GiB</b></div>
      <div class="line"><span>数据区</span><span>{{ comma(summary.payload) }} 字节</span></div>
      <div class="line"><span>长度字段和文件头</span><span>+ {{ comma(summary.header) }} 字节</span></div>
      <div class="line grand"><b>文件合计</b><b>{{ comma(summary.bytes) }} 字节</b></div>
      <div class="line"><span>仅数据区，假设每项两字节</span><span>{{ gib(summary.twoBytes) }} GiB</span></div>
    </div>
    <small>上方各行只显示数据区。汇总先加原始字节，再按 1 GiB = 1,073,741,824 字节换算。没有选中组件时合计为零。</small>
  </section>
</template>

<style scoped>
.storage { --primary:#16549b; --second:#914513; margin:1.5em 0; border:1px solid var(--vp-c-divider); border-top:3px solid var(--primary); padding:clamp(10px,3vw,20px); font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
.dark .storage { --primary:#94c9ff; --second:#ffbb80; }
.presets,.types,.line { display:flex; gap:.2em .5em; flex-wrap:wrap; justify-content:space-between; align-items:center; }
.presets { gap:6px; }
button { background:var(--vp-c-bg); color:var(--vp-c-text-1); border:1px solid var(--vp-c-divider); border-radius:6px; padding:.25em; min-height:44px; flex:1 1 8em; font:inherit; }
button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--primary); font-weight:bold; }
button:hover { border-color:var(--primary); }
:is(button,input):focus-visible { outline:2px solid var(--primary); outline-offset:2px; }
.entries { margin:.65em 0; }
.entries label { display:grid; grid-template-columns:1.1em minmax(0,1fr) auto; gap:.25em .55em; align-items:center; min-height:48px; border-bottom:1px solid var(--vp-c-divider); cursor:pointer; padding:.45em .2em; line-height:1.5; }
input { width:1em; height:1em; margin:0; accent-color:var(--primary); }
.entries b { font-size:.9em; }
small,.caption { display:block; color:var(--vp-c-text-2); font-size:.86em; line-height:1.5; }
.ledger { background:var(--vp-c-bg-soft); padding:.75em; margin:.8em 0; }
.number { font-weight:700; font-size:1.2em; margin:.35em 0; }
.number span { font-size:.8em; }
.breakdown { display:flex; width:100%; height:12px; background:var(--vp-c-divider); }
.breakdown i { background:var(--primary); }
.breakdown i + i { background:var(--second); }
.types { margin:.2em 0 .65em; color:var(--primary); font-size:.88em; }
.types b + b { color:var(--second); }
.line { padding:.4em 0; line-height:1.55; }
.grand { padding:.6em 0; border-block:1px solid var(--vp-c-divider); }
@media (max-width:440px) {
  .entries label { grid-template-columns:1.1em minmax(0,1fr); }
  .entries b { grid-column:2; }
  .entries input { grid-row:1/3; }
}
</style>
