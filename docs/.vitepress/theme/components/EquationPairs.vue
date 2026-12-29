<script setup>
import { computed, ref } from 'vue'
import records from '../data/lab65-equations.json'
import { equationPair } from '../utils/equation-pairs.mjs'
const selected = ref(0)
const current = computed(() => equationPair(records, selected.value))
</script>

<template>
  <section class="study equation-pairs" aria-label="Lab65 同一道验证算式在四个检查点上的表现">
    <div class="tools">
      <label>验证题
        <select v-model.number="selected">
          <option v-for="(row,i) in records" :key="row.id" :value="i">{{ row.prompt }}</option>
        </select>
      </label>
      <button type="button" @click="selected = selected ^ 1">切换真假算式</button>
    </div>
    <div role="status" aria-atomic="true">
      <p>标准字符 <b class="gold">{{ current.gold }}</b>，四次都交 <b class="chosen">{{ current.chosen }}</b>。{{ current.gold === current.chosen ? '四次都答对。' : '四次都答错。' }}</p>
      <strong>给标准字符 {{ current.gold }} 的概率</strong>
      <div v-for="point in current.points" :key="point.batch" class="point">
        <div class="kv">
          <span>第 {{ point.batch }} 批</span>
          <span class="quiet">NLL {{ point.loss }}</span>
          <b>{{ point.probability }}</b>
        </div>
        <div class="bar" aria-hidden="true"><i :style="{width:point.probability}" /></div>
      </div>
    </div>
    <p class="quiet">每条满格为 100%。第 0 批是监督训练结束时。这里只看答案字符，暂不计结束符。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools select,.tools button { min-height:44px; }
.tools select { font-family:var(--vp-font-family-mono); }
.point { margin:.7em 0; }
.bar { background:var(--vp-c-divider); margin-top:.28em; height:.65em; border-radius:.2em; }
.bar i { display:block; height:100%; border-radius:inherit; background:var(--mark); }
.point b { color:var(--mark); }
@container (max-width:17em) {
  .point .quiet { order:1; flex-basis:100%; }
}
</style>
