<script setup>
import { ref, computed } from 'vue'
import { prefixGradient, describeStep } from '../utils/prefix-gradient.mjs'

const percent=ref(58)
const kind=ref('KL')
const state=computed(()=>prefixGradient(percent.value,kind.value))
</script>

<template>
  <section class="study prefix-gradient" aria-label="改变学生第一步的分数">
    <div class="toggle" role="group" aria-label="匹配目标">
      <button type="button" :aria-pressed="kind==='KL'" @click="kind='KL'">前向 KL</button>
      <button type="button" :aria-pressed="kind==='CE'" @click="kind='CE'">软交叉熵</button>
    </div>
    <label>
      学生第一步选 A 的概率 <b>{{ percent }}%</b>
      <input v-model.number="percent" min="1" max="99" type="range" step="1">
    </label>
    <div class="shortcuts">
      <button v-for="n in [40,58,60,80]" :key="n" type="button" @click="percent = n">{{ n }}%</button>
    </div>
    <div class="tree">
      <div v-for="(letter,i) in ['A','B']" :key="letter">
        <div class="kv"><b>走到 {{ letter }} 后</b><span>{{ i?100-percent:percent }}%</span></div>
        <i aria-hidden="true" :style="{width:(i?100-percent:percent)+'%'}"></i>
        <span class="quiet">第二步损失 </span><b class="cost">{{ state[letter].toFixed(6) }}</b>
      </div>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="kv"><span>两步平均损失</span><b class="loss">{{ state.loss.toFixed(6) }}</b></div>
      <div class="kv"><span>半梯度</span><b class="fixed">{{ state.fixed.toFixed(6) }}</b></div>
      <div class="kv"><span>访问概率的贡献</span><b class="extra">{{ state.extra.toFixed(6) }}</b></div>
      <div class="kv"><span>完整梯度</span><b class="full">{{ state.full.toFixed(6) }}</b></div>
      <div class="decision">用半梯度会让 A 的分数<strong>{{ describeStep(state.fixed) }}</strong>，用完整梯度则会让它<strong>{{ describeStep(state.full) }}</strong>。</div>
    </div>
    <div class="quiet">教师第一步选 A 的概率固定为 60%。只更新学生在第一步给 A 的分数。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.toggle, .tree, .shortcuts { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.45em; }
.shortcuts { margin:.5em 0; }
.prefix-gradient button { min-height:44px; padding:.35em; }
.prefix-gradient button[aria-pressed=true] { background:var(--vp-c-brand-3);color:white; }
.prefix-gradient label { display:block; margin-top:.8em; }
.prefix-gradient label b, .full, .decision strong { color:var(--mark); }
.prefix-gradient input { margin:0; min-width:0; width:100%; height:40px; accent-color:var(--mark); display:block; }
.tree { margin-top:.7em; grid-template-columns:repeat(auto-fit,minmax(min(100%,12em),1fr)); }
.tree > div { padding:.6em; border:1px solid var(--vp-c-divider); border-radius:.6em; }
.tree i { display:block; background:var(--mark); height:.35em; border-radius:1em; margin:.5em 0; }
.tree > div + div i { background:var(--alt); }
.result { border-radius:.6em; margin-bottom:.7em; }
.decision { border-top:1px solid var(--vp-c-divider); padding-top:.5em; margin-top:.5em; }
@container (min-width: 19em) { .shortcuts { grid-template-columns: repeat(4,1fr); } }
</style>
