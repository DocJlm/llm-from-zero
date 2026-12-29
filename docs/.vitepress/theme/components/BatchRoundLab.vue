<script setup>
import { computed, ref } from 'vue'
import { reservationRounds } from '../utils/batch-reservations.mjs'

const mode = ref('continuous')
const capacity = ref(12)
const round = ref(2)
const frames = computed(()=>reservationRounds(mode.value,capacity.value))
const info = computed(()=>frames.value[round.value-1])
function configure(nextMode,nextCapacity) {
  const limit=reservationRounds(nextMode,nextCapacity).length
  round.value=Math.min(round.value,limit)
  mode.value=nextMode
  capacity.value=nextCapacity
}
</script>

<template>
  <section class="study batch-round" aria-label="逐轮观察三条请求">
    <strong>C 在哪一轮开始？</strong>
    <label class="kv">接纳规则
      <select :value="mode" @change="configure($event.target.value,capacity)">
        <option value="continuous">按轮接纳</option>
        <option value="locked">锁住整批</option>
      </select>
    </label>
    <div class="pair caps" role="group" aria-label="预留容量">
      <button v-for="n in [12,10]" :key="n" type="button"
              :aria-pressed="capacity===n" @click="configure(mode,n)">{{ n }} 槽</button>
    </div>
    <label>
      <span class="kv"><strong>查看第 <output>{{ round }}</output> 轮</strong><span>共 {{ frames.length }} 轮</span></span>
      <input type="range" min="1" :max="frames.length" step="1" v-model.number="round" aria-label="查看轮次">
    </label>
    <div role="status" aria-atomic="true">
      <div class="requests">
        <div v-for="r in info.rows" :key="r.id" :class="{active:r.input>0}">
          <strong>{{ r.id }} · {{ r.status }}</strong>
          <span>本轮输入 {{ r.input }}</span><span>累计输出 {{ r.output }}</span><span>已处理位置 {{ r.cached }}</span>
        </div>
      </div>
      <div class="waiting" v-if="info.wait">C 在等 · {{ info.wait }}</div>
      <div class="result">
        <div class="kv">本轮输入行的边界 <b>[{{ info.offsets.join(', ') }}]</b></div>
        <div class="kv">执行时预留 <b>{{ info.before }} + {{ info.added }} = {{ info.before + info.added }}</b></div>
        <div class="kv">本轮释放 <b>{{ info.freed }}</b></div>
        <div class="kv">下一轮前可分配 <b>{{ capacity - info.reserved }} / {{ capacity }} 槽</b></div>
      </div>
    </div>
    <div class="quiet">预留按提示与输出上限之和计算。请求完成后，仍显示它处理过多少位置，已释放的槽不再计入预留。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.pair,.requests { display:grid; gap:.4em; margin:.45em 0 .65em; }
.pair { grid-template-columns:repeat(2,minmax(0,1fr)); }
.study label { margin-top:.6em; }
.study select { min-height:44px; }
.study input { display:block; width:100%; height:44px; margin:0; accent-color:var(--mark); cursor:pointer; }
.study input:focus-visible { outline:2px solid var(--mark); outline-offset:1px; }
.study button { padding:.3em .08em; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.requests { grid-template-columns:repeat(3,minmax(0,1fr)); }
.requests>div { border-top:3px solid var(--vp-c-divider); display:grid; padding:.5em .15em; }
.requests .active { border-color:var(--mark); }
.active strong { color:var(--mark); }
.waiting { color:var(--alt); font-weight:600; }
.quiet { margin-top:.7em; }
@container(max-width:29em) {
  .requests { grid-template-columns:1fr; }
  .requests>div { grid-template-columns:repeat(2,minmax(0,1fr)); align-items:center; font-size:.92em; gap:.12em .25em; }
}
</style>
