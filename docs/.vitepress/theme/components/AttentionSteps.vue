<script setup>
import { computed, ref } from 'vue'
import { attentionSteps } from '../utils/attention-steps.mjs'
const query = ref(4)
const mode = ref('wide')
const step = ref(0)
const modes = { wide:'宽 3', reverse:'宽 3 倒序', narrow:'宽 2' }
const trace = computed(()=>attentionSteps(query.value,mode.value))
const current = computed(()=>trace.value[step.value])
const last = computed(()=>step.value===trace.value.length-1)
const fmt = n => n==null ? '—' : n.toFixed(6)
const pair = a => a ? '[' + a.map(fmt).join(', ') + ']' : '—'
</script>

<template>
  <section class="study attention-steps" aria-label="读一行分块注意力">
    <strong>查询行</strong>
    <div class="queries" role="group" aria-label="查询行">
      <button v-for="r in 5" :key="r" type="button" :aria-pressed="query===r-1"
              @click="step=0; query=r-1">{{ r-1 }}</button>
    </div>
    <div class="tools" role="group" aria-label="键块遍历">
      <button v-for="(label,key) of modes" :key="key" type="button" :aria-pressed="mode===key"
              @click="step=0; mode=key">{{ label }}</button>
    </div>
    <strong>按顺序读到哪一块？</strong>
    <div class="tools blocks" role="group" aria-label="已读到的键块">
      <button v-for="(item,k) of trace" :key="k" type="button" :aria-pressed="k===step"
              @click="step=k">键 {{ item.keys.join('、') }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv"><span>本块可见的键</span><b>{{ current.use.join('、') || '无' }}</b></div>
      <div class="kv"><span>旧摘要乘 α</span><b>{{ fmt(current.alpha) }}</b></div>
      <div class="kv"><span>本块乘 β</span><b>{{ fmt(current.beta) }}</b></div>
      <div class="kv"><span>合并后最大值 m</span><b>{{ fmt(current.state?.m) }}</b></div>
      <div class="kv"><span>分母 ℓ</span><b>{{ fmt(current.state?.ell) }}</b></div>
      <div class="kv"><span>加权和 u</span><b>{{ pair(current.state?.u) }}</b></div>
      <div class="result">
        <template v-if="current.output">{{ last ? '全行输出' : '只看已读部分，u 除以 ℓ' }}<b>{{ pair(current.output) }}</b></template>
        <template v-else-if="last">整行没有可见键。按约定输出 [0, 0]，没有概率分布。</template>
        <template v-else>还没有读到可见键，保留空状态，继续看下一块。</template>
      </div>
    </div>
    <p class="quiet">横线表示没有该值。只有两份摘要都非空才计算 α 和 β。页面显示六位小数，计算使用舍入显示前的值。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.queries { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.4em; }
.queries,.tools { margin:.55em 0 1em; }
.tools { gap:.42em; }
.study button { min-height:44px; padding:.4em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.kv { padding:.35em 0; border-top:1px solid var(--vp-c-divider); }
.kv b,.result b { font:600 .93em/1.6 var(--vp-font-family-mono,monospace); overflow-wrap:anywhere; }
.result b { display:block; }
</style>
