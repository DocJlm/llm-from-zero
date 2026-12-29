<script setup>
import { ref, computed } from 'vue'
import { policyChecks } from '../utils/ppo-checks.mjs'
const limit = ref(3)
const target = ref(0.01)
const log = computed(() => policyChecks(limit.value, target.value))
</script>

<template>
  <section class="study ppo-checks" aria-label="逐次查看策略更新前的 KL 检查">
    <div class="tools">
      <label>最多尝试
        <select v-model.number="limit">
          <option v-for="n in [1,2,3]" :key="n" :value="n">{{ n }} 次</option>
        </select>
      </label>
      <label>目标 KL
        <select v-model.number="target">
          <option v-for="n in [0.002,0.01,0.03]" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
    </div>
    <p class="quiet">检查时若 KL 大于 <b class="threshold">{{ log.threshold.toFixed(3) }}</b>，这一次就不更新。</p>
    <ol class="attempts">
      <li v-for="row of log.checks" :key="row.i">
        <b>编号 {{ row.i }}</b>
        <span>检查前 P(A) = {{ row.p }}</span>
        <span>KL = {{ row.value.toFixed(5) }}</span>
        <strong :class="{halt: !row.proceed}">{{ row.proceed ? '通过，执行更新' : '超标，停在这里' }}</strong>
      </li>
    </ol>
    <div class="result" role="status" aria-atomic="true">
      <div class="kv">StopIter<b>{{ log.stopIter }}</b></div>
      <div class="kv">实际更新<b>{{ log.steps }} 次</b></div>
      <div class="kv">最初的熵<b>{{ log.entropy.toFixed(5) }}</b></div>
      <div class="kv">日志 ClipFrac<b>{{ log.clipFraction }}</b></div>
      <div class="kv">日志 KL<b>{{ log.loggedKL.toFixed(5) }}</b></div>
      <div class="kv">最后的 P(A)<b>{{ log.finalP }}</b></div>
      <div class="kv after">事后复算 KL<b>{{ log.finalKL.toFixed(5) }}</b></div>
    </div>
    <div class="quiet">概率由例题给定。事后复算这一行是为对照额外加的。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { justify-content:space-between; }
.ppo-checks select { min-height:44px; }
.ppo-checks .quiet { margin:.65em 0; }
.ppo-checks .attempts { list-style:none; margin:.5em 0; padding:0; display:grid; gap:.5em; grid-template-columns:repeat(auto-fit,minmax(min(100%,12em),1fr)); }
.attempts li { display:grid; gap:.12em; padding:.6em; border:1px solid var(--vp-c-divider); margin:0; border-radius:.5em; }
.attempts strong, .after { color:var(--mark); }
.attempts .halt { color:var(--alt); }
.after { margin-top:.3em; padding-top:.3em; border-top:1px solid var(--vp-c-divider); }
</style>
