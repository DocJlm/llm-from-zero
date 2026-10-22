<script setup>
import {computed,ref,useId} from 'vue'
import {idealMix,finiteMix,dynamicMix} from '../utils/mhc-mixing.mjs'
const uid=useId(),mode=ref('ideal'),p=ref(.5),depth=ref(1),input=ref('difference'),steps=ref(20),order=ref('column-row'),epsilon=ref(false),slope=ref(10)
const inputs={difference:[1,-1],offset:[10,0],constant:[1,1]}
const result=computed(()=>mode.value==='ideal'?idealMix(p.value,depth.value,inputs[input.value]):mode.value==='finite'?finiteMix(steps.value,order.value,epsilon.value?1e-6:0,inputs[input.value]):dynamicMix(slope.value))
const n=x=>x.toFixed(6)
function reset(){mode.value='ideal';p.value=.5;depth.value=1;input.value='difference';steps.value=20;order.value='column-row';epsilon.value=false;slope.value=10}
</script>
<template>
  <section class="branch-lab" data-mhc-mixing :aria-labelledby="uid+'-title'">
    <header><span>残差混合工作台</span><small>两路标量 · 三个不同问题</small></header>
    <h3 :id="uid+'-title'">均值没变，信息和梯度也没变吗？</h3>
    <div class="branch-actions" role="group" aria-label="选择混合问题"><button v-for="item in [{id:'ideal',label:'理想双随机'},{id:'finite',label:'有限轮归一化'},{id:'dynamic',label:'输入相关权重'}]" :key="item.id" type="button" :aria-pressed="mode===item.id" :data-mode="item.id" @click="mode=item.id">{{item.label}}</button></div>
    <p v-if="mode==='ideal'">矩阵两行为[p, 1−p]与[1−p, p]。每行、每列都加到1；看看它保留公共部分时，怎样改变两路之间的差异。</p>
    <p v-else-if="mode==='finite'">从logits [[0,0],[0,−20]]开始。有限轮时，刚归一化的一侧与另一侧可能不同；epsilon也会改变数值。这里是原创矩阵，不是训练权重。</p>
    <p v-else>固定输入x=[1,0]，令p=σ(k(x₀−x₁−1))。该点总有p=0.5，但改变输入还会改变p；求导要包含这一项。</p>
    <div class="branch-controls">
      <template v-if="mode==='ideal'"><label :for="uid+'-p'">保留本路的权重p：{{p.toFixed(2)}}<input :id="uid+'-p'" v-model.number="p" type="range" min="0" max="1" step=".05"></label><label :for="uid+'-depth'">连续混合次数<select :id="uid+'-depth'" v-model.number="depth"><option v-for="v in [1,2,4,8]" :key="v" :value="v">{{v}}</option></select></label></template>
      <template v-if="mode==='finite'"><label :for="uid+'-steps'">归一化轮数<select :id="uid+'-steps'" v-model.number="steps"><option v-for="v in [1,2,5,20,100]" :key="v" :value="v">{{v}}</option></select></label><label :for="uid+'-order'">顺序<select :id="uid+'-order'" v-model="order"><option value="column-row">每轮先列后行</option><option value="row-column">行softmax后按列，再先行后列</option></select></label><label class="branch-check"><input v-model="epsilon" type="checkbox">加入epsilon = 0.000001</label></template>
      <label v-if="mode!=='dynamic'" :for="uid+'-input'">输入两路<select :id="uid+'-input'" v-model="input"><option value="difference">[1, −1]：只有差异</option><option value="offset">[10, 0]：均值为5</option><option value="constant">[1, 1]：完全相同</option></select></label>
      <label v-else :for="uid+'-slope'">权重变化斜率k：{{slope}}<input :id="uid+'-slope'" v-model.number="slope" type="range" min="0" max="20" step="2"></label>
    </div>
    <div class="branch-scroll" tabindex="0" role="region" aria-label="混合矩阵与行列和，可横向滚动"><table><caption>矩阵A：输入列 → 输出行；表内是单次混合的A，输出按所选次数计算。</caption><thead><tr><th scope="col">输出行</th><th scope="col">输入0的权重</th><th scope="col">输入1的权重</th><th scope="col">行和</th></tr></thead><tbody><tr v-for="(row,i) in result.matrix" :key="i"><th scope="row">{{i}}</th><td v-for="(v,j) in row" :key="j" :data-value="'matrix-'+i+'-'+j">{{n(v)}}</td><td :data-value="'row-'+i">{{n(result.rowSums[i])}}</td></tr><tr><th scope="row">列和</th><td data-value="column-0">{{n(result.colSums[0])}}</td><td data-value="column-1">{{n(result.colSums[1])}}</td><td>—</td></tr></tbody></table></div>
    <div class="branch-metrics" aria-live="polite"><div><span>输出两路</span><strong data-value="output">[{{result.output.map(n).join(', ')}}]</strong></div><div><span>输入均值 → 输出均值</span><strong><b data-value="mean-in">{{n(result.meanIn)}}</b> → <b data-value="mean-out">{{n(result.meanOut)}}</b></strong></div><div><span>固定A的谱范数</span><strong data-value="norm">{{n(result.norm)}}</strong></div></div>
    <template v-if="mode==='dynamic'"><p class="branch-condition">完整函数的Jacobian为[{{result.jacobian[0].map(n).join(', ')}}；{{result.jacobian[1].map(n).join(', ')}}]，谱范数 <b data-value="jacobian-norm">{{n(result.jacobianNorm)}}</b>。</p><p data-value="condition">固定A不放大向量，仍不能替代对A(x)x求导。这里的可手算函数只说明论断边界，不是实际mHC模型失稳证据。</p></template>
    <template v-else-if="mode==='finite'"><p class="branch-condition">最大行和误差 <b data-value="row-error">{{n(result.rowError)}}</b>，最大列和误差 <b data-value="column-error">{{n(result.columnError)}}</b>。</p><p data-value="condition">有限轮近似不能直接套用精确双随机的所有结论。论文也明确承认有限轮的组合增益会偏离1；不同顺序和epsilon应分别核对。</p></template>
    <template v-else><p class="branch-condition">输入平方和 <b data-value="energy-in">{{n(result.energyIn)}}</b> → 输出平方和 <b data-value="energy-out">{{n(result.energyOut)}}</b>。</p><p data-value="condition">{{p===.5&&input==='difference'?'两路差异被完全平均掉了；均值保持，不等于原信息能恢复。':'理想双随机保留均值，但可以收缩路间差异；它也不等于整个残差层的完整函数。'}}</p></template>
    <p class="branch-note">这里没有加入子层F及汇入/分出系数，不能将A支路的性质扩大到整网。小数显示六位，显示为0不代表误差数学上严格为0。</p>
    <button type="button" @click="reset">恢复理想平均例</button>
  </section>
</template>
