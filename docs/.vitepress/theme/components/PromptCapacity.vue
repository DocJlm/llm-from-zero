<script setup>
import { computed, ref } from 'vue'
import { inspectPrompt } from '../utils/prompt-capacity.mjs'

const controls = [
  ['消息版本',['V0','V1','V2']],
  ['历史',['不加','加一轮']],
  ['思考开关',['关闭','开启']],
  ['预留输出',['24','64','128']]
]
const choices = ref([2,0,0,1])
const row = computed(()=>{
  const [v,h,t,r]=choices.value
  return inspectPrompt(v,!!h,!!t,[24,64,128][r])
})
</script>

<template>
  <section class="study prompt-capacity" aria-label="把实测输入放进假设的 512 词元窗口">
    <strong>预留回答后，512 个位置够吗？</strong>
    <div class="quiet">Qwen3-0.6B 固定模板与分词器，查表显示实测长度。</div>
    <div class="settings">
      <div v-for="([label,options],i) in controls" :key="label" role="group" :aria-label="label">
        <div>{{ label }}</div>
        <div class="choices">
          <button v-for="(name,j) in options" :key="name" type="button" :aria-pressed="choices[i]===j" @click="choices[i]=j">{{ name }}</button>
        </div>
      </div>
    </div>
    <div role="status" aria-atomic="true">
      <div class="sequence">{{ choices[1]?'规则 → 旧问题 → 旧回答 → 当前消息':'规则 → 当前消息' }}</div>
      <div class="result">
        <div class="kv">消息条数 <b>{{ row.count }}</b></div>
        <div class="kv">各条正文单独分词之和 <b>{{ row.bare }}</b></div>
        <div class="kv">模板化的完整输入 <b>{{ row.tokens }}</b></div>
        <div class="kv">当前材料所在区间 <b>[{{ row.start }}, {{ row.end }})</b></div>
        <div class="kv">最多还能放的输出 <b>{{ row.capacity }}</b></div>
      </div>
      <div class="ruler" aria-hidden="true">
        <i class="card" :style="{left:100*row.start/512+'%',width:100*(row.end-row.start)/512+'%'}"></i>
        <i class="room" :style="{width:100*row.capacity/512+'%'}"></i>
      </div>
      <div class="key"><span>其余输入</span><span>当前材料</span><span>可用空间</span></div>
      <div class="total">512 − {{ row.tokens }} − {{ row.output }} = {{ row.remaining }}</div>
      <strong class="verdict">{{ row.remaining<0?'超出 '+(-row.remaining):'还剩 '+row.remaining }} 个位置</strong>
      <div class="quiet">{{ row.overInput?'输入本身已多出 '+row.overInput+' 个词元，图只画前 512 个位置。':row.remaining<0?'输入放得下，留给回答的位置不够。':'长度允许这份计划，回答是否正确仍需检查。' }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.settings { margin:.75em 0; display:grid; gap:.5em; }
.settings>div { display:grid; grid-template-columns:5.1em 1fr; align-items:center; }
.choices { display:flex; gap:.3em; flex-wrap:wrap; }
.choices button { min-height:44px; flex:auto; padding:.26em .5em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.sequence,.total { font-weight:600; }
.ruler { background:var(--vp-c-brand-3); height:1em; position:relative; margin:1em 0 .35em; }
.ruler i { position:absolute; height:100%; }
.card { background:var(--alt); }
.room { right:0; background:var(--vp-c-divider); }
.key { display:flex; gap:.2em .85em; flex-wrap:wrap; font-size:.86em; }
.key span:before { content:''; display:inline-block; width:.7em; height:.7em; margin-right:.35em; background:var(--vp-c-brand-3); }
.key span:nth-child(2):before { background:var(--alt); }
.key span:last-child:before { background:var(--vp-c-divider); }
.total { margin-top:.7em; }
.verdict { color:var(--mark); }
@container (max-width:18em) { .settings>div { display:block; } }
</style>
