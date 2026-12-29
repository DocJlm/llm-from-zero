<script setup>
import { computed,ref } from 'vue'
import { withBase } from 'vitepress'
import data from '../../../../research/first-edition-review/part16-instruction-record/lesson-observations.json'
import ids from '../data/visual-output-ids.json'
import { compareLimits,transitionsFor,eos } from '../utils/generation-limits.mjs'
const rows=data.evidence.rows
const counts=transitionsFor(rows,ids)
const groups=[...new Set(rows.map(r=>r.group))]
const pick=ref(rows[0].id)
const row=computed(()=>rows.find(v=>v.id===pick.value))
const group=computed({
  get:()=>row.value.group,
  set:key=>{ pick.value=rows.find(v=>v.group===key).id }
})
const options=computed(()=>rows.filter(v=>v.group===group.value))
const pair=computed(()=>compareLimits(row.value,ids))
const examples=[
  ['both','两次都结束','S01-Q1-base'],
  ['extended','放宽后才结束','S02-Q2-base'],
  ['capped','两次都到上限',counts.capped[0]]
]
const explain=out=>out.finish==='length'?'达到上限，保留截断结果':out.state==='invalid'?'已结束，整段格式不合规':out.success?'已结束，答案相符':'已结束，答案有误'
const symbol=id=>id===eos?'49279（结束）':String(id)
</script>

<template>
  <section class="limit-comparison" aria-label="同一请求在两档生成上限下的逐项对照">
    <p class="headline">90 条请求中，有多少条能生成结束标记？</p>
    <div class="paths" role="group" aria-label="跳到一种结束情况的例子">
      <button type="button" v-for="[kind,title,id] in examples" :key="kind" @click="pick=id"
        :aria-pressed="pair.kind===kind">
        <strong>{{ counts[kind].length }} 条</strong><span>{{ title }}</span>
      </button>
    </div>
    <p class="hint">点上面的数量看一个例子，或从下面选择任意一条请求。</p>
    <div class="selectors">
      <label>问题组<select v-model="group"><option v-for="g in groups" :key="g">{{ g }}</option></select></label>
      <label>输入条件<select v-model="pick"><option v-for="c in options" :key="c.id" :value="c.id">{{ c.id }}</option></select></label>
    </div>
    <p class="question">{{ row.question }}</p>
    <div class="pictures" v-if="row.images.length">
      <figure v-for="(asset,i) in row.images" :key="i">
        <img :src="withBase('/labs/103-evidence/'+asset+'.png')" :alt="'第 '+(i+1)+' 张，'+asset" width="640" height="480">
        <figcaption>第 {{ i+1 }} 张 · {{ asset }}</figcaption>
      </figure>
    </div>
    <p v-else>这个条件只发送了问题。</p>
    <p>参考答案 <strong class="gold">{{ row.gold }}</strong></p>
    <div class="runs">
      <div class="run" v-for="limit in [16,64]" :key="limit">
        <b>上限 {{ limit }} · 生成 {{ row.outputs[limit].tokens }} 个 token</b>
        <p class="raw" dir="auto">{{ row.outputs[limit].raw || '（空文本）' }}</p>
        <span class="state">{{ explain(row.outputs[limit]) }}</span>
      </div>
    </div>
    <p class="summary" role="status" aria-atomic="true">开头 {{ pair.shared }} 个 ID 相同。放宽上限后，多生成 {{ pair.added }} 个 token。</p>
    <details>
      <summary>核对生成的 ID（含结束标记）</summary>
      <p class="hint">先读共同部分，再接上新增部分，就得到上限 64 时的完整序列。</p>
      <b>两次共有</b>
      <div class="tokens common"><span v-for="(id,i) in pair.ids[16]" :key="i">{{ symbol(id) }}</span></div>
      <template v-if="pair.added">
        <b>上限 64 时新增</b>
        <div class="tokens extra"><span v-for="(id,i) in pair.ids[64].slice(pair.shared)" :key="i">{{ symbol(id) }}</span></div>
      </template>
    </details>
    <p v-if="row.choices" class="choice-results">限定三个候选，原图选 <strong>{{ row.choices.original.choice }}</strong>，等尺寸灰图选 <strong>{{ row.choices.gray.choice }}</strong>。候选比较与上面的自由回答分别计分。</p>
  </section>
</template>

<style scoped>
.limit-comparison { margin:1.4em 0; border-block:1px solid var(--vp-c-divider); padding:1em 0; overflow-wrap:anywhere; container-type:inline-size; }
p.headline { margin-top:0; font-size:1.1em; font-weight:650; }
.paths,.runs { display:grid; gap:.6em; }
.paths { grid-template-columns:repeat(3,minmax(0,1fr)); }
button,select,.run { border-radius:.45em; background:var(--vp-c-bg-soft); border:1px solid var(--vp-c-divider); }
button,select { font:inherit; min-height:44px; color:inherit; padding:.45em; cursor:pointer; }
button { display:grid; justify-items:center; }
button[aria-pressed=true] { background:var(--vp-c-brand-soft); border-color:var(--vp-c-brand-1); color:var(--vp-c-brand-1); }
:where(select,button,summary):focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.paths strong { font-size:1.15em; }
.selectors,.pictures { display:flex; flex-wrap:wrap; gap:.8em; }
label { display:grid; grid-template-columns:minmax(0,1fr); gap:.2em; flex:1 1 10em; min-width:0; }
select { width:100%; min-width:0; }
figure { margin:0; flex:1 1 12em; max-width:18em; }
img { width:100%; height:auto; }
.hint,figcaption,.state { font-size:.9em; color:var(--vp-c-text-2); }
.runs { grid-template-columns:repeat(2,minmax(0,1fr)); }
.run { padding:.75em; }
.raw { white-space:pre-wrap; padding:.5em; font-family:var(--vp-font-family-mono); background:var(--vp-c-bg); border-radius:.35em; }
.tokens { display:flex; flex-wrap:wrap; gap:.35em; margin:.45em 0; }
.tokens span { background:var(--vp-c-default-soft); padding:.15em .4em; font-size:.9em; font-variant-numeric:tabular-nums; border-radius:.25em; }
.extra span { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); }
summary { cursor:pointer; }
@container (max-width:32em) {
  .paths,.runs { grid-template-columns:minmax(0,1fr); }
  button { display:flex; justify-content:space-between; align-items:center; gap:.3em; }
}
</style>
