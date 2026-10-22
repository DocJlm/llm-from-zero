<script setup>
import {computed,ref,useId} from 'vue'
import {cispoWeights} from '../utils/cispo.mjs'
const uid=useId(),old=ref(2),current=ref(5),action=ref(1),advantage=ref(1),wrong=ref(false)
const result=computed(()=>cispoWeights(old.value,current.value,action.value,advantage.value))
const n=x=>x===null?'边界未定义':Number(x.toFixed(6)).toString()
const bars=computed(()=>[{name:'PPO',key:'ppo',value:result.value.ppo},{name:'CISPO',key:'cispo',value:result.value.cispo},...(wrong.value?[{name:'遗漏停止梯度',key:'noDetach',value:result.value.noDetach}]:[])])
const scale=computed(()=>Math.max(1,...bars.value.map(x=>Math.abs(x.value??0))))
const direction=x=>x===null?'在拐点不报告唯一导数':x===0?'局部为0':x>0?'提高动作1的概率':'降低动作1的概率'
function choose(id){old.value=id==='rare'?2:id==='inside'?10:20;current.value=id==='inside'?10:5;action.value=1;advantage.value=id==='negative'?-1:1;wrong.value=id==='inside'}
</script>
<template>
  <section class="branch-lab cispo-workbench" data-cispo-weights :aria-labelledby="uid+'-title'">
    <header><span>概率比工作台</span><small>截住权重后，梯度走哪条路？</small></header>
    <h3 :id="uid+'-title'">同一份回答，还能怎样更新？</h3>
    <div class="branch-actions" role="group" aria-label="选择概率例子"><button type="button" @click="choose('rare')">稀有动作变常见</button><button type="button" @click="choose('inside')">遗漏停止梯度</button><button type="button" @click="choose('negative')">降低坏动作的概率</button></div>
    <div class="branch-controls">
      <label :for="uid+'-old'">旧策略：动作1概率 <b>{{old}}%</b><input :id="uid+'-old'" v-model.number="old" type="range" min="1" max="99" step="1" data-control="old"></label>
      <label :for="uid+'-current'">当前策略：动作1概率 <b>{{current}}%</b><input :id="uid+'-current'" v-model.number="current" type="range" min="1" max="99" step="1" data-control="current"></label>
      <label :for="uid+'-action'">本次实际选中的动作<select :id="uid+'-action'" v-model.number="action" data-control="action"><option :value="1">动作1</option><option :value="0">动作0</option></select></label>
      <label :for="uid+'-advantage'">这份回答的优势<select :id="uid+'-advantage'" v-model.number="advantage" data-control="advantage"><option :value="1">＋1：比组内平均好</option><option :value="-1">−1：比组内平均差</option><option :value="0">0：没有优势差</option></select></label>
      <label class="branch-check"><input v-model="wrong" type="checkbox">同时比较遗漏停止梯度的写法</label>
    </div>
    <p v-if="action===0" class="branch-condition">本次选动作0，它的概率是1减去动作1的概率。负梯度降低动作1概率，也就是提高动作0概率。</p>
    <div class="branch-metrics" aria-live="polite"><div><span>当前 ÷ 旧的所选动作概率</span><strong data-value="ratio">{{n(result.ratio)}}</strong></div><div><span>CISPO截断后的权重</span><strong data-value="weight">{{n(result.weight)}}</strong></div><div><span>log概率对z的导数</span><strong data-value="score">{{n(result.score)}}</strong></div></div>
    <p>所选动作从{{n(result.oldTaken*100)}}%变为{{n(result.currentTaken*100)}}%。参数z上升，会提高动作1的概率；下面显示<b>最大化目标</b>时对z的局部导数。</p>
    <div class="gradient-results" aria-live="polite">
      <div v-for="bar in bars" :key="bar.key" class="gradient-row"><div class="gradient-label"><b>{{bar.name}}</b><strong :data-value="bar.key">{{n(bar.value)}}</strong></div><div class="gradient-track" aria-hidden="true"><i v-if="bar.value!==null" :class="{'negative':bar.value<0,'wrong':bar.key==='noDetach'}" :style="{left:(bar.value<0?50-Math.abs(bar.value)/scale*48:50)+'%',width:Math.abs(bar.value)/scale*48+'%'}"></i></div><small>{{direction(bar.value)}}</small></div>
    </div>
    <p v-if="result.ppoBoundary||(wrong&&result.noDetachBoundary)" class="branch-condition">当前恰在裁剪边界。<span v-if="result.ppoBoundary">PPO数值沿原文式7的严格屏蔽规则显示；原min在拐点没有唯一导数。</span><span v-if="wrong&&result.noDetachBoundary">遗漏停止梯度的写法在上界不报告唯一导数。</span></p>
    <p v-else class="branch-condition">{{result.dropped?'PPO在这个有利变化方向被截住。':'PPO在这个位置保留了该项梯度。'}} CISPO使用固定系数{{n(result.weight)}} × 优势{{advantage}} × log概率导数{{n(result.score)}}。</p>
    <p class="branch-note">PPO区间0.8—1.2；CISPO只设1.2上界。这些是练习参数，不是M1已公开的完整配置。柱长按当前最大绝对值缩放，是局部导数比较，不是训练曲线；优势为0时本例梯度为0。</p>
    <button type="button" @click="choose('rare')">恢复2%到5%</button>
  </section>
</template>
<style scoped>
.gradient-results{display:grid;gap:1rem;margin:1.1rem 0}.gradient-row{padding:.75rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:8px}.gradient-label{display:flex;align-items:baseline;justify-content:space-between;gap:.6rem;flex-wrap:wrap}.gradient-label strong{font-variant-numeric:tabular-nums;font-size:1.2rem;overflow-wrap:anywhere}.gradient-track{position:relative;height:25px;background:var(--vp-c-bg-soft);margin:.5rem 0}.gradient-track:after{content:'';position:absolute;left:50%;height:100%;border-left:1px solid var(--vp-c-text-2)}.gradient-track i{position:absolute;top:5px;height:15px;background:var(--vp-c-brand-1);border-radius:2px}.gradient-track i.negative{background:var(--vp-c-text-2)}.gradient-track i.wrong{outline:1px dashed var(--vp-c-text-1);outline-offset:2px}.gradient-row small{display:block;color:var(--vp-c-text-2)}.cispo-workbench .branch-metrics>div{display:flex;flex-direction:column;justify-content:space-between}@media(max-width:480px){.cispo-workbench .branch-metrics{grid-template-columns:1fr}.cispo-workbench .branch-metrics>div{flex-direction:row;gap:.6rem;align-items:center}.cispo-workbench .branch-metrics strong{flex:none}}
</style>
