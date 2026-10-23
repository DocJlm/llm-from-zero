<script setup>
import {computed,ref,useId} from 'vue'
import {meanTeacher,conditionalTeacher,mergePartials} from '../utils/sparse-blocks.mjs'
const uid=useId(),mode=ref('mean'),headA=ref(90),headB=ref(20),massA=ref(90),massB=ref(30),ratio=ref(9)
const result=computed(()=>mode.value==='mean'?meanTeacher(headA.value,headB.value):mode.value==='support'?conditionalTeacher(massA.value,massB.value):mergePartials(ratio.value))
const format=n=>mode.value==='combine'?n.toFixed(3):(100*n).toFixed(2)+'%'
const correctLabel=computed(()=>mode.value==='combine'?'按LSE质量加权':mode.value==='support'?'各头先归一化，再平均':'先softmax，再平均概率')
const wrongLabel=computed(()=>mode.value==='combine'?'错误：局部输出直接平均':mode.value==='support'?'错误：完整分布先平均':'错误：logit先平均')
const note=computed(()=>mode.value==='combine'?'两个局部输出仍是0与10；改变分母质量就会改变合并结果。块数相同不代表概率质量相同。':mode.value==='support'?'每头保留两项，它们内部的条件比例固定为8:1和1:2。先归一化会给两头相同权重；先平均则让保留质量大的头获得更大权重。':'概率平均是两个归一化分布的逐项平均。平均logit相当于另一种合并规则，一般不会得到同一教师。')
const reset=()=>{mode.value='mean';headA.value=90;headB.value=20;massA.value=90;massB.value=30;ratio.value=9}
</script>
<template>
  <section class="branch-lab probability-merge-lab" data-probability-merge :aria-labelledby="uid+'-title'">
    <header><span>平均之前，先问平均什么</span><small>原创两项分布算例</small></header>
    <h3 :id="uid+'-title'">同样两个数，三种容易算错的地方</h3>
    <div class="branch-actions" role="group" aria-label="选择概率算例"><button type="button" :aria-pressed="mode==='mean'" @click="mode='mean'">概率还是logit</button><button type="button" :aria-pressed="mode==='support'" @click="mode='support'">先截取还是先平均</button><button type="button" :aria-pressed="mode==='combine'" @click="mode='combine'">分块输出怎么合并</button></div>
    <div v-if="mode==='mean'" class="pm-controls"><label :for="uid+'-a'">头A给第1项的概率：{{headA}}%<input :id="uid+'-a'" v-model.number="headA" data-control="head-a" type="range" min="1" max="99" step="1"></label><label :for="uid+'-b'">头B给第1项的概率：{{headB}}%<input :id="uid+'-b'" v-model.number="headB" data-control="head-b" type="range" min="1" max="99" step="1"></label></div>
    <div v-else-if="mode==='support'" class="pm-controls"><label :for="uid+'-ma'">头A保留下来的总质量：{{massA}}%<input :id="uid+'-ma'" v-model.number="massA" data-control="mass-a" type="range" min="1" max="99" step="1"></label><label :for="uid+'-mb'">头B保留下来的总质量：{{massB}}%<input :id="uid+'-mb'" v-model.number="massB" data-control="mass-b" type="range" min="1" max="99" step="1"></label><p>只保留第1、2项，第3项被截掉。完整分布分别为：</p><ul><li v-for="(head,i) in result.heads" :key="i">头{{i===0?'A':'B'}}：[{{head.map(x=>(x*100).toFixed(2)+'%').join('，')}}]</li></ul></div>
    <div v-else class="pm-controls"><p>块A的局部输出为0，块B为10；各块只有一个token。softmax分母的质量比为1 : {{ratio}}。</p><label :for="uid+'-ratio'">块B相对质量：{{ratio}}<input :id="uid+'-ratio'" v-model.number="ratio" data-control="ratio" type="range" min="1" max="20" step="1"></label></div>
    <div class="pm-comparison" aria-live="polite"><div><span>{{correctLabel}}</span><strong data-value="correct">{{format(result.correct)}}</strong></div><div><span>{{wrongLabel}}</span><strong data-value="wrong">{{format(result.wrong)}}</strong></div></div>
    <p class="pm-difference" aria-live="polite">{{mode==='combine'?'输出绝对差':'第1项概率相差'}}：<b data-value="difference">{{mode==='combine'?Math.abs(result.correct-result.wrong).toFixed(3):(Math.abs(result.correct-result.wrong)*100).toFixed(2)+'个百分点'}}</b></p>
    <p class="pm-note">{{note}} 数值按显示精度舍入，滑块不执行模型训练。</p>
    <button type="button" @click="reset">恢复概率算例</button>
  </section>
</template>
<style scoped>
.pm-controls{display:grid;gap:.8rem;margin:1rem 0}.pm-controls label{display:flex;flex-direction:column;gap:.5rem;line-height:1.6;font-size:.9rem}.pm-controls input{width:100%;accent-color:var(--vp-c-brand-1)}.pm-controls p{margin:.2rem 0!important;font-size:.9rem}.pm-controls ul{margin:0!important;font-size:.8rem;padding-left:1.25rem;overflow-wrap:anywhere}.pm-comparison{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem;margin:1rem 0}.pm-comparison>div{min-width:0;border-top:3px solid var(--vp-c-divider);padding:.8rem 0}.pm-comparison>div:first-child{border-color:var(--vp-c-brand-1)}.pm-comparison span,.pm-comparison strong{display:block}.pm-comparison span{font-size:.8rem;line-height:1.5}.pm-comparison strong{font-size:1.8rem;margin-top:.4rem;font-variant-numeric:tabular-nums}.pm-difference{font-size:.9rem}.pm-note{font-size:.85rem;color:var(--vp-c-text-2)}@media(max-width:480px){.pm-comparison{grid-template-columns:1fr}.pm-comparison strong{font-size:1.5rem}.pm-controls ul{font-size:.78rem}}
</style>
