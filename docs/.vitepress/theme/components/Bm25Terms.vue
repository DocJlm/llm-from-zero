<script setup>
import { ref, computed } from 'vue'
import { terms, scales, lengths, searchTerms, visibleStats } from '../utils/bm25-terms.mjs'
const props=defineProps({ restricted:Boolean })
const parameters=[['词频参数 k₁',scales],['长度参数 b',lengths]]
const knobs=ref([1.2,.75])
const selected=ref(['更新','次数'])
const changed=ref(false)
const actors={learner:'学习者',teacher:'教师'}
const view=computed(()=>searchTerms(selected.value,...knobs.value))
const visible=computed(()=>Object.keys(actors).map(actor=>({actor,...visibleStats(actor,changed.value)})))
function toggle(t) {
  selected.value=selected.value.includes(t)?selected.value.filter(v=>v!==t):[...selected.value,t]
}
function hitList(row) {
  return row.hits.map(v=>v.id+' × '+v.tf).join('，')
}
</script>

<template>
  <section v-if="props.restricted" class="study visible-stats" aria-label="只改一份材料，分别重算两组统计">
    <strong>把 H 的全文换掉，再查“更新”</strong>
    <div class="tools" role="group" aria-label="教师可见的 H">
      <button v-for="(s,i) in ['更新更新','说明说明说明说明']" :key="i" type="button" :aria-pressed="changed===!!i" @click="changed=!!i">{{ s }}</button>
    </div>
    <div role="status" class="pair" aria-atomic="true">
      <div class="result" v-for="r in visible" :key="r.actor">
        <strong>{{ actors[r.actor] }}</strong>
        <div class="kv">文档数 <b>{{ r.N }}</b></div>
        <div class="kv">平均长度 <b>{{ r.avg.toFixed(6) }}</b></div>
        <div class="kv">更新的 DF <b>{{ r.postings[0].df }}</b></div>
        <div v-for="item in r.ranked" :key="item.id" class="kv scored">{{ item.id }} <b>{{ item.score.toFixed(6) }}</b></div>
      </div>
    </div>
    <div class="quiet">只列出命中文档的分数。P2 虽然不命中，仍参与两边的长度统计。</div>
  </section>
  <section v-else class="study bm25-terms" aria-label="用四篇固定短文分解 BM25 分数">
    <strong>选出要查的词</strong>
    <div class="tools terms" role="group" aria-label="查询词，可多选">
      <button v-for="t in terms" :key="t" type="button" :aria-pressed="selected.includes(t)" @click="toggle(t)">{{ t }}</button>
    </div>
    <div class="knob" v-for="([name,values],i) in parameters" :key="name">
      <span>{{ name }}</span>
      <div class="tools" role="group" :aria-label="name">
        <button v-for="v in values" :key="v" type="button" :aria-pressed="knobs[i]===v" @click="knobs[i]=v">{{ v }}</button>
      </div>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <strong>倒排表 · 篇号 × 出现次数</strong>
        <div class="posting" v-for="row in view.postings" :key="row.term">{{ row.term }} → {{ hitList(row) }}</div>
        <div v-if="!view.postings.length" class="empty">没有选词。先选一个词，再找候选。</div>
      </div>
      <div v-for="doc in view.ranked" :key="doc.id" class="row">
        <div class="kv"><b>{{ doc.id }}</b><span>B = {{ doc.B.toFixed(3) }}</span><strong>{{ doc.score.toFixed(6) }}</strong></div>
        <div class="bar" aria-hidden="true">
          <i v-for="p in doc.pieces" :key="p.term" :class="'c'+terms.indexOf(p.term)" :style="{width:p.value/view.ranked[0].score*100+'%'}"></i>
        </div>
        <div class="breakdown">
          <span class="piece" v-for="p in doc.pieces" :key="p.term"><i :class="'c'+terms.indexOf(p.term)"></i>{{ p.term }} {{ p.value.toFixed(6) }}</span>
        </div>
      </div>
    </div>
    <div class="quiet">每次把第一名的条形画满。条长只在这一次排名里可比。加分先求和，再分别显示到六位小数。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { gap:.35em; margin:.35em 0; }
.tools button { flex:auto; min-height:44px; padding:.32em .48em; }
.study button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.knob { display:grid; grid-template-columns:7em 1fr; align-items:center; }
.knob span,.quiet { font-size:.9em; }
.row { padding:.65em 0; border-bottom:1px solid var(--vp-c-divider); }
.kv strong,.scored { color:var(--mark); }
.bar { display:flex; height:.7em; margin:.3em 0; background:var(--tint); }
.c0 { background:var(--vp-c-brand-3); }
.c1 { background:var(--alt); }
.c2 { background:#8c65c9; }
.breakdown { font-size:.88em; display:flex; flex-wrap:wrap; gap:.15em .9em; }
.piece i { display:inline-block; width:.7em; height:.7em; margin-right:.32em; }
.quiet { margin-top:.6em; }
.pair { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,13em),1fr)); gap:.65em; }
.scored { border-top:1px solid var(--vp-c-divider); margin-top:.35em; padding-top:.3em; }
@container (max-width:19em) { .knob { display:block; margin-top:.6em; } }
</style>
