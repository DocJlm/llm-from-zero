<script setup>
import {ref,computed,useId} from 'vue'
import {stateCarry,BOUNDARIES,RECOVERIES} from '../utils/state-budget.mjs'
const uid=useId(),initial=ref(0),cut=ref(2),boundary=ref('continue'),recovery=ref('ssm')
const result=computed(()=>stateCarry({initial:initial.value,cut:cut.value,boundary:boundary.value,recovery:recovery.value}))
const reset=()=>{initial.value=0;cut.value=2;boundary.value='continue';recovery.value='ssm'}
</script>
<template>
 <section class="branch-lab state-carry" data-state-carry :aria-labelledby="uid+'-title'">
  <header><span>01 / 两格记忆，一次恢复</span><small>手算示例 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">摘要回来了，上一条输入还在吗？</h3>
  <p class="state-rule">输入依次是 <b>2、−1、3、1</b>。每步用 <code>h新 = 0.5h旧 + x + 0.5q旧</code> 更新摘要，再令 <code>q新 = x</code>。q只保存下一步需要的上一条输入。</p>
  <div class="branch-controls">
   <label :for="uid+'-initial'">起始摘要 h<select :id="uid+'-initial'" v-model.number="initial" data-control="initial"><option :value="-2">−2</option><option :value="0">0</option><option :value="2">2</option></select></label>
   <label :for="uid+'-cut'">保存快照的位置<select :id="uid+'-cut'" v-model.number="cut" data-control="cut"><option :value="1">第 1 条之后</option><option :value="2">第 2 条之后</option><option :value="3">第 3 条之后</option></select></label>
   <label :for="uid+'-boundary'">快照后的第一条<select :id="uid+'-boundary'" v-model="boundary" data-control="boundary"><option v-for="(label,key) in BOUNDARIES" :key="key" :value="key">{{label}}</option></select></label>
   <label :for="uid+'-recovery'">怎样恢复<select :id="uid+'-recovery'" v-model="recovery" data-control="recovery"><option v-for="(label,key) in RECOVERIES" :key="key" :value="key">{{label}}</option></select></label>
  </div>
  <ol class="state-timeline" aria-label="连续计算的四个位置"><li v-for="row in result.reference.rows" :key="row.position" :class="{checkpoint:row.position===cut,special:row.event!=='continue'}"><small>第 {{row.position}} 条 · 输入 {{row.x}}</small><b>h = {{row.after.h}}</b><span>q = {{row.after.q}}</span><em>{{row.position===cut?'在这里存快照':row.event==='reset'?'先清两格，再写入':row.event==='padding'?'两格保持不变':'继续更新'}}</em></li></ol>
  <div class="state-snapshot"><span>快照应包含</span><b data-value="snapshot">h = {{result.snapshot.h}}，q = {{result.snapshot.q}}</b><span>本次实际恢复</span><b data-value="restored">h = {{result.restored.h}}，q = {{result.restored.q}}</b></div>
  <div class="state-comparison" aria-live="polite">
   <div><span>连续读完</span><strong data-value="referenceH" :data-number="result.reference.final.h">h = {{result.reference.final.h}}</strong><small>q = {{result.reference.final.q}}；再读入0，h变成 {{result.reference.nextH}}</small></div>
   <div><span>按当前方法恢复后读完</span><strong data-value="resumedH" :data-number="result.resumed.final.h">h = {{result.resumed.final.h}}</strong><small data-value="resumedQ" :data-number="result.resumed.final.q">q = {{result.resumed.final.q}}；再读入0，h变成 {{result.resumed.nextH}}</small></div>
  </div>
  <p class="state-verdict" data-value="match" :data-number="Number(result.sameState)">{{result.sameState?'两份状态与连续计算一致。':result.sameH?'当前摘要碰巧相同，上一条输入已不同；不能只检查这一次输出。':'恢复后的摘要已经不同，位置相同不代表状态相同。'}}</p>
  <p v-if="boundary==='reset'&&recovery!=='both'" class="branch-note">本例的新样本重置遮住了恢复错误，不能据此省略普通续读所需的快照。</p>
  <p class="branch-note">这是带一格卷积历史的原创简化，不是Mamba2完整方程。Lab147保存矩阵状态与完整卷积历史；同一题的D0/D1账本不是独立样本边界。padding不改状态，独立样本才同时清两份记忆。</p>
  <div class="branch-actions"><button type="button" @click="reset">回到只恢复摘要的例子</button></div>
 </section>
</template>
<style scoped>
.state-carry{--state-ink:#1c5b62;border-top:3px solid var(--state-ink)}.dark .state-carry{--state-ink:#9cd5d7}.state-rule{font-size:.85rem}.state-rule code{white-space:normal;overflow-wrap:anywhere}.state-timeline{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem;list-style:none!important;padding:0!important;margin:1rem 0!important}.state-timeline li{margin:0!important;min-width:0;padding:.65rem;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);overflow-wrap:anywhere}.state-timeline li.checkpoint{border-bottom:3px solid var(--state-ink)}.state-timeline li.special{border-left:3px dashed var(--state-ink)}.state-timeline small,.state-timeline b,.state-timeline span,.state-timeline em{display:block;line-height:1.8}.state-timeline small,.state-timeline em{font-size:.73rem;color:var(--vp-c-text-2);font-style:normal}.state-timeline b{color:var(--state-ink);font-size:1rem}.state-timeline span{font-size:.8rem}.state-snapshot{display:grid;grid-template-columns:1fr 1fr;gap:.35rem .7rem;border-top:1px solid var(--vp-c-divider);padding:.8rem 0;font-size:.8rem;overflow-wrap:anywhere}.state-snapshot span{color:var(--vp-c-text-2)}.state-comparison{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}.state-comparison>div{min-width:0;padding:.8rem;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);overflow-wrap:anywhere}.state-comparison span,.state-comparison small{display:block;font-size:.78rem;line-height:1.8}.state-comparison strong{display:block;font-size:1.35rem;line-height:1.9;color:var(--state-ink);font-variant-numeric:tabular-nums}.state-verdict{font-size:.85rem;font-weight:600;line-height:1.9}@media(max-width:480px){.state-comparison{grid-template-columns:1fr}.state-snapshot{grid-template-columns:1fr}}
</style>
