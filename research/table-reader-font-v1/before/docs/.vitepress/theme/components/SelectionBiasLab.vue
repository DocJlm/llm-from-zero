<script setup>
import {computed,ref,useId} from 'vue'
import {selectionDistribution} from '../utils/workflow-selection.mjs'
const uid=useId(),candidates=ref(10)
const result=computed(()=>selectionDistribution(candidates.value))
const percent=x=>(x*100).toFixed(2)+'%'
const peak=computed(()=>Math.max(...result.value.rows.map(r=>r.probability)))
const description=computed(()=>`比较${candidates.value}个同水平独立候选，选中的开发集期望正确率${percent(result.value.mean)}，独立测试期望仍为50%。`)
</script>
<template>
  <section class="branch-lab selection-lab" data-selection-bias :aria-labelledby="uid+'-title'">
    <header><span>只公布最高分，会发生什么？</span><small>20道题 · 每题真实成功率50%</small></header>
    <h3 :id="uid+'-title'">没有变强，也能挑出高分</h3>
    <div class="branch-actions" role="group" aria-label="选择候选数量"><button v-for="n in [1,2,10,100]" :key="n" type="button" :aria-pressed="candidates===n" @click="candidates=n">{{n}}个候选</button></div>
    <div class="branch-controls"><label :for="uid+'-candidates'">尝试的独立候选数 <b>{{candidates}}</b><input :id="uid+'-candidates'" v-model.number="candidates" data-control="candidates" type="range" min="1" max="100" step="1"></label></div>
    <div class="branch-metrics" aria-live="polite"><div><span>赢家开发集期望分数</span><strong data-value="mean">{{percent(result.mean)}}</strong></div><div><span>至少15题正确的概率</span><strong data-value="tail">{{percent(result.tail)}}</strong></div><div><span>独立测试期望分数</span><strong data-value="heldout">50.00%</strong></div></div>
    <figure class="score-distribution"><figcaption>被选候选的开发集分数分布</figcaption><svg viewBox="0 0 440 156" role="img" :aria-label="description"><line x1="16" y1="126" x2="434" y2="126" class="axis"/><g v-for="row in result.rows" :key="row.correct"><rect :x="18+row.correct*19.5" :y="126-row.probability/peak*106" width="14" :height="row.probability/peak*106" :class="{tail:row.correct>=15}"><title>答对{{row.correct}}题的概率：{{percent(row.probability)}}</title></rect><text v-if="row.correct%5===0" :x="25+row.correct*19.5" y="146" text-anchor="middle">{{row.correct}}</text></g></svg><p>横轴：20题中答对几题；柱高：概率，相对最高柱缩放。深色柱表示至少15题。</p></figure>
    <details class="distribution-table"><summary>查看全部21种分数的概率</summary><table><thead><tr><th scope="col">答对题数</th><th scope="col">被选候选取得该分数的概率</th></tr></thead><tbody><tr v-for="row in result.rows" :key="row.correct"><th scope="row">{{row.correct}} / 20</th><td>{{percent(row.probability)}}</td></tr></tbody></table></details>
    <p class="branch-note">这是假设题目与候选结果独立的精确概率计算，不是模型答题日志。百分比保留两位小数，0.00%也可能表示很小的非零概率。现实候选往往相关；不能用这里的数值直接修正真实评测。独立测试从未参与挑选，才保留这里的50%期望。</p>
    <button type="button" @click="candidates=10">恢复10个候选</button>
  </section>
</template>
<style scoped>
.selection-lab .branch-metrics>div{display:flex;flex-direction:column;gap:.4rem;min-width:0}.selection-lab .branch-metrics strong{font-size:1.5rem;white-space:nowrap;font-variant-numeric:tabular-nums}.score-distribution{margin:1.2rem 0}.score-distribution figcaption{font-weight:700}.score-distribution svg{width:100%;height:auto;margin-top:.6rem;overflow:visible}.score-distribution rect{fill:var(--vp-c-text-2);opacity:.42}.score-distribution rect.tail{fill:var(--vp-c-brand-1);opacity:1}.score-distribution .axis{stroke:var(--vp-c-divider)}.score-distribution text{fill:var(--vp-c-text-2);font-size:12px}.score-distribution p{font-size:.85em;color:var(--vp-c-text-2)}.distribution-table summary{cursor:pointer;font-weight:600}.distribution-table table{width:100%;font-variant-numeric:tabular-nums}.distribution-table th,.distribution-table td{text-align:right}.distribution-table th:first-child{text-align:left}@media(max-width:560px){.selection-lab .branch-metrics{grid-template-columns:1fr}.selection-lab .branch-controls{grid-template-columns:1fr}.distribution-table table{font-size:.85em}.selection-lab .branch-note{overflow-wrap:anywhere}}
</style>
<style scoped>
.selection-lab .branch-metrics>div{align-items:stretch}.selection-lab .branch-metrics span{max-width:none}.selection-lab .branch-metrics strong{text-align:left}
</style>
