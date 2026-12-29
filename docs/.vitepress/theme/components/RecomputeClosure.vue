<script setup>
import { computed, ref } from 'vue'
import { replayClosure } from '../utils/recompute-closure.mjs'

const coefficient = ref(2)
const early = ref(false)
const run = computed(() => replayClosure(coefficient.value, early.value))
</script>

<template>
  <section class="study replay-closure" aria-label="换掉闭包里的系数">
    <div class="tools" role="group" aria-label="重建时的系数">
      <span>重建时的系数</span>
      <button v-for="c in [2,3,-2]" :key="c" type="button" :aria-pressed="coefficient===c"
              @click="coefficient=c">{{ c === -2 ? '−2' : c }}</button>
    </div>
    <div class="tools" role="group" aria-label="提前停止">
      <span>提前停止</span>
      <button v-for="b in [false,true]" :key="String(b)" type="button" :aria-pressed="early===b"
              @click="early=b">{{ b ? '开' : '关' }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="traces">
        <div>
          <b>原前向 · 系数 2</b>
          <div>乘完 <strong>{{ run.original }}</strong></div>
          <div>平方后 <strong>{{ run.output }}</strong></div>
        </div>
        <div>
          <b>重建 · 系数 {{ coefficient }}</b>
          <div>乘完 <strong>{{ run.rebuilt }}</strong></div>
          <div v-if="early" class="quiet">未走到“平方后”记录</div>
          <div v-else>平方后 <strong>{{ run.tail }}</strong></div>
        </div>
      </div>
      <div class="kv"><span>平方传回</span><b>2 × ({{ run.rebuilt }}) = {{ run.upstream }}</b></div>
      <div class="kv"><span>原乘法再传回</span><b>{{ run.upstream }} × 2 = {{ run.gradient }}</b></div>
      <div class="result">
        输入梯度为 <b>{{ run.gradient }}</b>，原题答案是 <b>{{ run.reference }}</b>。
        若从头到尾都用 {{ coefficient }}，答案是 <b>{{ run.independent }}</b>。
      </div>
    </div>
    <p class="quiet">按 CPU 标量例子推算。这里的“平方后”表示程序走到了记录语句。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { gap:.5em; margin-bottom:.6em; }
.tools span { min-width:6.2em; }
.study button { min-height:44px; min-width:2.6em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.traces { display:grid; grid-template-columns:1fr 1fr; gap:.6em; margin:1em 0; }
.traces>div { border-left:.18em solid var(--mark); padding:.25em .6em; }
.traces>div+div { border-color:var(--alt); }
.traces b { display:block; margin-bottom:.3em; }
@container (max-width:25em) {
  .traces { grid-template-columns:1fr; }
  .tools span { width:100%; }
  .kv { margin-top:.5em; }
}
</style>
