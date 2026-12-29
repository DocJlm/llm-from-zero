<script setup>
import { computed, ref } from 'vue'
import { capacities, limits, trainingBudget, formatBytes } from '../utils/training-budget.mjs'

const capacity = ref(3)
const time = ref(0)
const choice = computed(() => trainingBudget(capacity.value,time.value))
</script>

<template>
  <section class="study training-budget" aria-label="按两项限制选训练方案">
    <strong>每台设备的容量上限</strong>
    <div class="caps" role="group" aria-label="容量上限">
      <button type="button" v-for="(n,i) of capacities" :key="n"
              :aria-pressed="capacity===i" @click="capacity=i">{{ formatBytes(n) }}</button>
    </div>
    <strong>整份工作的时间上限</strong>
    <div class="times" role="group" aria-label="时间上限">
      <button type="button" v-for="(v,i) of limits" :key="i"
              :aria-pressed="time===i" @click="time=i">{{ v.max }} {{ v.unit }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div v-for="r of choice.rows" :key="r.name" class="plan">
        <div class="kv"><strong>{{ r.name }} · {{ r.seconds }} 秒结束</strong>
          <b :class="{ fail: !r.fits }">{{ r.fits ? '符合' : '超出' }}</b>
        </div>
        <div class="kv">
          <span :class="{ fail: r.margin < 0 }">{{ r.margin < 0 ? '缺 ' : r.margin ? '余 ' : '' }}{{ r.margin ? formatBytes(Math.abs(r.margin)) : '刚好放下' }}</span>
          <span :class="{ fail: r.time > limits[time].max }">{{ r.time }} / {{ limits[time].max }} {{ limits[time].unit }}</span>
        </div>
      </div>
      <div class="result">{{ choice.fastest ? '符合条件且最早结束的是 '+choice.fastest : '三种方案都超出预算' }}</div>
    </div>
    <div class="quiet">同样做 10 次更新。时间取自本题假设。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.caps,.times { display:flex; flex-wrap:wrap; gap:.4em; margin:.5em 0 1em; }
.study button { min-height:44px; padding:.3em .55em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.plan { padding:.5em 0; border-top:1px solid var(--vp-c-divider); }
.plan b { color:var(--mark); }
.plan .fail { color:#9c3a0d; }
.dark .plan .fail { color:#ffba95; }
.result { font-weight:600; }
.quiet { margin-top:.5em; }
</style>
