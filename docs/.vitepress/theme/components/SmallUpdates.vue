<script setup>
import { computed, ref } from 'vue'
import { smallUpdates } from '../utils/small-updates.mjs'

const format = ref('FP16')
const direction = ref(-1)
const units = ref(1)
const step = ref(2)
const trail = computed(() => smallUpdates(format.value,direction.value,units.value))
const point = computed(() => trail.value.rows[step.value])
const offset = n => n > 0 ? '+' + n : String(n)
const weight = n => String(1 + n / 8192)
const tracks = [
  ['direct', '甲 · 每步直接写回'],
  ['master', '乙 · FP32 主权重'],
  ['copy', '乙 · 低精度副本']
]
</script>

<template>
  <section class="study small-updates" aria-label="小更新写回实验">
    <div class="options">
      <div role="group" aria-label="写回格式">
        <button type="button" v-for="f in ['FP16','BF16']" :key="f"
                :aria-pressed="format === f" @click="format=f">{{ f }}</button>
      </div>
      <div role="group" aria-label="更新方向">
        <button type="button" v-for="d in [-1,1]" :key="d"
                :aria-pressed="direction === d" @click="direction=d">{{ d > 0 ? '加上' : '减去' }}</button>
      </div>
      <div role="group" aria-label="每步改变量">
        <button type="button" v-for="u in [1,4]" :key="u"
                :aria-pressed="units === u" @click="units=u">{{ u }} 份</button>
      </div>
    </div>
    <p class="quiet">1 份等于 1/8192。沿此方向，从 1 走到相邻的 {{ format }} 数需要 <b>{{ trail.gap }}</b> 份。</p>
    <div class="steps" role="group" aria-label="查看第几步">
      <button type="button" v-for="r of trail.rows" :key="r.step"
              :aria-pressed="r.step === step" @click="step=r.step">{{ r.step }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="kv"><strong>第 {{ step }} 步</strong><span>右侧是相对 1 的变化</span></p>
      <div class="line" v-for="[key,name] of tracks" :key="key">
        <span>{{ name }}</span>
        <div class="kv"><b>{{ weight(point[key]) }}</b><span>{{ offset(point[key]) }} 份</span></div>
      </div>
      <div class="result" v-if="point.tie">
        主权重正好在两格中间。副本选偶数格，落在第 {{ Math.abs(point.copy) / trail.gap }} 格。
      </div>
      <div class="result" v-else-if="point.master === point.copy">主权重正好落在格点上，副本能精确写下它。</div>
      <div class="result" v-else>副本取最近的格点。下一步乙仍从 {{ weight(point.master) }} 开始。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.options { display:flex; gap:.55em; flex-wrap:wrap; }
.options div { flex:1 1 9em; display:grid; grid-template-columns:1fr 1fr; gap:.3em; }
.steps { display:grid; gap:.3em; grid-template-columns:repeat(9,minmax(0,1fr)); }
.study button { min-height:44px; padding:.3em .1em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.line { display:grid; grid-template-columns:1fr 1.6fr; gap:.35em; padding:.45em 0; border-top:1px solid var(--vp-c-divider); }
.line .kv span { color:var(--mark); font-weight:600; }
.line:nth-of-type(2) .kv span { color:var(--alt); }
@container (max-width:31em) {
  .steps { grid-template-columns:repeat(3,minmax(0,1fr)); }
  .line { display:block; }
}
</style>
