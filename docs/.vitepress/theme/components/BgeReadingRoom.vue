<script setup>
import { computed, ref } from 'vue'
import cards from '../../../../labs/185-reading-room-retrieval/cards.json'
import traces from '../data/bge-reading-room.json'

const qid=ref('Q3'), pool=ref('sparse-1'), mode=ref('hybrid'), detail=ref('D5')
const methods={dense:'整段向量',sparse:'词面权重',multi:'逐词匹配',hybrid:'三路混合'}
const pools={all:'全部六张','dense-1':'整段前一','sparse-1':'词面前一','union-1':'两路前一并集','dense-2':'整段前二','sparse-2':'词面前二','union-2':'两路前二并集'}
const question=computed(()=>cards.queries.find(q=>q.id===qid.value))
const pairs=computed(()=>traces.filter(x=>x.q===qid.value).map(x=>{
  const sparse=x.common.reduce((s,[,q,d])=>s+q*d,0)
  const multi=x.winners.reduce((s,[,,,v])=>s+v,0)/x.winners.length
  return {...x,sparse,multi,hybrid:x.dense+.3*sparse+multi}
}))
const ordered=(rows,k)=>[...rows].sort((a,b)=>b[k]-a[k] || a.d.localeCompare(b.d))
const ranked=computed(()=>{
  let rows=pairs.value
  if(pool.value!=='all'){
    const [method,n]=pool.value.split('-')
    const branches=method==='union'?['dense','sparse']:[method]
    const chosen=new Set(branches.flatMap(k=>ordered(rows,k).slice(0,Number(n)).map(r=>r.d)))
    rows=rows.filter(r=>chosen.has(r.d))
  }
  return ordered(rows,mode.value)
})
const inspect=computed(()=>pairs.value.find(x=>x.d===detail.value))
const docText=id=>cards.documents.find(d=>d.id===id).text
const pos=computed(()=>ranked.value.findIndex(r=>r.d===question.value.target))
const fmt=v=>v.toFixed(4)
</script>

<template>
  <section class="reading-room" aria-label="阅览室检索实验">
    <label>读者问题<select v-model="qid"><option v-for="q in cards.queries" :key="q.id" :value="q.id">{{ q.id }}</option></select></label>
    <p class="rr-question">{{ question.text }}</p>
    <div class="rr-controls">
      <label>先取候选<select v-model="pool"><option v-for="(label,key) in pools" :key="key" :value="key">{{ label }}</option></select></label>
      <label>再按什么排序<select v-model="mode"><option v-for="(label,key) in methods" :key="key" :value="key">{{ label }}</option></select></label>
    </div>
    <p class="rr-result" aria-live="polite">{{ ranked.length }} 张入选。参考卡 {{ question.target }} {{ pos<0?'未入选':'排在第 '+(pos+1)+' 位' }}。</p>
    <ol class="rr-ranking"><li v-for="r in ranked" :key="r.d"><strong>{{ r.d }} · {{ fmt(r[mode]) }}</strong><span>{{ docText(r.d) }}</span></li></ol>
    <label>核对单张告示<select v-model="detail"><option v-for="d in cards.documents" :key="d.id" :value="d.id">{{ d.id }}</option></select></label>
    <p class="rr-document">{{ docText(detail) }}</p>
    <dl class="rr-scores"><div v-for="(label,key) in methods" :key="key"><dt>{{ label }}</dt><dd>{{ fmt(inspect[key]) }}</dd></div></dl>
    <details><summary>共同词元怎样贡献词面分</summary>
      <ul v-if="inspect.common.length" class="rr-common"><li v-for="[token,q,d] in inspect.common" :key="token"><code>{{ token }}</code> · {{ fmt(q) }} × {{ fmt(d) }} ≈ {{ fmt(q*d) }}</li></ul>
      <p v-else class="rr-empty">没有共同的正权重词元，词面分为 0。</p>
    </details>
    <details><summary>每个查询位置最接近告示中的哪里</summary>
      <ol class="rr-winners"><li v-for="([q,d,j,v],i) in inspect.winners" :key="i"><code>{{ q }}</code> → <code>{{ d }}</code>（告示位置 {{ j }}），{{ fmt(v) }}</li></ol>
    </details>
  </section>
</template>

<style scoped>
.reading-room { border:1px solid var(--vp-c-divider); border-radius:.5rem; padding:clamp(.7rem,2vw,1.2rem); }
.reading-room label { display:grid; gap:.2em; min-width:0; font-weight:600; }
.reading-room select { appearance:auto; width:100%; min-width:0; font:inherit; padding:.2em; border:1px solid var(--vp-c-divider); border-radius:.25rem; background:var(--vp-c-bg); }
.rr-controls,.rr-scores { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr)); gap:.65rem; }
.rr-question,.rr-result { border-inline-start:3px solid var(--vp-c-brand-1); padding-inline-start:.6em; }
.rr-ranking span { display:block; }
.rr-scores { margin:1em 0; }
.rr-scores div { background:var(--vp-c-bg-soft); padding:.3em .55em; }
.rr-scores dd { margin:0; font-variant-numeric:tabular-nums; }
.rr-common,.rr-winners,.rr-ranking { overflow-wrap:anywhere; }
</style>
