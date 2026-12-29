<script setup>
import { computed, ref } from 'vue'
import { compareOutputs, samples } from '../utils/quantized-output.mjs'
const sample = ref(0)
const row = ref(0)
const data = computed(()=>compareOutputs(sample.value,row.value))
</script>

<template>
  <section class="study quantized-output" aria-label="输入变化与量化后的输出">
    <div class="picks" role="group" aria-label="选择输入">
      <button type="button" v-for="(name,i) in samples" :key="i"
              :aria-pressed="sample===i" @click="sample=i">{{ name }}</button>
    </div>
    <div class="rows" role="group" aria-label="选择输出行">
      <button type="button" v-for="n in 2" :key="n" :aria-pressed="row===n-1" @click="row=n-1">第 {{ n }} 行</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">输入 <b>[{{ data.input.join(', ') }}]</b></div>
      <div class="kv">原始输出 <b>{{ data.original }}</b></div>
      <div class="quiet">每格是该列权重误差乘上输入后的贡献，单位都是 1/28。先看符号，再把四格相加。</div>
      <div class="path" v-for="(p,i) in data.paths" :key="i">
        <div class="kv"><strong>{{ i?'逐行':'逐张量' }}</strong><span>尺度 {{ p.step }}</span></div>
        <div class="terms">
          <b v-for="(n,j) in p.terms" :key="j" :class="{neg:n<0,pos:n>0}">{{ n>0?'+':'' }}{{ n }}</b>
        </div>
        <div class="kv">输出误差 <b>{{ p.error }}</b></div>
        <div class="kv">还原后的输出 <b>{{ p.output }}</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.picks,.rows,.terms { display:grid; gap:.4em; margin:.45em 0; }
.picks { grid-template-columns:1fr 1fr 1.3fr; }
.rows { grid-template-columns:1fr 1fr; margin-bottom:.8em; }
.study button { min-height:44px; padding:.3em .08em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.quiet { margin-top:.6em; }
.path { margin-top:.8em; border-top:1px solid var(--vp-c-divider); padding-top:.55em; }
.terms { grid-template-columns:repeat(4,minmax(0,1fr)); }
.terms b { text-align:center; padding:.2em; background:var(--tint); border-radius:.2em; }
.neg { color:var(--alt); }
.pos { color:var(--mark); }
</style>
