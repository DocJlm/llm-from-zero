<script setup>
import {computed,ref,useId} from 'vue'
import {maskCase,percent} from '../utils/stable-block-lab.mjs'
const uid=useId(),block=ref(4),probability=ref('1/4'),policy=ref('raw')
const result=computed(()=>maskCase(block.value,probability.value,policy.value))
const labels={raw:'独立遮词',clipped:'先抬高概率下限',nonempty:'抬高下限，再补非空'}
function preset(uniform){block.value=4;probability.value=uniform?'uniform':'1/4';policy.value='raw'}
</script>
<template>
 <section class="stable-lab" data-stable-mask :aria-labelledby="uid+'-title'">
  <header>01 / 一块里有几个空位 <span>精确概率 · 没有模型训练</span></header>
  <h3 :id="uid+'-title'">平均一个，不代表每轮都有一个</h3>
  <div class="stable-actions"><button type="button" @click="preset(false)">四格，固定四分之一</button><button type="button" @click="preset(true)">四格，每轮均匀抽概率</button></div>
  <div class="stable-controls">
   <label :for="uid+'-block'">每块位置数<select :id="uid+'-block'" v-model.number="block"><option :value="2">2</option><option :value="4">4</option><option :value="8">8</option></select></label>
   <label :for="uid+'-prob'">原始掩码概率<select :id="uid+'-prob'" v-model="probability"><option value="1/8">固定1/8</option><option value="1/4">固定1/4</option><option value="1/2">固定1/2</option><option value="1">固定1</option><option value="uniform">每轮从0到1均匀抽取</option></select></label>
  </div>
  <label :for="uid+'-policy'">抽样规则<select :id="uid+'-policy'" v-model="policy"><option v-for="(label,key) in labels" :key="key" :value="key">{{label}}</option></select></label>
  <p class="stable-note" data-mask-context>{{probability==='uniform'?'先对每轮抽到的概率积分，再统计所有布局。':'各位置按同一个固定概率独立投币。'}}{{policy==='raw'?'没有最低概率，也没有非空兜底。':policy==='clipped'?'概率最低设为1/'+block+'，仍可能全空。':'概率最低设为1/'+block+'；一格未遮时，均匀选一格补遮。'}}</p>
  <div class="stable-stats" aria-live="polite"><p>一格没遮的概率<strong data-mask-empty>{{result.empty}}</strong><span>{{percent(result.emptyValue)}}</span></p><p>平均遮住的位置数<strong data-mask-expected>{{result.expected}}</strong><span>约{{result.expectedValue.toFixed(4)}}个</span></p></div>
  <h4>按空位数量合并布局</h4>
  <ol class="stable-histogram" :aria-label="'块长'+block+'的掩码数分布'">
   <li v-for="row in result.histogram" :key="row.count"><span>{{row.count}}格</span><div class="stable-bar" aria-hidden="true"><i :style="{width:percent(row.value)}" /></div><span class="stable-probability">{{percent(row.value)}}<small>{{row.exact}}</small></span></li>
  </ol>
  <p class="stable-note">每行合并所有“恰好遮住这么多格”的布局。条形和小数用于阅读，精确分数保留全部概率质量。均值可以不是整数；一次实际抽样的空位数一定是整数。</p>
 </section>
</template>
<style scoped src="./stable-block-lab.css"></style>
