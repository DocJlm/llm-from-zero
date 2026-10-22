<script setup>
import {computed,ref,useId} from 'vue'
import {responseWeights} from '../utils/cispo.mjs'
const uid=useId(),positive=ref(2),negative=ref(8),positiveB=ref(2),negativeB=ref(2),two=ref(false)
const groups=computed(()=>[{positive:positive.value,negative:negative.value},...(two.value?[{positive:positiveB.value,negative:negativeB.value}]:[])])
const result=computed(()=>responseWeights(groups.value)),n=x=>Number(x.toFixed(6)).toString()
function reset(){positive.value=2;negative.value=8;positiveB.value=2;negativeB.value=2;two.value=false}
function equal(){positive.value=negative.value=8;positiveB.value=negativeB.value=2}
</script>
<template>
  <section class="branch-lab length-workbench" data-response-length :aria-labelledby="uid+'-title'">
    <header><span>长度权重工作台</span><small>先在题组内算，再对题组平均</small></header>
    <h3 :id="uid+'-title'">一正一负，为什么没有抵消？</h3>
    <p>每题固定两份回答，优势分别＋1、−1。改变有效回答长度，观察归一化给它们多少权重。</p>
    <div class="branch-actions"><button type="button" @click="equal">让每题两份回答等长</button><label class="branch-check"><input v-model="two" type="checkbox">加入题组B，比较跨题分母</label></div>
    <fieldset><legend>题组A</legend><div class="branch-controls"><label :for="uid+'-positive'">好回答（＋1）：{{positive}}词<input :id="uid+'-positive'" v-model.number="positive" type="range" min="1" max="32" data-control="positive"></label><label :for="uid+'-negative'">差回答（−1）：{{negative}}词<input :id="uid+'-negative'" v-model.number="negative" type="range" min="1" max="32" data-control="negative"></label></div></fieldset>
    <fieldset v-if="two"><legend>题组B</legend><div class="branch-controls"><label :for="uid+'-positiveB'">好回答（＋1）：{{positiveB}}词<input :id="uid+'-positiveB'" v-model.number="positiveB" type="range" min="1" max="32" data-control="positiveB"></label><label :for="uid+'-negativeB'">差回答（−1）：{{negativeB}}词<input :id="uid+'-negativeB'" v-model.number="negativeB" type="range" min="1" max="32" data-control="negativeB"></label></div></fieldset>
    <div v-for="(g,i) in result.groups" :key="i" class="question-result"><b>题组{{i?'B':'A'}}</b><div class="weight-split" role="img" :aria-label="`好回答占${n(g.positiveWeight*100)}%，差回答占${n(g.negativeWeight*100)}%`"><span :style="{width:g.positiveWeight*100+'%'}"></span><i :style="{width:g.negativeWeight*100+'%'}"></i></div><p>词元平均：好回答权重{{n(g.positiveWeight)}}，差回答权重{{n(g.negativeWeight)}}。<br>系数质量＝（{{g.positive}}−{{g.negative}}）÷{{g.total}}＝<strong :data-value="'group'+i">{{n(g.tokenMass)}}</strong></p></div>
    <div class="branch-metrics" aria-live="polite"><div><span>每份回答平均，再平均题组</span><strong data-value="sample">{{n(result.sampleMass)}}</strong></div><div><span>每题词元平均，再平均题组</span><strong data-value="token">{{n(result.tokenMass)}}</strong></div><div v-if="two"><span>错误：混合所有题目的词元</span><strong data-value="pooled">{{n(result.pooledMass)}}</strong></div></div>
    <p v-if="two" class="branch-condition">正确跨题平均时，A和B各占1/2；混合全部{{result.total}}词，会让词多的题组占更大比重。两者{{Math.abs(result.tokenMass-result.pooledMass)<1e-12?'此时碰巧相同，不代表公式等价。':'此时给出不同结果。'}}</p>
    <p class="branch-note">蓝色表示好回答、灰色表示差回答，条长表示该题的词元权重。这里的数是标量优势系数质量；真实各词的参数导数可能不同，不能把负数直接当作网络净梯度。prompt和补齐位置不计入有效长度。</p>
    <button type="button" @click="reset">恢复2词与8词</button>
  </section>
</template>
<style scoped>
.length-workbench fieldset{border:1px solid var(--vp-c-divider);border-radius:8px;margin:1rem 0;padding:.6rem .8rem}.length-workbench legend{font-weight:650;padding:0 .4rem}.question-result{padding:.85rem;background:var(--vp-c-bg);border-radius:8px;margin:.8rem 0}.question-result p{font-size:.9rem;margin:.6rem 0 0}.weight-split{display:flex;width:100%;height:18px;margin:.6rem 0;border-radius:3px;overflow:hidden}.weight-split span{background:var(--vp-c-brand-1)}.weight-split i{background:var(--vp-c-text-3);border-left:2px solid var(--vp-c-bg)}.length-workbench .branch-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.length-workbench .branch-metrics>div:last-child:nth-child(3){grid-column:1/-1}@media(max-width:480px){.length-workbench .branch-metrics{grid-template-columns:1fr}.length-workbench .branch-metrics>div{display:flex;align-items:center;justify-content:space-between;gap:.6rem}.length-workbench .branch-metrics strong{flex:none}}
</style>
