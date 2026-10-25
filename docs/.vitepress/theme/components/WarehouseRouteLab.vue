<script setup>
import {computed,ref,useId} from 'vue'
import {warehouseMap,warehouseExample,routeExamples} from '../utils/seed-lab.mjs'
const uid=useId(),answer=ref('C D B STOP'),budget=ref(8)
const result=computed(()=>warehouseExample(answer.value,budget.value))
const roles={A:'出发',B:'终点',C:'第一件',D:'第二件',E:'通道点',F:'通道点'}
function append(action){answer.value=(answer.value.trim()+' '+action).trim()}
</script>
<template>
 <section class="branch-lab warehouse-route" data-warehouse-route :aria-labelledby="uid+'-title'">
  <header><span>01 / 两种批改方式</span><small>原创手写对照 · 不调用模型</small></header>
  <h3 :id="uid+'-title'">写了终点，货就拿齐了吗</h3>
  <p>从A出发，先去C、再去D取货，最后在B写STOP。通道都是单向的。</p>
  <dl class="warehouse-map" aria-label="仓库单向通道表"><div v-for="node in warehouseMap.nodes" :key="node"><dt><strong>{{node}}</strong> {{roles[node]}}</dt><dd>可去 {{warehouseMap.edges.filter(e=>e[0]===node).map(e=>e[1]).join('、')}}</dd></div></dl>
  <fieldset><legend>先试一条路线</legend><div class="route-presets"><button v-for="example in routeExamples" :key="example.id" :data-preset="example.id" :aria-pressed="answer===example.text" @click="answer=example.text">{{example.label}}</button></div></fieldset>
  <label :for="uid+'-answer'">下一地点与结束动作</label>
  <textarea :id="uid+'-answer'" v-model="answer" data-control="route-answer" rows="2" maxlength="240" :aria-describedby="uid+'-hint'" />
  <p :id="uid+'-hint'" class="branch-note">用空格分开；起点A已经在输入里，不必再写一次。大小写有区别。</p>
  <div class="route-append" role="group" aria-label="在末尾添加动作"><button v-for="action in [...warehouseMap.nodes,'STOP']" :key="action" @click="append(action)">{{action}}</button><button @click="answer=''">清空</button></div>
  <label :for="uid+'-budget'">最多行动 {{budget}} 步（含STOP）</label><input :id="uid+'-budget'" v-model.number="budget" data-control="route-budget" type="range" min="3" max="12" step="1">
  <div class="route-results" aria-live="polite">
   <div><span>只看最后地点的奖励</span><strong data-value="route-flawed">{{result.flawed}} / 1</strong><small>忽略通道与取货顺序</small></div>
   <div :class="{passed:result.strict}"><span>完整规则评分</span><strong data-value="route-strict">{{result.strict}} / 1</strong><small data-value="route-reason">{{result.explanation}}</small></div>
  </div>
  <p class="branch-condition" data-value="route-count">输出 {{result.actionCount}} 个动作；这道题始终在分母里。合法绕行也可通过，并不要求复制唯一的最短字符串。</p>
 </section>
</template>
<style scoped>
.warehouse-route{border-top:3px solid #267b80}.warehouse-map{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.65rem;margin:1.2rem 0}.warehouse-map>div{border-left:2px solid var(--vp-c-divider);padding:.35rem .6rem;background:var(--vp-c-bg)}.warehouse-map dt{font-size:.85rem}.warehouse-map strong{font-family:var(--vp-font-family-mono);font-size:1.1rem;margin-right:.3rem}.warehouse-map dd{margin:0;font-size:.82rem}.warehouse-route fieldset{border:0;padding:0;margin:1rem 0}.warehouse-route legend,.warehouse-route>label{display:block;font-weight:650;font-size:.9rem;margin-bottom:.6rem}.route-presets,.route-append{display:flex;flex-wrap:wrap;gap:.45rem;margin-bottom:1rem}.route-presets button[aria-pressed=true]{border-color:#267b80;background:var(--vp-c-brand-soft)}.warehouse-route textarea{display:block;width:100%;box-sizing:border-box;resize:vertical;background:var(--vp-c-bg);color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:6px;padding:.7rem;font-family:var(--vp-font-family-mono);font-size:1rem;line-height:1.7}.warehouse-route input[type=range]{width:100%;accent-color:#267b80}.route-results{display:grid;grid-template-columns:1fr 1fr;gap:.7rem;margin-top:1rem}.route-results>div{padding:1rem;border-top:3px solid #ae5d35;background:var(--vp-c-bg)}.route-results>div:first-child{border-color:var(--vp-c-divider)}.route-results .passed{border-color:#267b80}.route-results span,.route-results strong,.route-results small{display:block}.route-results strong{font-size:1.6rem;margin:.35rem 0;font-variant-numeric:tabular-nums}.route-results small{line-height:1.7}.warehouse-route :is(button,textarea,input):focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}@media(max-width:600px){.warehouse-map{grid-template-columns:1fr 1fr}.route-results{grid-template-columns:1fr}}
</style>
