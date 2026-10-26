<script setup>
import { computed, ref, useId } from 'vue'
import { decisionLedger } from '../utils/seed-adaptive-lab.mjs'
const uid=useId(),fast=ref(800),slow=ref(850),penalty=ref(1)
const result=computed(()=>decisionLedger(fast.value,slow.value,penalty.value))
const format=n=>(n/1000).toFixed(3)
function preset(key){fast.value=key==='gain'?450:800;slow.value=key==='gain'?900:key==='tie'?872:850;penalty.value=1}
</script>
<template>
 <section class="branch-lab adaptive-lab" data-adaptive-choice :aria-labelledby="uid+'-title'">
  <header>01 / 计算预算 <small>人为设定的期望得分算例</small></header>
  <h3 :id="uid+'-title'">多花72个单位，能换来多少收益</h3>
  <div class="adaptive-actions"><button type="button" @click="preset('small')">收益有限</button><button type="button" @click="preset('gain')">明显收益</button><button type="button" @click="preset('tie')">两者持平</button></div>
  <div class="adaptive-controls">
   <div><label :for="uid+'-fast'">快速路径成功概率估计：{{(fast/10).toFixed(1)}}%</label><input :id="uid+'-fast'" v-model.number="fast" type="range" min="0" max="1000" step="1" data-control="choice-fast"></div>
   <div><label :for="uid+'-slow'">深入路径成功概率估计：{{(slow/10).toFixed(1)}}%</label><input :id="uid+'-slow'" v-model.number="slow" type="range" min="0" max="1000" step="1" data-control="choice-slow"></div>
  </div>
  <label :for="uid+'-penalty'">每单位成本扣分：{{format(penalty)}}</label><input :id="uid+'-penalty'" v-model.number="penalty" type="range" min="0" max="10" step="1" data-control="choice-penalty">
  <div class="adaptive-scores"><p>快速：成本8<strong>{{format(result.fastScore)}}</strong></p><p>深入：成本80<strong>{{format(result.slowScore)}}</strong></p></div>
  <p class="adaptive-verdict" data-value="choice-result" aria-live="polite">{{result.choice}}<span>额外成功收益{{format(result.gain)}}，额外成本扣分{{format(result.extraCost)}}；期望得分差{{format(result.delta)}}。</span></p>
  <p class="branch-note">输入概率是算例假设，不是实际测试；这个目标也不是Seed公布的奖励公式。若收益估计不可靠，算式本身不能保证选对路线。成本单位没有换算成秒数或费用。</p>
 </section>
</template>
<style scoped src="./seed-adaptive-lab.css"></style>
