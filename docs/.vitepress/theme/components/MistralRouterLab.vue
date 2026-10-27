<script setup>
import {computed,ref,useId} from 'vue'
import {defaultLogits,expertOutputs,routeTop2,compareRoutes} from '../utils/mistral-early.mjs'
const uid=useId(),logits=ref([...defaultLogits]),wrong=ref(false),scenario=ref('reversed')
const route=computed(()=>routeTop2(logits.value)),comparison=computed(()=>compareRoutes(route.value.selected,scenario.value))
const fmt=n=>Math.abs(n)<.00005?'0':n.toFixed(4).replace(/0+$/,'').replace(/\.$/,'')
const vec=xs=>'('+xs.map(fmt).join('，')+')'
function reset(){logits.value=[...defaultLogits];wrong.value=false;scenario.value='reversed'}
</script>
<template>
 <section class="mistral-lab" data-mistral-router :aria-labelledby="uid+'-title'">
  <header>02 / 八选二的输出门<span>给定logit与固定二维输出；没有训练专家</span></header>
  <h3 :id="uid+'-title'">选出两个以后，权重还要合为1</h3>
  <div class="mi-controls"><label v-for="(_,i) in logits" :key="i" :for="uid+'-expert-'+i">专家{{i}}的logit：<output>{{logits[i]}}</output><input :id="uid+'-expert-'+i" v-model.number="logits[i]" :data-expert-logit="i" type="range" min="-4" max="4" step="0.5" /></label></div>
  <div class="mi-result" role="status" aria-live="polite"><b data-router-selected>选中专家{{route.selected.join('和')}}，权重和{{fmt(route.sum)}}</b><p>加权输出 <strong data-router-output>{{vec(route.output)}}</strong>。两个选中logit相等时各占一半；本示意在并列选择时优先较小编号。</p></div>
  <div class="mi-scroll" role="region" aria-label="专家门权和输出，窄屏可横向滚动" tabindex="0"><table><caption>先计算专家输出，再乘相应门权</caption><thead><tr><th scope="col">专家</th><th scope="col">给定输出</th><th scope="col">选中后权重</th><th scope="col">是否参与</th></tr></thead><tbody><tr v-for="(value,i) in expertOutputs" :key="i" :class="{'mi-active-row':route.selected.includes(i)}"><th scope="row">{{i}}</th><td>{{vec(value)}}</td><td :data-expert-weight="i">{{fmt(route.weights[i])}}</td><td>{{route.selected.includes(i)?'参与加权':'本token未选'}}</td></tr></tbody></table></div>
  <label class="mi-check"><input v-model="wrong" data-router-wrong type="checkbox" />比较“八路softmax后清零六路、不再归一”</label>
  <p v-if="wrong" class="mi-warning" data-router-error>错误版本的权重和为{{fmt(route.wrongMass)}}，输出变成{{vec(route.wrongOutput)}}。其余六路仍分走过概率质量；正确版本只在选中的两个logit上归一。</p>
  <details data-router-repeat><summary>“两个token用了相同专家”有三种意思</summary>
   <label :for="uid+'-scenario'">下一个token的选择<select :id="uid+'-scenario'" v-model="scenario" data-router-scenario><option value="sameFirst">首选相同，另一位不同</option><option value="sharedSecond">共享一位，但首选不同</option><option value="reversed">同一对，次序相反</option><option value="disjoint">两位都不同</option></select></label>
   <p>当前顺序[{{route.selected.join('，')}}]，下一个顺序[{{comparison.next.join('，')}}]。</p>
   <div class="mi-scroll" role="region" aria-label="相邻路由的三个统计口径" tabindex="0"><table><caption>当前示例的真假，与独立均匀随机路由的概率分开</caption><thead><tr><th scope="col">事件</th><th scope="col">当前示例</th><th scope="col">随机基线</th></tr></thead><tbody><tr><th scope="row">第一选择相同</th><td>{{comparison.firstSame?'是':'否'}}</td><td>1/8</td></tr><tr><th scope="row">至少共用一位</th><td>{{comparison.overlap?'是':'否'}}</td><td>13/28</td></tr><tr><th scope="row">两位集合相同</th><td>{{comparison.sameSet?'是':'否'}}</td><td>1/28</td></tr></tbody></table></div>
  </details>
  <p class="mi-note">上面只是给定门权算例。真实Mixtral早期结构的参数账约为46.7B驻留、12.9B按共享参数全计的激活量；这两种参数数目不是速度、显存峰值或专家知识分工。</p>
  <div class="mi-actions"><button type="button" data-router-reset @click="reset">恢复专家0与5</button><button type="button" data-router-tie @click="logits=Array(8).fill(0)">全部设为0，观察并列</button></div>
 </section>
</template>
<style scoped src="./mistral-early-lab.css"></style>
