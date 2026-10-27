<script setup>
import {ref,computed,useId} from 'vue'
import {judgeAgreement,percent,ERROR_PROBS,GOOD_PROBS,SHARED_PROBS} from '../utils/proof-population.mjs'
const uid=useId(),p=ref(.1),q=ref(.9),k=ref(4),shared=ref(0),rule=ref('all')
const result=computed(()=>judgeAgreement({p:p.value,q:q.value,k:k.value,shared:shared.value,rule:rule.value}))
const expected=n=>n>0&&n<.001?n.toExponential(3):n.toFixed(3)
const reset=()=>{p.value=.1;q.value=.9;k.value=4;shared.value=0;rule.value='all'}
</script>
<template>
 <section class="branch-lab judge-agreement" data-judge-agreement :aria-labelledby="uid+'-title'">
  <header><span>01 / 判断怎样相关</span><small>原创概率模型 · 不是实测误判率</small></header>
  <h3 :id="uid+'-title'">四次同意，是四份独立证据吗？</h3>
  <div class="branch-controls">
   <label :for="uid+'-p'">单次误放错误证明的概率 p<select :id="uid+'-p'" v-model.number="p" data-control="p"><option v-for="x in ERROR_PROBS" :key="x" :value="x">{{percent(x)}}</option></select></label>
   <label :for="uid+'-q'">单次接收正确证明的概率 q<select :id="uid+'-q'" v-model.number="q" data-control="q"><option v-for="x in GOOD_PROBS" :key="x" :value="x">{{percent(x)}}</option></select></label>
   <label :for="uid+'-k'">判断次数 k：{{k}}<input :id="uid+'-k'" v-model.number="k" data-control="k" type="range" min="1" max="6" step="1"></label>
   <label :for="uid+'-shared'">共同状态的占比 α<select :id="uid+'-shared'" v-model.number="shared" data-control="shared"><option v-for="x in SHARED_PROBS" :key="x" :value="x">{{percent(x)}}</option></select></label>
   <label class="judge-rule" :for="uid+'-rule'">怎样聚合<select :id="uid+'-rule'" v-model="rule" data-control="rule"><option value="all">全部同意才接收</option><option value="majority">严格多数同意才接收</option></select></label>
  </div>
  <div class="judge-mixture" aria-label="判断相关性的两种状态">
   <div class="judge-branch independent"><b>{{percent(1-shared)}}</b><span>进入独立判断状态</span><ol><li v-for="n in k" :key="n">{{n}}</li></ol></div>
   <div class="judge-branch shared"><b>{{percent(shared)}}</b><span>所有判断共用一次结果</span><div class="judge-linked"><i v-for="n in k" :key="n">{{n}}</i></div></div>
  </div>
  <p class="judge-caption">α是这里预先设定的混合占比，不是从模型结果估出的相关系数。两种状态各自仍保持单次概率p和q。</p>
  <div class="judge-outcomes" aria-live="polite">
   <div class="wrong"><span>错误证明被接收</span><strong data-value="falseAccept" :data-number="result.falseAccept">{{percent(result.falseAccept)}}</strong><small>每一万份错误证明，期望约{{expected(result.expectedWrongPer10000)}}份被放行。</small></div>
   <div><span>正确证明被接收</span><strong data-value="goodAccept" :data-number="result.goodAccept">{{percent(result.goodAccept)}}</strong><small>正确证明被拒绝：<b data-value="falseReject" :data-number="result.falseReject">{{percent(result.falseReject)}}</b>。</small></div>
  </div>
  <p class="branch-condition" data-value="condition">{{k}}次中至少{{result.threshold}}次同意；{{shared===1?'完全共同判断时，重复调用不会把误判概率变成p的k次方。':shared===0?'当前设定为独立判断，才能使用独立事件的乘法或二项式尾概率。':'共同状态贡献αp，其余部分才按独立判断计算。'}}</p>
  <p class="branch-note">显示的是概率与期望数量，没有抽样生成训练日志。把错误放行压低，也可能拒绝更多正确证明；这个模型不能给真实裁判提供独立性证明。</p>
  <div class="branch-actions"><button type="button" @click="shared=1">让全部判断共用结果</button><button type="button" @click="reset">恢复四次独立判断</button></div>
 </section>
</template>
<style scoped>
.judge-agreement{--proof-ink:#164361;--proof-amber:#8e4b14;border-top:3px solid var(--proof-ink)}.dark .judge-agreement{--proof-ink:#9dcfe8;--proof-amber:#f3bd8b}.judge-rule{grid-column:1/-1}.judge-mixture{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--vp-c-divider);border-radius:8px;overflow:hidden}.judge-branch{padding:1rem;min-width:0;background:var(--vp-c-bg)}.judge-branch+div{border-left:1px solid var(--vp-c-divider)}.judge-branch>b{font-size:1.45rem;font-variant-numeric:tabular-nums;color:var(--proof-ink);display:block}.judge-branch>span{display:block;font-size:.78rem;margin:.3rem 0 .7rem}.judge-branch ol{list-style:none!important;padding:0!important;display:flex;gap:.4rem;flex-wrap:wrap;margin:0!important}.judge-branch li,.judge-linked i{font-style:normal;border:1px solid var(--proof-ink);border-radius:50%;width:1.7rem;height:1.7rem;display:flex;align-items:center;justify-content:center;font-size:.7rem;margin:0!important}.judge-linked{display:flex;gap:.4rem;flex-wrap:wrap;border-bottom:3px solid var(--proof-amber);padding-bottom:.5rem}.judge-linked i{border-color:var(--proof-amber);color:var(--proof-amber)}.judge-caption{font-size:.8rem;color:var(--vp-c-text-2)}.judge-outcomes{display:grid;grid-template-columns:1fr 1fr;gap:.7rem;margin:1rem 0}.judge-outcomes>div{background:var(--vp-c-bg);padding:.85rem;border-left:3px solid var(--proof-ink);min-width:0}.judge-outcomes>.wrong{border-color:var(--proof-amber)}.judge-outcomes span,.judge-outcomes small{display:block;font-size:.78rem}.judge-outcomes strong{display:block;font-family:ui-monospace,monospace;font-size:1.35rem;line-height:1.9;color:var(--proof-ink);overflow-wrap:anywhere}.judge-outcomes .wrong strong{color:var(--proof-amber)}.judge-outcomes small{color:var(--vp-c-text-2);line-height:1.7}@media(max-width:560px){.judge-outcomes{grid-template-columns:1fr}.judge-branch{padding:.65rem}.judge-branch>b{font-size:1.25rem}.judge-branch li,.judge-linked i{width:1.45rem;height:1.45rem}}
</style>
