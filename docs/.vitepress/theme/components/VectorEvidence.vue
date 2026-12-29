<script setup>
import { computed, ref } from 'vue'
import data from '../data/vector-evidence.json'
import { profiles, compareRanks } from '../utils/vector-evidence.mjs'
const q=ref('Q04')
const mode=ref('learner')
const reveal=ref(false)
const question=computed(()=>data.questions[q.value])
const view=computed(()=>compareRanks(question.value,mode.value))
function changeQuestion(key) {
  q.value=key
  mode.value='learner'
  reveal.value=false
}
</script>

<template>
  <section class="study vector-evidence" aria-label="比较向量检索的前四名和原文">
    <label>选择问题
      <select :value="q" @change="changeQuestion($event.target.value)">
        <option v-for="(row,key) in data.questions" :key="key" :value="key">{{ key }} · {{ row.query }}</option>
      </select>
    </label>
    <div class="query">{{ question.query }}</div>
    <div v-if="Object.keys(question.choices).length>1" class="tools" role="group" aria-label="运行条件">
      <button v-for="name in Object.keys(question.choices)" type="button" :key="name" :aria-pressed="mode===name" @click="mode=name">{{ profiles[name] }}</button>
    </div>
    <div v-else class="quiet">这道题只展示原设置。</div>
    <div class="quiet">原设置用学习者的资料和首位置向量。名次变化都与它对照。</div>
    <details>
      <summary>核对查询输入</summary>
      <div class="input">{{ view.input }}</div>
      <div class="length">编码后保留 {{ view.tokens }} 个词元</div>
    </details>
    <label class="switch"><input type="checkbox" v-model="reveal">对照预先标好的支持资料</label>
    <div aria-live="polite" aria-atomic="true">
      <div class="summary" v-if="reveal">{{ view.support.length?'前四中的支持资料 · '+view.support.join('、'):'前四中没有标为支持的资料' }}</div>
      <article v-for="(d,i) in view.hits" :key="d.id" :class="{ match:reveal && d.supports }">
        <div class="kv"><b>{{ i+1 }} · {{ d.id }}</b><span class="number">{{ d.score.toFixed(6) }}</span></div>
        <div class="text">{{ data.docs[d.id] }}</div>
        <div class="kv quiet">
          <span class="move" v-if="mode!=='learner'">{{ d.change }}</span>
          <strong v-if="reveal">{{ d.supports?'标为支持':'未标为支持' }}</strong>
        </div>
      </article>
    </div>
    <div class="quiet">每组取自 Lab89 保存的前四条。支持标注只在排完名后对照，未用它调整次序。这里不启动模型。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
select { display:block; width:100%; min-height:44px; margin-top:.25em; text-overflow:ellipsis; }
.query { margin:.65em 0; font-weight:600; }
.tools { gap:.35em; margin:.55em 0; }
.tools button { flex:auto; min-height:44px; padding:.3em .45em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
details { margin:.5em 0; }
summary,.switch { cursor:pointer; }
.switch { display:flex; align-items:center; gap:.4em; min-height:44px; }
input { margin:0; flex:none; width:1.15em; height:1.15em; accent-color:var(--mark); }
input:focus-visible,summary:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
.summary,.length { color:var(--mark); font-weight:600; }
article { border-left:3px solid var(--vp-c-divider); padding:.45em .7em; margin:.55em 0; background:var(--tint); overflow-wrap:anywhere; }
article.match { border-color:var(--mark); }
.match strong { color:var(--mark); }
.kv:empty { display:none; }
</style>
