<script setup>
import { computed, ref } from 'vue'
import notices from '../../../../labs/186-notice-reranking/notices.json'
import measured from '../../../../labs/186-notice-reranking/outputs.json'

const model=ref('v2-m3'), question=ref('Q2'), layout=ref('tail'), cap=ref(48), selected=ref('B')
const query=computed(()=>notices.queries.find(q=>q.id===question.value))
const ranking=computed(()=>measured
  .filter(r=>r.model===model.value && r.question===question.value && r.layout===layout.value && r.cap===cap.value)
  .sort((a,b)=>b.logit-a.logit || a.notice.localeCompare(b.notice)))
const row=computed(()=>ranking.value.find(r=>r.notice===selected.value))
const decision=computed(()=>notices.notices.find(n=>n.id===selected.value).text)
const full=computed(()=>layout.value==='tail'?notices.common.repeat(notices.copies)+decision.value:decision.value+notices.common.repeat(notices.copies))
const tied=computed(()=>ranking.value.filter(r=>r.logit===ranking.value[0].logit).map(r=>r.notice))
const identical=computed(()=>ranking.value.filter(r=>r.input_hash===row.value.input_hash).map(r=>r.notice))
const fmt=n=>n.toFixed(4)
</script>

<template>
  <section class="notice-lab" aria-label="失物公告重排实验">
    <div class="notice-controls">
      <label>重排器<select v-model="model"><option value="base">BGE base</option><option value="v2-m3">BGE v2-m3</option></select></label>
      <label>问题<select v-model="question"><option v-for="q in notices.queries" :key="q.id" :value="q.id">{{ q.text }}</option></select></label>
      <label>独有说明的位置<select v-model="layout"><option value="tail">公共前言之后</option><option value="front">公共前言之前</option></select></label>
      <label>整对输入上限<select v-model.number="cap"><option :value="48">48 词元</option><option :value="256">256 词元</option></select></label>
    </div>
    <p class="notice-summary" aria-live="polite">原始分最高的公告：{{ tied.join('、') }}。参考答案在 {{ query.target }}。</p>
    <ul class="notice-ranking"><li v-for="r in ranking" :key="r.notice">公告 {{ r.notice }} · {{ fmt(r.logit) }}</li></ul>
    <label>检查公告<select v-model="selected"><option v-for="n in notices.notices" :key="n.id">{{ n.id }}</option></select></label>
    <div class="notice-compare"><div><strong>原公告</strong><p class="notice-original">{{ full }}</p></div>
      <div><strong>截断后保留的公告文字</strong><p class="notice-visible">{{ row.visible }}</p></div></div>
    <p class="notice-length">整对输入保留 {{ row.tokens }} / {{ row.full_tokens }} 个词元，独有说明保留 {{ row.decision_chars }} / {{ decision.length }} 个字符。</p>
    <p class="notice-same">输入编号与本条完全相同：{{ identical.join('、') }}。</p>
    <details><summary>查看编号和分数变换</summary>
      <p class="notice-numbers">原始分 {{ fmt(row.logit) }}，sigmoid 后 {{ fmt(1/(1+Math.exp(-row.logit))) }}。</p>
      <p class="notice-ids">{{ row.ids.join(' ') }}</p>
    </details>
  </section>
</template>

<style scoped>
.notice-lab { padding:clamp(.75rem,2vw,1.2rem); border:1px solid var(--vp-c-divider); border-radius:.5rem; }
.notice-controls,.notice-compare { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr)); gap:.7em; }
.notice-lab label { display:grid; gap:.2em; min-width:0; font-weight:600; }
.notice-lab select { appearance:auto; width:100%; min-width:0; font:inherit; padding:.2em; border:1px solid var(--vp-c-divider); border-radius:.25rem; background:var(--vp-c-bg); }
.notice-summary { padding-inline-start:.6em; border-inline-start:3px solid var(--vp-c-brand-1); }
.notice-compare { margin-block:1em; }
.notice-compare>div { padding:.55em .75em; background:var(--vp-c-bg-soft); }
.notice-compare p { margin:.35em 0; }
.notice-ranking { font-variant-numeric:tabular-nums; }
.notice-ids { overflow-wrap:anywhere; font-family:var(--vp-font-family-mono); font-size:.88em; }
</style>
