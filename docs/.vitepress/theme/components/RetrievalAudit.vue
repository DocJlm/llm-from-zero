<script setup>
import { computed, ref } from 'vue'
import cases from '../data/retrieval-audit.json'
import { measure, depths, explain } from '../utils/retrieval-audit.mjs'

const titles = ['更新次数','学习率','未记录','无关问题','教师','访客','空白提问','上限 360','上限 359','基底超限','装不下材料','冲突','缺字段']
const ranks = {lexical:'词法',dense:'稠密',fusion:'融合',reranked:'重排',final:'最终'}
const groups = {rerank_pool:'重排池',authored_candidates:'指定材料',packet_registry:'实际资料包'}
const actors = {learner:'学习者',teacher:'教师',visitor:'访客'}
const failures = {
  not_collected:'未收集', no_visible_evidence:'没有可见材料', retrieval_rejected:'检索已拒绝',
  base_input_over_budget:'基底已超限', empty_after_budget:'没有一段放得下'
}
const id = ref('C01')
const depth = ref(3)
const row = computed(()=>cases[id.value])
const scored = computed(()=>Object.entries(row.value.order).map(([key,order])=>({
  key,...measure(order,row.value.target,depth.value)
})))
const sets = computed(()=>Object.entries(groups).filter(([key])=>key in row.value.groups)
  .map(([key,label])=>({key,label,ids:row.value.groups[key]})))
</script>

<template>
  <section class="study retrieval-audit" aria-label="逐案核对评分分母和证据">
    <label class="kv">Lab92 案例
      <select v-model="id">
        <option v-for="(key,i) in Object.keys(cases)" :key="key" :value="key">{{ key }} · {{ titles[i] }}</option>
      </select>
    </label>
    <div role="status" class="result">
      <strong>{{ actors[row.actor] }} · {{ row.query || '空白提问' }}</strong>
      <div class="target">支持记录 · {{ row.target ? row.target.join('、') || '无' : '未评定' }}</div>
      <div class="quiet membership">{{ row.macro ? '计入主平均。C01、C02、C03 各占三分之一。' : explain(id) }}</div>
    </div>
    <template v-if="scored.length">
      <div class="tools" role="group" aria-label="榜单截断深度">
        <button v-for="k in depths" type="button" :key="k" :aria-pressed="depth===k" @click="depth=k">前 {{ k }} 名</button>
      </div>
      <div class="quiet">蓝底标出支持记录。只改计分截断点，下面保存的资料包保持原样。</div>
      <div aria-live="polite">
        <div class="stage" v-for="s in scored" :key="s.key">
          <strong>{{ ranks[s.key] }}</strong>
          <div class="ids">
            <span v-for="key in s.ids" :key="key" :class="{hit:row.target.includes(key)}">{{ key }}</span>
            <span v-if="!s.ids.length">空榜</span>
          </div>
          <div class="scores">精度 {{ s.precision }} · 召回 {{ s.recall }} · RR {{ s.rr }}</div>
        </div>
      </div>
    </template>
    <div class="quiet legend">以下只查集合里有什么，不给集合算名次。</div>
    <div v-for="s in sets" :key="s.key" class="set">
      <strong>{{ s.label }}</strong>
      <div class="ids" v-if="s.ids">
        <span v-for="key in s.ids" :key="key" :class="{hit:row.target.includes(key)}">{{ key }}</span>
        <span v-if="!s.ids.length">空集</span>
      </div>
      <span v-else>{{ failures[row.packet] }}</span>
    </div>
    <div class="legend"><strong>选入评估的手写回答</strong></div>
    <div v-if="!Object.keys(row.answers).length" class="quiet">未选取回答。</div>
    <div v-for="([state,accepted],key) in row.answers" :key="key" class="answer">
      <b>{{ key }}</b>
      <span>{{ accepted===null ? '未评内容 · '+state : accepted ? '作者接受' : '作者未接受' }}</span>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
select,button { min-height:44px; }
.tools,.legend { margin-top:.85em; margin-bottom:.45em; }
.tools button { flex:auto; padding-inline:.4em; }
.study button[aria-pressed=true],.ids .hit { color:white; background:#1757ad; }
.target,.membership { margin-top:.3em; }
.stage,.set { display:grid; grid-template-columns:5.5em 1fr; align-items:baseline; gap:.25em .45em; padding:.5em 0; border-bottom:1px solid var(--vp-c-divider); }
.stage .scores { grid-column:2; color:var(--vp-c-text-2); font-size:.92em; }
.ids { display:flex; gap:.25em; flex-wrap:wrap; }
.ids span { background:var(--tint); padding:0 .3em; border-radius:.2em; }
.answer { display:grid; grid-template-columns:3em 1fr; gap:.35em; margin-top:.25em; }
@container (max-width:24em) {
  .stage,.set { grid-template-columns:1fr; }
  .stage .scores { grid-column:1; }
  select { padding-inline:.2em; }
}
</style>
