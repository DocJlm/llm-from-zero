<script setup>
import { computed, ref } from 'vue'
import { bandwidths, capacities, ms, serialRoofline } from '../utils/serial-roofline.mjs'
const peak = ref(2)
const bandwidth = ref(100)
const model = computed(() => serialRoofline(peak.value, bandwidth.value))
const width = t => 100 * t / model.value.scale + '%'
function reset() {
  peak.value = 2
  bandwidth.value = 100
}
</script>

<template>
  <section class="study bounds-lab" aria-label="严格先后执行的两个阶段">
    <div class="tools">
      <label>计算上界
        <select v-model.number="peak">
          <option v-for="n in capacities" :key="n" :value="n">{{ n }} TFLOP/s</option>
        </select>
      </label>
      <label>带宽上界
        <select v-model.number="bandwidth">
          <option v-for="n in bandwidths" :key="n" :value="n">{{ n }} GB/s</option>
        </select>
      </label>
      <button type="button" @click="reset">还原</button>
    </div>
    <p class="quiet">两段共用同一把尺。每条满格代表 {{ ms(model.scale) }}，条形只比较时间下界。</p>
    <div role="status" aria-atomic="true">
      <div v-for="r in model.rows" :key="r.name" class="stage">
        <div class="kv">
          <strong>阶段 {{ r.name }}</strong>
          <span>{{ r.compute === r.transfer ? '两项相等' : r.compute > r.transfer ? '计算项更长' : '搬运项更长' }}</span>
        </div>
        <div v-for="[name,amount] in [['计算',r.compute],['搬运',r.transfer]]" :key="name" class="term">
          <span>{{ name }}</span><i aria-hidden="true"><i :style="{width:width(amount)}" /></i>
          <b>{{ ms(amount) }}</b>
        </div>
      </div>
      <div class="result">
        <div class="kv">先分段，再相加<b>{{ ms(model.serial) }}</b></div>
        <div class="kv">先合并，再取较大项<b>{{ ms(model.pooled) }}</b></div>
        <div class="kv">下界相差<b>{{ ms(model.gap) }}</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools select,.tools button { min-height:44px; }
.stage { border-top:1px solid var(--vp-c-divider); padding:.65em 0; }
.term { display:grid; grid-template-columns:auto minmax(0,1fr) 6em; gap:.55em; align-items:center; margin:.25em 0; }
.term b { font-size:.92em; text-align:right; }
.term i { display:block; height:.7em; background:var(--vp-c-divider); border-radius:.15em; }
.term i i { background:var(--mark); }
.term:last-child i i { background:var(--alt); }
.result .kv:last-child { border-top:1px solid var(--vp-c-divider); padding-top:.35em; margin-top:.35em; }
@container (max-width: 17em) {
  .term { grid-template-columns:1fr auto; gap:.15em; }
  .term > i { grid-area:2/1/3/-1; margin-bottom:.3em; }
  .result .kv { display:grid; gap:.05em; }
}
</style>
