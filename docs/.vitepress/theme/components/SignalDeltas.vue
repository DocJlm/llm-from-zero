<script setup>
import { computed,ref,watch } from 'vue'
import deltas from '../data/signal-deltas.json'
import {seriesFor,indexAt} from '../utils/signal-deltas.mjs'
const props=defineProps({left:{type:String,required:true},right:{type:String,required:true}})
const data=computed(()=>deltas.find(row=>row.left===props.left&&row.right===props.right))
const layer=ref('mel'),ms=ref(0)
const grid=computed(()=>seriesFor(data.value,layer.value))
const position=computed({
  get:()=>indexAt(ms.value,grid.value),
  set:i=>{ms.value=i*grid.value.step}
})
watch(data,()=>{ ms.value=0 })
function change(key){
  layer.value=key
  ms.value=position.value*grid.value.step
}
const unit=computed(()=>layer.value==='mel'?'帧':'位置')
const width=computed(()=>600/grid.value.values.length)
const height=v=>grid.value.peak?120*v/grid.value.peak:0
function move(e){
  const rect=e.currentTarget.getBoundingClientRect()
  position.value=indexAt((e.clientX-rect.left)/rect.width*grid.value.values.length*grid.value.step,grid.value)
}
</script>

<template>
  <section class="signal-deltas" aria-label="逐位置比较两段声音的特征">
    <strong>差异集中在哪个时间位置？</strong>
    <div class="levels" role="group" aria-label="要比较的特征">
      <button type="button" :aria-pressed="layer==='mel'" @click="change('mel')">log-Mel 帧</button>
      <button type="button" :aria-pressed="layer==='encoder'" @click="change('encoder')">末层编码</button>
    </div>
    <p class="hint">每个{{ unit }}对 {{ layer==='mel'?80:384 }} 个数取平均绝对差。图顶代表本图最大差值，换图后刻度会变。</p>
    <div class="scale"><span>本图最大值</span><b>{{ grid.peak.toFixed(8) }}</b></div>
    <svg viewBox="0 0 600 136" aria-hidden="true" @click="move">
      <rect width="600" height="136" fill="var(--vp-c-bg-soft)" />
      <path d="M0,8 H600 M0,68 H600 M0,128 H600" stroke="var(--vp-c-divider)" />
      <rect v-for="(v,i) in grid.values" :key="i" :x="width*i" :y="128-height(v)" :width="width" :height="height(v)" fill="var(--vp-c-brand-1)" opacity=".72"/>
      <line :x1="width*(position+.5)" :x2="width*(position+.5)" y1="0" y2="136" stroke="var(--vp-c-text-1)" stroke-width="2" />
      <circle :cx="width*(position+.5)" :cy="128-height(grid.values[position])" r="5" fill="var(--vp-c-text-1)" />
    </svg>
    <div class="scale"><span>0 ms</span><span>{{ grid.last*grid.step }} ms</span></div>
    <label>选择{{ unit }}（从 0 数）
      <input v-model.number="position" type="range" min="0" :max="grid.last" step="1">
    </label>
    <div class="jumps">
      <button type="button" @click="position=grid.middle">跳到中点</button>
      <button type="button" :disabled="grid.firstPeak===null" @click="position=grid.firstPeak">首个最大值</button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <span class="location">{{ unit }} {{ position }} · {{ position*grid.step }} ms</span>
      <b class="delta">{{ grid.values[position].toFixed(8) }}</b>
    </div>
    <p v-if="!grid.peak" class="equal">在这组存档的显示精度下，所有{{ unit }}的差值都是 0。</p>
    <p class="hint">横轴用下标乘 {{ grid.step }} ms 标示时间。切换到较粗的网格时，取不晚于当前时间的最近位置。</p>
  </section>
</template>

<style scoped>
.signal-deltas { margin:1.2em 0; padding:1em 0; border-block:1px solid var(--vp-c-divider); font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
.levels,.jumps,.result,.scale { display:flex; flex-wrap:wrap; align-items:center; gap:.4em; justify-content:space-between; }
.levels,.jumps { margin:.7em 0; }
button { flex:auto; padding:.3em .55em; border:1px solid var(--vp-c-divider); min-height:44px; border-radius:.45em; background:var(--vp-c-bg-soft); font:inherit; color:inherit; cursor:pointer; }
button[aria-pressed=true] { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); border-color:var(--vp-c-brand-1); }
button:disabled { color:var(--vp-c-text-3); cursor:default; }
:where(input,button):focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
svg { display:block; width:100%; cursor:crosshair; margin-block:.3em; }
label { display:grid; margin-top:1em; }
input { width:100%; min-width:0; min-height:40px; }
.result { padding:.65em; border-radius:.4em; background:var(--vp-c-bg-soft); }
.hint,.scale { font-size:.9em; color:var(--vp-c-text-2); }
</style>
