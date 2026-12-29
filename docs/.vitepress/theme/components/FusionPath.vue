<script setup>
import { computed, ref } from 'vue'
import { combine, constants, examples, trace } from '../utils/fusion-path.mjs'
import data from '../data/fusion-path.json'
defineProps({ arithmetic:Boolean })
const c=ref(60)
const repeat=ref(false)
const sums=computed(()=>combine(examples,c.value,repeat.value))
const qid=ref('Q01')
const preset=ref('main')
const doc=ref('T01')
const budgets={shallow:'浅',main:'主',deep:'深'}
const question=computed(()=>data.questions[qid.value])
const budget=computed(()=>question.value.budgets[preset.value])
const route=computed(()=>trace(budget.value,doc.value))
const fields=[['词法名次','lexical'],['向量名次','dense'],['融合名次','fusion'],['入池次序','pool'],['重排名次','reranked'],['最终名次','delivered']]
</script>

<template>
  <section v-if="arithmetic" class="study fusion-sums" aria-label="手算名次融合">
    <strong>平滑常数 c</strong>
    <div class="tools" role="group" aria-label="选择平滑常数">
      <button v-for="n in constants" :key="n" type="button" :aria-pressed="c===n" @click="c=n">{{ n }}</button>
    </div>
    <label class="switch"><input type="checkbox" v-model="repeat">把词法榜再算一次</label>
    <div role="status" aria-atomic="true">
      <div v-for="r in sums" :key="r.id" class="sum">
        <b>{{ r.id }}</b>
        <span>{{ r.parts.join(' + ') }}</span>
        <strong>{{ r.sum }}</strong>
      </div>
    </div>
    <div class="quiet">每行列出实际得到的各票和精确总分。缺席不加分，同分按编号排。</div>
  </section>
  <section v-else class="study fusion-path" aria-label="从候选到最终交付">
    <div class="tools queries" role="group" aria-label="选择问题">
      <button type="button" v-for="(_,id) in data.questions" :key="id" :aria-pressed="qid===id" @click="qid=id">{{ id }}</button>
    </div>
    <strong>{{ question.text }}</strong>
    <div class="tools budgets" role="group" aria-label="选择预算">
      <button type="button" v-for="(label,id) in budgets" :key="id" :aria-pressed="preset===id" @click="preset=id">{{ label }}</button>
    </div>
    <div class="limits">两路各取至多 {{ budget.limits[0] }} 条，入池至多 {{ budget.limits[2] }} 条，最终至多 {{ budget.limits[3] }} 条。</div>
    <div class="tools docs" role="group" aria-label="追踪资料">
      <button type="button" v-for="(_,id) in data.documents" :key="id" :aria-pressed="doc===id" @click="doc=id">{{ id }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="document" tabindex="0" :key="doc">{{ data.documents[doc] }}</div>
      <div class="route">
        <div v-for="([name,key]) in fields" :key="key">{{ name }} <b>{{ route[key]??'—' }}</b></div>
      </div>
      <div class="quiet">横线表示该阶段没有这条资料。</div>
      <div class="result">
        <div class="kv">融合总分 <b>{{ route.fraction??'未计分' }}</b></div>
        <div class="kv">重排 logit <b>{{ route.score?.toFixed(6)??'未打分' }}</b></div>
        <div class="kv">资料截去的词元数 <b>{{ route.removed??'未配对' }}</b></div>
        <div class="state">{{ doc }} · {{ route.status }}</div>
        <div class="support">{{ question.support.includes(doc)?'原文标为支持':'原文未标为支持' }}</div>
      </div>
      <div class="final">最终列表 · {{ budget.final.join('、') }}</div>
    </div>
    <div class="quiet">来自 Lab90 已保存的学习者查询。上方展示完整原文，模型可能只看到其中一部分。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { gap:.35em; margin:.55em 0; }
.tools button { min-height:44px; padding:.34em .48em; flex:auto; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.switch { display:flex; gap:.4em; align-items:center; min-height:44px; cursor:pointer; }
input { width:1.12em; height:1.12em; flex:none; accent-color:var(--mark); }
input:focus-visible,.document:focus-visible { outline:2px solid var(--mark); outline-offset:2px; }
.sum { display:grid; grid-template-columns:3em 1fr auto; align-items:baseline; gap:.2em; padding:.5em 0; border-top:1px solid var(--vp-c-divider); }
.sum strong,.state,.route b { font-weight:600; color:var(--mark); }
.document { padding:.6em; border-left:3px solid var(--mark); background:var(--tint); max-height:7.2em; overflow:auto; overflow-wrap:anywhere; }
.route { margin:.65em 0; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.35em; }
.route>div { padding:.25em .45em; border:1px solid var(--vp-c-divider); text-align:center; }
.route b { display:block; font-size:1.15em; }
.final,.quiet,.state { margin-top:.45em; }
.docs { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.25em; }
.docs button { padding:.34em .05em; }
@container (max-width:23em) {
  .route { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .route>div { padding:.25em .15em; }
  .sum { grid-template-columns:1fr auto; }
  .sum span { grid-row:2; grid-column:1 / -1; }
}
</style>
