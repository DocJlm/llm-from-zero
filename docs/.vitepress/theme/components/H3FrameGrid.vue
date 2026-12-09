<script setup>
import { computed, ref } from 'vue'
import { framePlan } from '../utils/h3-frame-grid.mjs'

const request = ref(240)
const row = computed(() => framePlan(request.value))
const assembly = computed(() => row.value.assembly)
const mode = ref('check')
const fixed = [107,108,192,243,244,345,346]
const seconds = frames => (frames/24).toFixed(3).replace(/\.?0+$/, '')
</script>

<template>
  <section class="frame-grid" aria-label="H3 帧数对齐练习">
    <div class="top">
      <b>每秒 24 帧</b>
      <button type="button" class="reset" @click="request=240; mode='check'">复位</button>
    </div>
    <div class="steps">
      <button type="button" aria-label="减少一帧" :disabled="request===1" @click="request--">−</button>
      <div class="readout"><b>{{ request }} 帧</b><small>请求 {{ seconds(request) }} 秒</small></div>
      <button type="button" aria-label="增加一帧" :disabled="request===400" @click="request++">+</button>
    </div>
    <input type="range" aria-label="请求帧数" min="1" max="400" step="1" v-model.number="request" :aria-valuetext="request+' 帧'">
    <div class="quick" role="group" aria-label="直接选择请求帧数">
      <button v-for="n in fixed" :key="n" type="button" :aria-pressed="request===n" @click="request=n">{{ n }}</button>
    </div>
    <div class="paper">
      <div class="key"><span>同一对齐长度的请求</span><b>{{ row.first }} 至 {{ row.aligned }} 帧</b></div>
      <div class="ticks" aria-hidden="true">
        <i v-for="n in (row.aligned-row.first+1)" :key="n"
           :class="{ chosen:n+row.first-1===request, extra:n+row.first-1>request }" />
      </div>
      <div class="legend"><span>实心格为当前请求</span><span>斜纹还差 {{ row.added }} 帧</span></div>
      <div class="result" aria-live="polite" aria-atomic="true">
        <b>{{ row.aligned }} 帧 · {{ seconds(row.aligned) }} 秒</b>
        <strong :class="{failed:row.reason}">{{ row.reason==='short'?'不足 5 秒':row.reason==='long'?'超过 15 秒':'通过时长检查' }}</strong>
      </div>
    </div>
    <div role="group" aria-label="追踪计算" class="modes">
      <button type="button" :aria-pressed="mode==='check'" @click="mode='check'">检查顺序</button>
      <button type="button" :aria-pressed="mode==='chunks'" @click="mode='chunks'">切块与还原</button>
    </div>
    <div v-if="mode==='check'" class="compare">
      <div>直接检查 {{ request }} 帧，会{{ row.rawAllowed?'放行':'拒绝' }}。</div>
      <div>先对齐到 {{ row.aligned }} 帧，再检查会{{ row.reason?'拒绝':'放行' }}。</div>
      <b>{{ row.rawAllowed===!row.reason?'两种顺序在这里结论相同。':'顺序改变了结论。' }}</b>
    </div>
    <div v-else-if="assembly" class="chunks">
      <div><span>补齐编码块</span><b>{{ row.aligned }} + {{ assembly.pad }} = {{ assembly.internal }} 帧</b></div>
      <div><span>拼接后去尾</span><b>{{ assembly.clips }} × 5 − 3 = {{ assembly.latent }} 个位置</b></div>
      <div><span>解码重叠合并</span><b>{{ assembly.decodeCalls }} × 17 + 5 = {{ assembly.restored }} 帧</b></div>
    </div>
    <div v-else class="stop">时长检查已拒绝，这个请求不进入后续切块。</div>
    <small>秒数最多显示三位小数。判定使用整数帧，练习范围为 1 至 400 帧。</small>
  </section>
</template>

<style scoped>
.frame-grid { --ink:#16579c; --warn:#974711; --wash:#dceaf8; font-variant-numeric:tabular-nums; margin:1.6em 0; border:1px solid var(--vp-c-divider); border-top:3px solid var(--ink); padding:0.5em clamp(10px, 3vw, 22px) 1em; overflow-wrap:anywhere; }
.dark .frame-grid { --ink:#95caff; --warn:#ffb476; --wash:#293e53; }
.top,.steps,.key,.legend,.result,.chunks>div { display:flex; justify-content:space-between; align-items:center; gap:.25em .45em; flex-wrap:wrap; }
.top,.result { color:var(--ink); }
button { min-height:44px; border:1px solid var(--vp-c-divider); background:var(--vp-c-bg); font:inherit; color:var(--vp-c-text-1); border-radius:6px; padding:0 .3em; }
button:hover:not(:disabled) { border-color:var(--ink); }
button[aria-pressed=true] { background:var(--ink); color:var(--vp-c-bg); font-weight:600; }
button:disabled { opacity:.45; }
.reset { color:var(--ink); border-color:transparent; }
.steps { display:grid; grid-template-columns:44px minmax(0,1fr) 44px; margin-top:.3em; }
.steps button,.readout b { font-size:1.3em; }
.readout { text-align:center; }
small,.legend { display:block; font-size:.86em; line-height:1.55; color:var(--vp-c-text-2); }
input { width:100%; margin:0; min-height:44px; accent-color:var(--ink); cursor:pointer; }
:is(input,button):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.quick { display:grid; grid-template-columns:repeat(auto-fit,minmax(max(44px,2.9em),1fr)); gap:6px; }
.paper { padding:.85em; margin:1em 0; background:var(--vp-c-bg-soft); }
.ticks { display:flex; gap:3px; padding:.75em 0 .45em; }
.ticks i { flex:1; height:1.65em; background:var(--wash); border-block:1px solid var(--ink); }
.ticks .chosen { background:var(--ink); transform:scaleY(1.28); }
.ticks .extra { background:repeating-linear-gradient(135deg, transparent 0 3px, var(--warn) 3px 5px); border-color:var(--warn); }
.legend { display:flex; }
.result { margin-top:.65em; padding-top:.55em; border-top:1px solid var(--vp-c-divider); }
.failed { color:var(--warn); }
.modes { display:flex; flex-wrap:wrap; gap:6px; }
.modes button { flex:1 1 6em; }
.compare,.chunks,.stop { margin:.85em 0; }
.chunks>div { padding-block:.3em; border-bottom:1px solid var(--vp-c-divider); }
</style>
