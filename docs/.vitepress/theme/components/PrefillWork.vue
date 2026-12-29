<script setup>
import { computed, ref } from 'vue'
import { prefillWork } from '../utils/prefill-work.mjs'

const prompt = ref(4)
const outputs = ref(3)
const run = computed(()=>prefillWork(prompt.value,outputs.value))
const fields = [
  ['input','本轮输入宽度'],['current','本轮位置对'],['rows','累计位置数'],
  ['linear','累计线性 FLOPs'],['attention','累计注意力 FLOPs']
]
</script>

<template>
  <section class="study prefill-work" aria-label="比较复用缓存与逐轮重算">
    <div class="tools prompt" role="group" aria-label="提示长度">
      <strong>提示</strong>
      <button type="button" v-for="p in [4,6]" :key="p" :aria-pressed="prompt===p" @click="prompt=p">{{ p }} 枚</button>
    </div>
    <strong>到第几枚输出为止？</strong>
    <div class="counts" role="group" aria-label="已选出的输出数">
      <button type="button" v-for="n in 6" :key="n" :aria-pressed="outputs===n" @click="outputs=n">{{ n }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="strip" aria-hidden="true">
        <b v-for="n in run.total" :key="n" :class="n<=run.old?'old':n<=run.length?'new':'tail'">{{ n<=prompt?'x'+(n-1):'y'+(n-prompt) }}</b>
      </div>
      <div class="summary">复用 {{ run.old }} 枚，本轮处理 {{ run.input[1] }} 枚。刚选的 y{{ outputs }} 还没有 K/V。</div>
      <div class="grid" role="table" aria-label="两条路径的矩阵计算">
        <div class="line" role="row">
          <b role="columnheader">计数项</b><b role="columnheader">重算</b><b role="columnheader">缓存</b>
        </div>
        <div class="line" role="row" v-for="[key,title] of fields" :key="key">
          <span role="rowheader">{{ title }}</span><b role="cell">{{ run[key][0] }}</b><b role="cell">{{ run[key][1] }}</b>
        </div>
      </div>
      <div class="result">
        <div class="kv">选出后每条序列的长度 <b>{{ run.total }}</b></div>
        <div class="kv">每条已缓存的位置数 <b>{{ run.length }}</b></div>
        <div class="kv">两条合计的 KV 载荷 <b>{{ run.bytes }} B</b></div>
        <div class="kv">词表投影累计 FLOPs <b>各 {{ run.head }}</b></div>
      </div>
    </div>
    <div class="quiet">位置数与位置对按一条请求计。FLOPs 按两条请求合计，每轮只投影末位。KV 每个数占 2 字节。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.prompt { margin-bottom:.8em; }
.counts { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:.4em; margin:.45em 0 1em; }
.study button { min-height:44px; }
.counts button { padding:.25em .05em; }
.study button[aria-pressed=true],.strip .new { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.strip { display:flex; gap:.25em; flex-wrap:wrap; }
.strip b { display:inline-block; min-width:2.3em; text-align:center; padding:.15em; border:1px solid transparent; border-radius:.3em; }
.strip .old { background:var(--tint); }
.strip .tail { color:var(--alt); border:1px dashed currentColor; }
.summary { margin:.5em 0 .9em; }
.line { display:grid; grid-template-columns:minmax(0,1fr) 4.6em 4.6em; text-align:right; border-top:1px solid var(--vp-c-divider); padding:.35em 0; align-items:center; }
.line :first-child { text-align:left; }
.line :last-child { color:var(--mark); }
.quiet { margin-top:.5em; }
@container (max-width:22em) {
  .line { grid-template-columns:minmax(0,1fr) 4em 4em; font-size:.92em; }
  .counts { grid-template-columns:repeat(3,minmax(0,1fr)); }
}
</style>
