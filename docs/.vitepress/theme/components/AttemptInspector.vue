<script setup>
import { computed, ref } from 'vue'
import samples from '../data/attempt-inspector.json'
import { titles, layers, states, inspect, contrast } from '../utils/attempt-inspector.mjs'
const id=ref('receipt-duplicate-key')
const row=computed(()=>samples[id.value])
const first=computed(()=>inspect(row.value))
const show=ref(false)
const compare=computed(()=>['receipt-supported','receipt-contradicted'].includes(id.value))
</script>

<template>
  <section class="study attempt-inspector" aria-label="检查固定回答的六层结果">
    <label class="kv">本地检查记录
      <select :value="id" @change="show=false; id=$event.target.value">
        <option v-for="(title,key) in titles" :key="key" :value="key">{{ title }}</option>
      </select>
    </label>
    <div role="status" aria-atomic="true">
      <div class="quiet identity">{{ row.mode==='extract' ? '从重复键的原问题重新摘录' : id }} · {{ row.size }} 字节</div>
      <div class="layer" :class="state" v-for="([key,state],i) in row.layers" :key="key">
        <span>{{ i+1 }}. {{ layers[key] }}</span><b>{{ states[state] }}</b>
      </div>
      <div class="result">
        <template v-if="first">
          <strong>停在{{ layers[first.key] }}这一层</strong>
          <div class="code">{{ first.code }}</div>
          <div>没有草稿。先核对原件与这一层的要求。</div>
        </template>
        <template v-else>
          <strong>有草稿，未保存为笔记</strong>
          <div>{{ row.mode==='extract'?'这次按当前原文摘录，原来的失败记录仍在。':'还要查内容。机械检查没有替你读懂这句话。' }}</div>
        </template>
      </div>
    </div>
    <template v-if="compare">
      <div class="quote"><b>共同引文</b>　{{ contrast.quote }}</div>
      <div class="pair">
        <div v-for="(key,i) in ['receipt-supported','receipt-contradicted']" :key="key" :class="{chosen:id===key}">
          <b>{{ i===0?'甲':'乙' }} · 六层均通过</b>
          <div>{{ contrast[key] }}</div>
        </div>
      </div>
      <button type="button" class="reason" @click="show=!show" :aria-expanded="show">{{ show?'收起解释':'哪句能从原话推出？' }}</button>
      <div v-if="show" class="explanation">甲保留了“先查”的顺序。乙多断定了一件事，认为数据库没有提交。回包丢失时，写入完全可能已经成功。另换操作号还可能重复保存。</div>
    </template>
    <div v-if="id==='receipt-duplicate-key'" class="quote">同一个对象里写了两次 answer_type。切到“重新摘录”看看新尝试。两次检查读的是不同原件。</div>
    <details>
      <summary>核对原件摘要与材料编号</summary>
      <div class="quiet">原始字节 SHA-256</div>
      <div class="digest">{{ row.sha256 }}</div>
      <div class="sources">{{ row.sources.join('、') }}</div>
    </details>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
select,button { min-height:44px; }
.identity,.quote,.explanation { margin:.7em 0; }
.layer { display:grid; grid-template-columns:1fr auto; gap:.3em; align-items:baseline; border-bottom:1px solid var(--vp-c-divider); padding:.34em .1em; }
.layer.passed b,.result strong { color:var(--mark); }
.layer.rejected b { color:var(--alt); }
.layer.not_run { color:var(--vp-c-text-2); }
.code,.digest,.sources { font-family:var(--vp-font-family-mono); font-size:.88em; margin:.4em 0; }
.pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5em; }
.pair>div { padding:.55em; border:1px solid var(--vp-c-divider); border-radius:.3em; }
.pair .chosen { border-color:var(--mark); background:var(--tint); }
.reason,details { margin-top:.65em; }
summary { cursor:pointer; padding:.5em 0; min-height:44px; }
summary:focus-visible { outline:2px solid var(--mark); outline-offset:2px; }
@container (max-width:26em){.pair { grid-template-columns:1fr; }}
</style>
