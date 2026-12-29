<script setup>
import { computed, ref } from 'vue'
import { stages, metrics, compareStages } from '../utils/reasoning-stages.mjs'
const left = ref('Dev2')
const right = ref('Dev3')
const result = computed(() => compareStages(left.value, right.value))
function swap() {
  const saved = left.value
  left.value = right.value
  right.value = saved
}
const change = n => (n > 0 ? '+' : '') + (n / 10).toFixed(1)
</script>

<template>
  <section class="study reasoning-stages" aria-label="对照 R1 的训练起点和论文成绩">
    <div class="tools">
      <label>左列
        <select v-model="left">
          <option v-for="s in stages" :key="s.name">{{ s.name }}</option>
        </select>
      </label>
      <label>右列
        <select v-model="right">
          <option v-for="s in stages" :key="s.name">{{ s.name }}</option>
        </select>
      </label>
      <button type="button" @click="swap">交换两列</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="origins">
        <div v-for="(s,i) of [result.left,result.right]" :key="i">
          <strong>{{ s.name }}</strong>
          <span>起始权重 <b>{{ s.from }}</b></span>
          <span>{{ s.signal }}</span>
        </div>
      </div>
      <p class="relation">{{ result.text }}</p>
      <p class="quiet">右列减左列，单位为百分点。正负只表示差值方向。</p>
      <div v-for="(metric,i) of metrics" :key="metric" class="metric">
        <span>{{ metric }}</span>
        <span>{{ (result.right.scores[i]/10).toFixed(1) }} − {{ (result.left.scores[i]/10).toFixed(1) }}</span>
        <b>{{ change(result.changes[i]) }}</b>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools select,.tools button { min-height:44px; }
.origins { display:grid; grid-template-columns:1fr 1fr; gap:.6em; margin-top:.8em; }
.origins div { display:grid; align-content:start; gap:.25em; padding:.6em; background:var(--tint); }
.origins span { font-size:.92em; }
.origins strong,.metric b { color:var(--mark); }
.metric { padding:.45em 0; border-top:1px solid var(--vp-c-divider); display:grid; gap:.2em .5em; grid-template-columns:1fr auto 4em; }
.metric b { text-align:right; }
@container (max-width:31em) {
  .origins { grid-template-columns:minmax(0,1fr); }
  .metric { grid-template-columns:1fr auto; }
  .metric span:first-child { grid-column:1/-1; }
}
</style>
