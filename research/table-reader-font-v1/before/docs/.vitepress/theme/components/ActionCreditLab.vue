<script setup>
import {computed,ref,useId} from 'vue'
import {actionCredit} from '../utils/action-credit.mjs'
const uid=useId(),gamma=ref(1),lambda=ref(.9),observations=ref(1),observationValue=ref(8),reward=ref(1),truncated=ref(false)
const result=computed(()=>actionCredit({gamma:gamma.value,lambda:lambda.value,observations:observations.value,observationValue:observationValue.value,reward:reward.value,bootstrap:truncated.value ? 0.6 : 0}))
const n=x=>x.toFixed(6)
function reset(){gamma.value=1;lambda.value=.9;observations.value=1;observationValue.value=8;reward.value=1;truncated.value=false}
function truncationExample(){gamma.value=.9;lambda.value=.8;observations.value=1;observationValue.value=8;reward.value=0;truncated.value=true}
</script>
<template>
  <section class="branch-lab" data-action-credit :aria-labelledby="uid+'-title'">
    <header><span>动作链工作台</span><small>两次动作 · 固定价值估计</small></header>
    <h3 :id="uid+'-title'">把观察的loss乘0，就已经处理对了吗？</h3>
    <p>这里把两动作的价值固定为0.2、0.4，首动作奖励0。正确计算沿动作链递推；错误示范先把观察也当递推节点，再只留下动作项。</p>
    <div class="branch-controls">
      <label :for="uid+'-gamma'">折扣 γ：{{gamma.toFixed(1)}}<input :id="uid+'-gamma'" v-model.number="gamma" type="range" min="0" max="1" step=".1"></label>
      <label :for="uid+'-lambda'">递推系数 λ：{{lambda.toFixed(1)}}<input :id="uid+'-lambda'" v-model.number="lambda" type="range" min="0" max="1" step=".1"></label>
      <label :for="uid+'-observations'">插入观察节点数<select :id="uid+'-observations'" v-model.number="observations"><option v-for="v in [0,1,2,3,4]" :key="v" :value="v">{{v}}</option></select></label>
      <label :for="uid+'-value'">观察节点的示意V值<select :id="uid+'-value'" v-model.number="observationValue"><option v-for="v in [8,0,-8]" :key="v" :value="v">{{v}}</option></select></label>
      <label :for="uid+'-reward'">末动作奖励<select :id="uid+'-reward'" v-model.number="reward"><option :value="1">1</option><option :value="0">0</option></select></label>
      <label class="branch-check"><input v-model="truncated" type="checkbox">仅因时限截断，末端bootstrap设为0.6</label>
    </div>
    <p class="branch-note">未勾选表示真正终止，bootstrap为0。观察内容仍会影响下一状态；本例特意固定动作V，只隔离“观察占不占递推节点”的差异。</p>
    <ol class="branch-timeline" aria-label="动作与观察节点"><li v-for="(row,i) in result.trace" :key="i" :class="'is-'+row.kind"><b>{{row.label}}</b><span>V={{row.value}}，奖励{{row.reward}}</span></li></ol>
    <div class="branch-metrics" aria-live="polite"><div><span>动作链的A₁</span><strong data-value="correct-first">{{n(result.correct.advantage[0])}}</strong></div><div><span>错误递推后的A₁</span><strong data-value="wrong-first">{{n(result.wrong[0])}}</strong></div><div><span>第二动作的A₂（两者相同）</span><strong data-value="second">{{n(result.correct.advantage[1])}}</strong></div></div>
    <div class="branch-scroll" tabindex="0" role="region" aria-label="优势递推关键量，可横向滚动"><table><caption>δ₁ = r₁ + γV₂ − V₁；A₁ = δ₁ + γλA₂。</caption><thead><tr><th scope="col">量</th><th scope="col">沿动作链</th><th scope="col">错误地经过观察</th></tr></thead><tbody><tr><th scope="row">第一步TD差</th><td data-value="correct-delta">{{n(result.correct.deltas[0])}}</td><td data-value="wrong-delta">{{n(result.trace[0].wrongDelta)}}</td></tr><tr><th scope="row">A₂传到A₁的系数</th><td data-value="correct-discount">{{n(result.nextActionDiscount)}}</td><td data-value="wrong-discount">{{n(result.wrongNextActionDiscount)}}</td></tr><tr><th scope="row">最终A₁之差（错−对）</th><td colspan="2" data-value="error">{{n(result.error)}}</td></tr></tbody></table></div>
    <p class="branch-condition" data-value="condition">{{Math.abs(result.error)<1e-10?'当前参数下两种结果恰好相等；例如γ=λ=1时可发生望远镜相消，不能由这个特例证明一般写法正确。':'观察处的loss即使为0，已经算进动作优势里的差异也不会被擦掉。'}} 改观察节点数或V值，再看哪一栏保持不变。</p>
    <div class="branch-actions"><button type="button" @click="reset">恢复论文带读手算例</button><button type="button" @click="truncationExample">查看时限截断例</button></div>
  </section>
</template>
