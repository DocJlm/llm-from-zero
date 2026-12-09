<script setup>
import { computed, ref, watch, useId } from 'vue'
import data from '../data/capability-project-examples.json'
import links from '../data/answer-pairs.json'
import { answerText, outcomeNames } from '../utils/capability-project.mjs'
import { cells, modes, makeGroups, countPairs, frequentAnswers } from '../utils/answer-pairs.mjs'

const uid=useId()
const model=ref('lora-17081'), split=ref('train'), task=ref('copy'), mode=ref('question')
const selected=ref('g000')
const groups=computed(()=>makeGroups(data,links,model.value,split.value,task.value))
const counts=computed(()=>countPairs(groups.value,mode.value))
const top=computed(()=>frequentAnswers(groups.value,'after')[0])
const unit=computed(()=>mode.value==='question'?'题':'组')
const sides={before:'基座',after:'适配后'}
const label=m=>m.replace('full-','全量 · ').replace('lora-','LoRA · ')
const name=g=>task.value==='copy'?String(g.truth):g.parent

watch([task,split],()=>{selected.value=groups.value[0].parent},{flush:'sync'})
function reset(){
  model.value='lora-17081'
  split.value='train'
  task.value='copy'
  mode.value='question'
  selected.value='g000'
}
</script>

<template>
  <section class="answer-pairs" :aria-labelledby="uid">
    <header><strong :id="uid">同一批回答，怎么算对？</strong><button type="button" @click="reset">复位</button></header>
    <div class="pickers">
      <label>适配模型
        <select v-model="model">
          <option v-for="m in data.model_order.slice(1)" :key="m" :value="m">{{ label(m) }}</option>
        </select>
      </label>
      <label>旧题材料
        <select v-model="split">
          <option value="train">训练题</option><option value="validation">开发题</option><option value="confirmation">确认题</option>
        </select>
      </label>
      <label>旧任务
        <select v-model="task"><option value="copy">复制</option><option value="lookup">查找</option></select>
      </label>
    </div>
    <div role="group" aria-label="计分规则" class="units">
      <button v-for="(title,key) in modes" :key="key" type="button" :data-unit="key"
        :aria-pressed="mode===key" @click="mode=key">{{ title }}</button>
    </div>
    <div class="results" aria-live="polite" aria-atomic="true">
      <div class="totals">
        <div v-for="(title,side) in sides" :key="side"><span>{{ title }}答对</span>
          <strong :data-side="side">{{ counts[side] }} / {{ counts.n }} {{ unit }}</strong>
        </div>
      </div>
      <div class="retention">
        <template v-if="counts.retention===null">保持率无法计算。基座答对 0 {{ unit }}，没有可用的分母。</template>
        <template v-else>基座答对的 {{ counts.before }} {{ unit }}中，保留 {{ counts.ids.kept.length }} {{ unit }}，保持率为 {{ counts.ids.kept.length }}/{{ counts.before }}。</template>
      </div>
    </div>
    <div class="tally">
      <span v-for="(title,key) in cells" :key="key">{{ title }} <b :data-cell="key">{{ counts.ids[key].length }}</b></span>
    </div>
    <div class="hint">每行是同一事实的两种问法。点开一行，核对两份完整作答。</div>
    <div class="line headings"><span>{{ task==='copy'?'要复制':'组号' }}</span><span>基座</span><span>适配后</span><span>配对结果</span></div>
    <div v-for="(g,i) in groups" :key="g.parent" class="group">
      <button type="button" class="line fact" :aria-expanded="selected===g.parent" :data-parent="g.parent"
        @click="selected=selected===g.parent?null:g.parent">
        <span><span aria-hidden="true">{{ selected===g.parent?'−':'+' }}</span> {{ name(g) }}</span>
        <span v-for="(_,side) in sides" :key="side" class="marks">
          <span v-for="a in g.items" :key="a.key" :class="{hit:a[side].correct}">{{ a.key }}{{ a[side].correct?'对':'错' }}</span>
        </span>
        <span class="change">
          <span v-for="(k,j) in counts.rows[i]" :key="j" :data-pair="k">{{ mode==='question'?g.items[j].key+' ':'' }}{{ cells[k] }}</span>
        </span>
      </button>
      <div v-if="selected===g.parent" class="answers">
        <div class="target">参考整数 <b>{{ g.truth }}</b> · {{ g.parent }}</div>
        <div v-for="a in g.items" :key="a.key" class="item">
          <strong>问法 {{ a.key }}</strong>
          <div class="question">{{ a.q.user }}</div>
          <div v-for="(title,side) in sides" :key="side" class="original">
            <span>{{ title }} · {{ outcomeNames[a[side].raw.score.outcome] }} · {{ a[side].raw.normal_end?'正常结束':'未正常结束' }}</span>
            <code>{{ answerText(a[side].raw) }}</code>
          </div>
        </div>
      </div>
    </div>
    <div class="repeat">
      <strong>适配后，出现最多的一份输出</strong>
      <code>{{ answerText(top.answer.raw) }}</code>
      <span>问法 a 出现 {{ top.a }} 次，问法 b 出现 {{ top.b }} 次，共 {{ top.a+top.b }} / {{ groups.length*2 }} 题。</span>
      <span>按完整生成编号统计。并列时只显示其中一份。</span>
    </div>
    <div class="hint">原 CPU 实验记录。按组统计是事后补算。{{ split==='train'?'当前材料在训练时出现过。':'材料已由作者查看。' }}</div>
  </section>
</template>

<style scoped>
.answer-pairs { --blue:#205c8d; --soft:#e9f3fb; --green:#146345; --warm:#994417; --rule:var(--vp-c-divider); container-type:inline-size; margin:24px 0; border:1px solid var(--rule); border-top:3px solid var(--blue); border-radius:6px; padding:clamp(12px,3vw,22px); background:var(--vp-c-bg); font-size:15px; line-height:1.65; font-variant-numeric:tabular-nums; }
.dark .answer-pairs { --blue:#a1d4ff; --soft:#203748; --green:#8bdcbe; --warm:#ffbe91; }
header,.tally { display:flex; align-items:center; justify-content:space-between; gap:8px; }
header strong { font-size:18px; }
button,select { min-height:44px; border-radius:5px; border:1px solid var(--rule); cursor:pointer; font:inherit; color:var(--vp-c-text-1); background:var(--vp-c-bg); }
button:focus-visible,select:focus-visible { position:relative; z-index:1; outline:3px solid var(--blue); outline-offset:2px; }
header button { padding:4px 12px; white-space:nowrap; color:var(--blue); }
.pickers,.units { display:grid; grid-template-columns:1.6fr 1fr 1fr; gap:10px; margin:18px 0; }
label { font-weight:600; min-width:0; }
select { display:block; width:100%; margin-top:5px; padding:6px; appearance:auto; }
.units { grid-template-columns:repeat(3,1fr); gap:6px; }
.units button { padding:6px 2px; }
.units button[aria-pressed=true] { background:var(--blue); color:var(--vp-c-bg); font-weight:bold; border-color:var(--blue); }
.results { background:var(--soft); padding:14px; border-left:3px solid var(--blue); }
.totals { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
.totals strong { display:block; font-size:clamp(17px,5cqw,23px); color:var(--blue); }
.retention { margin-top:8px; }
.tally { padding:12px 0; border-bottom:1px solid var(--rule); }
.hint,.repeat span { margin:14px 0 8px; color:var(--vp-c-text-2); font-size:14px; }
.line { display:grid; width:100%; grid-template-columns:1fr 1.2fr 1.2fr 1.55fr; gap:4px; align-items:center; text-align:center; }
.line>span:first-child { text-align:left; }
.headings { font-weight:600; padding:8px 0; }
.group { border-top:1px solid var(--rule); }
.fact { padding:8px 0; border:0; border-radius:0; }
.fact[aria-expanded=true],.fact:hover { background:var(--vp-c-bg-soft); }
.fact>span:first-child { color:var(--blue); font-weight:600; }
.marks,.change { display:flex; gap:8px; justify-content:center; color:var(--vp-c-text-2); }
.hit,[data-pair=gained],[data-pair=kept] { color:var(--green); font-weight:600; }
[data-pair=lost] { color:var(--warm); font-weight:600; }
.answers { padding:10px 12px 16px; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; background:var(--vp-c-bg-soft); border-bottom:2px solid var(--blue); }
.target { grid-column:1/-1; color:var(--blue); }
.question, .answer-pairs code { display:block; font-size:13px; line-height:1.55; white-space:pre-wrap; overflow-wrap:anywhere; color:var(--vp-c-text-1); }
.question { margin:4px 0; }
.original { margin-top:10px; font-size:13px; }
.answer-pairs code { padding:6px; margin-top:4px; background:var(--vp-c-bg); }
.repeat { background:var(--vp-c-bg-soft); padding:14px; margin:14px 0; }
.repeat span { display:block; margin:6px 0 0; }
@container (max-width:470px) {
  .pickers { grid-template-columns:1fr 1fr; }
  label:first-child { grid-column:span 2; }
  .answers { grid-template-columns:minmax(0,1fr); }
  .item+.item { border-top:1px solid var(--rule); padding-top:12px; }
  .marks,.change { flex-direction:column; gap:0; }
  .line { grid-template-columns:1fr .9fr .9fr 1fr; font-size:14px; }
  .units,.tally { font-size:clamp(13px,4cqw,15px); gap:4px; }
  .units button { padding:6px 1px; }
}
</style>
