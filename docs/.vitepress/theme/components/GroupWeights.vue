<script setup>
import { computed, ref } from 'vue'
import { groupWeights, showWeight } from '../utils/group-weights.mjs'
const choices = ref([...'ABBC'])
const group = computed(() => groupWeights(choices.value.join('')))
</script>

<template>
  <section class="study group-weights" aria-label="同一组回答的四种平均方式">
    <div class="picker">
      <label v-for="(_, i) in choices" :key="i">回答 {{ i + 1 }}
        <select v-model="choices[i]">
          <option value="A">A · 长 2</option>
          <option value="B">B · 长 3</option>
          <option value="C">C · 长 5</option>
        </select>
        <span>居中 <b>{{ group.centered[i].toFixed(2) }}</b></span>
      </label>
    </div>
    <div class="tools">
      <button type="button" @click="choices = [...'ABBC']">还原 ABBC</button>
      <span>奖励均值 {{ group.mean.toFixed(2) }}</span>
    </div>
    <div role="status" aria-atomic="true">
      <p class="summary">{{ choices.join('') }} · 有效 {{ group.tokens }} · 补齐 {{ 20 - group.tokens }}</p>
      <div v-for="row in group.rows" :key="row.label" class="row">
        <strong>{{ row.label }}</strong>
        <span v-for="(name, j) in ['目标值', '对 z_A 的导数', '对 z_B 的导数']" :key="name">
          {{ name }}<b>{{ showWeight(row.sums[j]) }}</b>
        </span>
      </div>
    </div>
    <p class="quiet">只取这一组，保留六位小数。这里最大化目标，导数的符号按上升方向读。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.picker,.row { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.65em; }
.picker { margin-bottom:1em; }
.picker label { display:grid; gap:.25em; font-size:.93em; }
.picker select { width:100%; padding:.3em; }
.picker select,.tools button { min-height:44px; }
.row { border-top:1px solid var(--vp-c-divider); align-items:center; padding:.7em 0; }
.row span { color:var(--vp-c-text-2); font-size:.88em; }
.row b { display:block; font-size:1.1em; color:var(--vp-c-text-1); }
.row span:nth-child(3) b,.picker b { color:var(--mark); }
@container (max-width: 38em) {
  .picker,.row { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .row strong { grid-column:1/-1; }
  .row span:nth-child(2) { grid-column:1/-1; }
}
@container (max-width: 13em) {
  .picker,.row { grid-template-columns:1fr; }
  .picker label,.row span { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:.1em .3em; }
  .picker select { width:auto; }
}
</style>
