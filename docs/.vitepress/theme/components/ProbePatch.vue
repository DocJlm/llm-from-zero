<script setup>
import { computed, ref } from 'vue'
import { patchState } from '../utils/probe-patch.mjs'
const h = ref([-1,-1,-1])
const row = computed(()=>patchState(h.value))
</script>

<template>
  <section class="study probe-patch" aria-label="操作三个坐标，重新计算读出">
    <strong>替代题的正确选项是 B</strong>
    <div class="quiet">选 −1 保留原值，选 0 做零消融，选 1 取参考值。</div>
    <div class="controls">
      <div v-for="(name,i) in ['a','b','c']" :key="name" role="group" :aria-label="'坐标 '+name">
        <b>{{ name }}</b>
        <button v-for="v in [-1,0,1]" :key="v" type="button" :aria-pressed="h[i]===v" @click="h[i]=v">{{ v }}</button>
      </div>
    </div>
    <div role="status" aria-atomic="true">
      <div class="equation">2 × ({{ h[0] }}) + ({{ h[1] }}) = {{ row.delta }}</div>
      <div class="axis" aria-hidden="true">
        <i v-for="v in [-3,-2,-1,0,1,2,3]" :key="v" :class="{ current:v===row.delta }">{{ v }}</i>
      </div>
      <div class="ends"><span>B 领先</span><span>平局</span><span>A 领先</span></div>
      <div class="result">
        <div class="kv">当前判决 <b>{{ row.leader }}</b></div>
        <div class="kv">相对替代基线 <b>{{ row.change?'+'+row.change:'0' }}</b></div>
        <div class="kv">恢复比 <b>{{ row.recovery }}</b></div>
        <div class="kv">原网络可产生 <b>{{ row.natural?'是':'否' }}</b></div>
        <div class="kv">与参考状态相同 <b>{{ row.reference?'是':'否' }}</b></div>
      </div>
      <div class="quiet">{{ row.natural?'原网络能产生这个状态。':'原网络要求 a 和 b 相等，且三个值都只能是 1 或 −1。' }}{{ row.leader==='B'?'替代题仍选对了。':'替代题需要 B 严格领先，当前不满足。' }}</div>
    </div>
    <button class="reset" type="button" @click="h=[-1,-1,-1]">恢复替代状态</button>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.controls { margin:.8em 0; }
.controls>div { display:grid; align-items:center; gap:.35em; grid-template-columns:1.2em repeat(3,1fr); margin-bottom:.3em; }
.study button { min-height:44px; }
.study button[aria-pressed=true],.current { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.axis { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); background:var(--tint); margin:.4em 0 .2em; }
.axis i { text-align:center; font-style:normal; padding:.2em 0; }
.ends { display:grid; grid-template-columns:repeat(3,1fr); text-align:center; font-size:.9em; }
.ends span:first-child { text-align:left; }
.ends span:last-child { text-align:right; }
.equation { color:var(--mark); font-weight:600; }
.reset,.quiet { margin-top:.6em; }
</style>
