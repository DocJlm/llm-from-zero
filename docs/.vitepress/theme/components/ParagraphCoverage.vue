<script setup>
import { computed,ref,watch } from 'vue'
import data from '../data/assistant-research-examples.json'
import { policies, fields, totals } from '../utils/paragraph-coverage.mjs'
const explanations={
  once_anywhere:'把重复的段号合并。至少有一道需要它的题拿到了它，就记一次。',
  hits:'每道题单独核对。两道题都需要同一段，就要分别检查两次。',
  complete:'每题只算一次。少一段或少两段，都算没有集齐。',
  mean_coverage:'先算每道题拿到指定段的比例，再把这些比例相加，除以可回答题数。'
}
const split=ref('all'), field=ref('once_anywhere'), id=ref('p01a:r2:c2')
const view=computed(()=>totals(data,split.value))
const occurrences=computed(()=>view.value.uses.get(id.value))
const names={atomic:'只取命中段',adjacent:'带相邻段'}
const defaults={all:'p01a:r2:c2',development:'p01a:r2:c2',confirmation:'p05a:r2:c2'}
watch(split,v=>{id.value=defaults[v]},{flush:'sync'})
function reset(){
  split.value='all'
  id.value=defaults.all
  field.value='once_anywhere'
}
function difference(row){
  return row.needed.filter(k=>row.found.atomic.includes(k)!==row.found.adjacent.includes(k))[0]
}
</script>

<template>
  <section class="para-coverage" aria-label="逐题核对指定段落">
    <header><strong>这段话送到了哪道题？</strong><button type="button" @click="reset">复位</button></header>
    <div class="selectors">
      <label>题目范围
        <select v-model="split">
          <option value="all">全部材料</option>
          <option value="development">开发材料</option>
          <option value="confirmation">确认材料</option>
        </select>
      </label>
      <label>指定段号
        <select v-model="id">
          <option v-for="key in view.ids" :key="key" :value="key">{{ key }}</option>
        </select>
      </label>
    </div>
    <div class="quote">{{ data.paragraphs[id] }}</div>
    <div class="requirements" aria-live="polite">
      <div v-for="row in occurrences" :key="row.key" class="usage" :data-query="row.key">
        <span class="qid">{{ row.key }}</span>
        <div>{{ row.query }}</div>
        <div class="pair">
          <span v-for="policy in policies" :key="policy">{{ names[policy] }} <b :data-found="row[policy]">{{ row[policy]?'有':'缺' }}</b></span>
        </div>
      </div>
    </div>
    <strong>这一范围内，分母数的是什么？</strong>
    <div class="options" role="group" aria-label="统计单位">
      <button v-for="(label,k) in fields" :key="k" type="button" :aria-pressed="field===k" :data-unit="k" @click="field=k">{{ label }}</button>
    </div>
    <div class="result" aria-live="polite">
      <div class="pair">
        <div v-for="policy in policies" :key="policy">{{ names[policy] }}
          <strong :data-method="policy">{{ view.stats[policy][field].join(' / ') }}</strong>
        </div>
      </div>
      <div>{{ explanations[field] }}</div>
    </div>
    <div class="note">选择段号只改变上方的例子。这里按整个题目范围统计。原因未知的 {{ view.stats.atomic.limitation[1] }} 题另计。</div>
    <strong>哪些题拿到的指定段变了？</strong>
    <div class="note">点一行，回看两种取法差在哪一段。数字依次为只取命中段、带相邻段的结果。</div>
    <div class="changes">
      <button v-for="r in view.changed" :key="r.key" type="button" :data-change="r.key"
        :aria-pressed="id===difference(r)" @click="id=difference(r)">
        <span>{{ r.key }}</span>
        <span>{{ r.found.atomic.length }}/{{ r.needed.length }} → {{ r.found.adjacent.length }}/{{ r.needed.length }}</span>
      </button>
    </div>
    <div v-if="view.changed.some(r=>difference(r)===id)" class="quote" aria-live="polite">
      <span class="qid">{{ id }}</span>
      <div>{{ data.paragraphs[id] }}</div>
    </div>
    <div class="note">使用已保存的选段记录。这里没有调用模型。</div>
  </section>
</template>

<style scoped>
.para-coverage { --ink:#166456; --soft:#e5f4ee; --warn:#9a4517; --edge:var(--vp-c-divider); margin:28px 0; padding:clamp(12px,3vw,24px); container-type:inline-size; font-size:15px; line-height:1.75; border:1px solid var(--edge); border-top:4px solid var(--ink); border-radius:6px; background:var(--vp-c-bg); color:var(--vp-c-text-1); }
.dark .para-coverage { --ink:#8bd9c5; --warn:#ffb987; --soft:#193937; }
header, .changes button { display:flex; align-items:center; justify-content:space-between; gap:8px; }
header strong { font-size:18px; }
button,select { min-height:44px; background:var(--vp-c-bg); border:1px solid var(--edge); border-radius:5px; cursor:pointer; font:inherit; color:var(--vp-c-text-1); padding:6px 10px; }
header button { white-space:nowrap; color:var(--ink); }
button:focus-visible,select:focus-visible { outline:3px solid var(--ink); outline-offset:2px; }
.pair,.selectors,.options { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; }
.selectors { margin:16px 0; grid-template-columns:1fr 1.4fr; }
label { font-weight:600; min-width:0; }
select { display:block; margin-top:5px; width:100%; font-weight:400; appearance:auto; }
.quote { padding:12px 14px; border-left:3px solid var(--ink); background:var(--vp-c-bg-soft); }
.requirements { margin:10px 0 20px; }
.usage { padding:10px 0; border-bottom:1px solid var(--edge); }
.usage .pair { margin-top:5px; font-size:14px; }
.qid { font-family:var(--vp-font-family-mono); font-size:13px; color:var(--vp-c-text-2); }
[data-found=true] { color:var(--ink); }
[data-found=false] { color:var(--warn); }
.options { margin:12px 0; }
.options button { padding:5px 2px; }
button[aria-pressed=true] { border-color:var(--ink); color:var(--ink); background:var(--soft); font-weight:600; }
.result { background:var(--soft); padding:14px; }
.result strong { display:block; font-size:22px; color:var(--ink); font-variant-numeric:tabular-nums; margin:2px 0 8px; }
.note { color:var(--vp-c-text-2); font-size:14px; margin:10px 0 15px; }
.note:last-child { margin-bottom:0; }
.changes { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; margin-bottom:10px; }
.changes button { font-size:14px; font-variant-numeric:tabular-nums; }
@container (max-width:525px) { .changes { grid-template-columns:1fr; } }
@container (max-width:340px) {
  .selectors { grid-template-columns:1fr; }
  .options { font-size:14px; }
  .result { padding:10px; }
  .usage .pair { font-size:13px; gap:3px; }
  .changes button { font-size:13px; padding:6px; }
}
</style>
