<script setup>
import {computed,ref,useId} from 'vue'
import {gaeExample,tokenMeanExample} from '../utils/seed-lab.mjs'
const uid=useId(),length=ref(64),alpha=ref(1),longLength=ref(8)
const feedback=computed(()=>gaeExample(length.value,alpha.value)),means=computed(()=>tokenMeanExample(longLength.value))
const number=x=>x===null?'不可采用':x.toFixed(6)
</script>
<template>
 <section class="branch-lab seed-advantage" data-seed-advantage :aria-labelledby="uid+'-title'">
  <header><span>02 / 反馈与分母</span><small>有限算例 · 不是模型成绩</small></header>
  <h3 :id="uid+'-title'">最后得到的1分，开头还能收到多少</h3>
  <p>先设所有价值预测为0、折扣γ为1，只有最后一步奖励1。此时看到的是终点误差的传播系数。</p>
  <label :for="uid+'-length'">回答长度：{{length}} 个动作</label><input :id="uid+'-length'" v-model.number="length" data-control="gae-length" type="range" min="1" max="128" step="1">
  <label :for="uid+'-alpha'">长度公式中的α</label><select :id="uid+'-alpha'" v-model.number="alpha" data-control="gae-alpha"><option :value="1">1：本书短序列算例</option><option :value=".05">0.05：VAPO报告配置</option></select>
  <p class="branch-condition" aria-live="polite" data-value="gae-domain">λ = 1 − 1/(αL) = {{feedback.lambda.toFixed(4)}}。{{feedback.valid?'当前落在[0, 1)内。':'当前越出允许范围；不计算传播系数，也不暗中截断成0。'}}</p>
  <div class="seed-table"><table><caption>相同终点奖励，两种传播设置</caption><thead><tr><th>位置</th><th>固定λ＝0.95</th><th>长度λ</th></tr></thead><tbody><tr v-for="(row,index) in feedback.rows" :key="index"><th>{{row.label}}（{{row.position}}）</th><td :data-value="'gae-fixed-'+index">{{number(row.fixed)}}</td><td :data-value="'gae-adaptive-'+index">{{number(row.adaptive)}}</td></tr></tbody></table></div>
  <p class="branch-note">真实GAE还包含各步价值预测与误差。这里不是动作概率，也没有证明更大的系数一定带来更好训练。</p>
  <h4>再改回答长度，观察谁在分母里</h4>
  <p>第一份回答2个token，每项loss为1；第二份每项loss为3。</p>
  <label :for="uid+'-long'">第二份回答：{{longLength}} 个token</label><input :id="uid+'-long'" v-model.number="longLength" data-control="mean-length" type="range" min="1" max="12" step="1">
  <dl class="mean-values" aria-live="polite"><div><dt>先各句平均，再平均</dt><dd data-value="mean-response">{{means.sequenceMean.toFixed(3)}}</dd></div><div><dt>全体 {{means.tokens}} 个token同权</dt><dd data-value="mean-token">{{means.tokenMean.toFixed(3)}}</dd></div></dl>
  <p class="branch-note">改变归约权重，不会凭空增加逐步奖励；长回答的每个token同权，也不等于每个提示同权。</p>
 </section>
</template>
<style scoped>
.seed-advantage{border-top:3px solid #ae5d35}.seed-advantage label{display:block;font-weight:650;font-size:.9rem;margin:.8rem 0 .4rem}.seed-advantage input{width:100%;accent-color:#ae5d35}.seed-advantage select{width:100%;box-sizing:border-box;padding:.6rem;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:.9rem}.seed-table{overflow-x:auto}.seed-table table{display:table;width:100%;font-size:calc(var(--ev-table-unit) * 13.12)}.seed-table caption{text-align:left;font-weight:600;margin:.8rem 0}.seed-table td{font-variant-numeric:tabular-nums;white-space:nowrap}.mean-values{display:grid;grid-template-columns:1fr 1fr;gap:.7rem}.mean-values>div{padding:.8rem;background:var(--vp-c-bg);border-left:3px solid #ae5d35}.mean-values dt{font-size:.87rem}.mean-values dd{margin:.5rem 0 0;font-size:1.5rem;font-variant-numeric:tabular-nums}.seed-advantage :is(select,input):focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}@media(max-width:560px){.mean-values{grid-template-columns:1fr}.seed-table table{font-size:calc(var(--ev-table-unit) * 12.32)}}
</style>
