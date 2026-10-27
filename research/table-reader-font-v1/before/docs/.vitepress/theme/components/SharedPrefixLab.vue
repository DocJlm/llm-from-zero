<script setup>
import {computed,ref,useId} from 'vue'
import {prefixExample,prefixPresets} from '../utils/forge.mjs'
const uid=useId(),preset=ref(0),theta=ref(50),mode=ref('shared')
const result=computed(()=>prefixExample(preset.value,theta.value/100,mode.value))
const n=x=>Number(x.toFixed(6)).toString()
const reset=()=>{preset.value=0;theta.value=50;mode.value='shared'}
</script>
<template>
  <section class="branch-lab prefix-workbench" data-shared-prefix :aria-labelledby="uid+'-title'">
    <header><span>前缀与损失账本</span><small>计算共享后，哪一份权重还在？</small></header>
    <h3 :id="uid+'-title'">同一段前缀，五次计分</h3>
    <div class="branch-controls">
      <label :for="uid+'-theta'">参数θ <b>{{theta/100}}</b><input :id="uid+'-theta'" v-model.number="theta" data-control="theta" type="range" min="-100" max="200" step="1"></label>
      <label :for="uid+'-preset'">选择输入数字<select :id="uid+'-preset'" v-model.number="preset" data-control="preset"><option v-for="(p,i) in prefixPresets" :key="i" :value="i">例{{i+1}}：{{p.join('、')}}</option></select></label>
      <label :for="uid+'-mode'">比较的计算方式<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option value="shared">共享计算，保留全部损失</option><option value="dedup">错误：删除重复损失</option><option value="flat">错误：兄弟分支互相可见</option></select></label>
    </div>
    <div class="prefix-paths"><p v-for="(path,i) in result.paths" :key="i"><b>样本{{'ABCD'[i]}}</b><span>{{path.join(' → ')}}</span><small>前两项是输入，其余逐项预测</small></p></div>
    <div class="branch-metrics" aria-live="polite"><div><span>原始计分项</span><strong data-value="terms">{{result.termCount}}</strong></div><div><span>计分使用的不同前缀</span><strong data-value="prefixes">{{result.distinctPrefixes}}</strong></div><div><span>当前保留的计分项</span><strong data-value="kept">{{result.keptTerms}}</strong></div></div>
    <div class="prefix-ledger" tabindex="0" role="region" aria-label="五项损失权重表，可横向滚动"><table><thead><tr><th>样本</th><th>此前输入</th><th>下一目标</th><th>损失系数</th><th>当前处理</th></tr></thead><tbody><tr v-for="(row,i) in result.terms" :key="i" :class="{removed:mode==='dedup'&&row.duplicate}"><td>{{'ABCD'[row.sample]}}</td><td>{{row.prefix.join('、')}}</td><td>{{row.target}}</td><td>{{row.weight===.25?'1/4':'1/8'}}</td><td>{{mode==='dedup'&&row.duplicate?'错误删去':mode==='flat'&&row.prefix.length===3?'混入其他分支的5':'保留'}}</td></tr></tbody></table></div>
    <div class="prefix-results" aria-live="polite"><div><span>逐请求参考loss</span><strong data-value="referenceLoss">{{n(result.reference.loss)}}</strong><span>参考梯度</span><strong data-value="referenceGradient">{{n(result.reference.gradient)}}</strong></div><div><span>当前方式loss</span><strong data-value="loss">{{n(result.chosen.loss)}}</strong><span>当前梯度</span><strong data-value="gradient">{{n(result.chosen.gradient)}}</strong></div></div>
    <p class="branch-condition" aria-live="polite">损失差：<b data-value="lossDifference">{{n(result.lossDifference)}}</b>；梯度差：<b data-value="gradientDifference">{{n(result.gradientDifference)}}</b>。{{mode==='shared'?'计算可以复用，每个原样本的权重仍然保留。':mode==='dedup'?'C的第一项目标与B相同，但仍属于C自己的损失，不能删掉。':'C的长前缀被混入样本A的目标5；目标数据没改，模型看到的状态却变了。'}}</p>
    <p class="branch-note">用查询和键均为0的标量因果注意力，把前缀特征取为输入均值；预测是θ×均值，loss是平方误差的一半。四样本等权，样本C有两个目标，各占1/8。这是可手算模型，不是M2训练或加速曲线。把θ移到0时，错误分支可能具有相同loss而梯度不同。</p>
    <button type="button" @click="reset">恢复前缀例1</button>
  </section>
</template>
<style scoped>
.prefix-paths{display:grid;gap:.35rem;margin:.9rem 0}.prefix-paths p{margin:0!important;display:flex;flex-wrap:wrap;gap:.3rem .7rem;align-items:baseline;border-bottom:1px solid var(--vp-c-divider);padding:.4rem 0}.prefix-paths span{font-variant-numeric:tabular-nums}.prefix-paths small{width:100%;color:var(--vp-c-text-2)}.prefix-ledger{max-width:100%;overflow-x:auto;margin:1rem 0;border:1px solid var(--vp-c-divider);border-radius:8px}.prefix-ledger:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}.prefix-ledger table{display:table;margin:0;width:100%;min-width:430px;white-space:nowrap}.prefix-ledger td,.prefix-ledger th{padding:.45rem .6rem!important}.prefix-ledger tr.removed td{background:var(--vp-c-bg-soft);text-decoration:line-through;color:var(--vp-c-text-2)}.prefix-results{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}.prefix-results>div{display:grid;gap:.35rem;padding:.8rem;border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg)}.prefix-results strong{font-size:1.25em;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.prefix-results span{color:var(--vp-c-text-2)}.prefix-workbench .branch-metrics>div{display:flex;flex-direction:column;justify-content:space-between}@media(max-width:480px){.prefix-results{grid-template-columns:1fr}.prefix-results>div{grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:.5rem}.prefix-workbench .branch-metrics{grid-template-columns:1fr}.prefix-workbench .branch-metrics>div{flex-direction:row;align-items:center;gap:.6rem}.prefix-workbench .branch-metrics strong{flex:none}.prefix-workbench .branch-condition{overflow-wrap:anywhere}}
</style>
