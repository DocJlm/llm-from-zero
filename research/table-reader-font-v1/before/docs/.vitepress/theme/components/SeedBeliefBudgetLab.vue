<script setup>
import { computed, ref, useId } from 'vue'
import observed from '../data/seed-adaptive-observations.json'
import { recordedBudget } from '../utils/seed-adaptive-lab.mjs'
const uid=useId(),strategy=ref('minimax'),queries=ref(6),thoughts=ref(false),limit=ref(16)
const row=computed(()=>recordedBudget(observed.conditions,strategy.value,queries.value,thoughts.value,limit.value))
function changeStrategy(){if(strategy.value!=='minimax')thoughts.value=false}
function changeThoughts(){if(thoughts.value)queries.value=6}
const labels={minimax:'按最坏查询深度选择',ordered:'逐行查到可证明',all:'查完所有模糊盒子',guess:'始终猜合格'}
</script>
<template>
 <section class="branch-lab adaptive-lab" data-belief-budget :aria-labelledby="uid+'-title'">
  <header>03 / 固定诊断集 <small>80题真实解析参照记录</small></header>
  <h3 :id="uid+'-title'">猜对40题，为什么只给10题完成分</h3>
  <div class="adaptive-controls"><div><label :for="uid+'-strategy'">参照策略</label><select :id="uid+'-strategy'" v-model="strategy" data-control="belief-strategy" @change="changeStrategy"><option v-for="(label,key) in labels" :key="key" :value="key">{{label}}</option></select></div><div><label :for="uid+'-queries'">查询上限</label><select :id="uid+'-queries'" v-model.number="queries" :disabled="thoughts" data-control="belief-queries"><option v-for="q in [0,1,2,3,6]" :key="q" :value="q">{{q}}</option></select></div></div>
  <label class="adaptive-checkbox"><input v-model="thoughts" type="checkbox" :disabled="strategy!=='minimax'" data-control="belief-thoughts" @change="changeThoughts">每步先写四个可见界限（minimax）</label>
  <div v-if="thoughts"><label :for="uid+'-thought'">整轮思考token上限</label><select :id="uid+'-thought'" v-model.number="limit" data-control="belief-thinking-limit"><option v-for="n in [0,16,32,64]" :key="n" :value="n">{{n}}</option></select><p class="branch-note">该组记录固定查询上限6。被截断时不补答案，思考标记也计入上限。</p></div>
  <div class="belief-bars" data-value="budget-result" aria-live="polite">
   <div><p>真值答对<strong>{{row.truth_correct}} / {{row.denominator}}</strong></p><div class="belief-track"><i :style="{width:row.truth_correct/row.denominator*100+'%'}"></i></div></div>
   <div><p>有依据完成<strong>{{row.verified_successes}} / {{row.denominator}}</strong></p><div class="belief-track supported"><i :style="{width:row.verified_successes/row.denominator*100+'%'}"></i></div></div>
  </div>
  <div class="adaptive-scores" data-value="budget-cost"><p>收费查询总数<strong>{{row.charged_queries}}</strong></p><p>脚本交付token总数<strong>{{row.script_tokens}}</strong></p></div>
  <p class="adaptive-condition">记录：{{row.name}}。全部80题留在分母，UNKNOWN与截断也算未完成。</p>
  <p v-if="strategy==='guess'" class="branch-note">这个脚本不查询，因此五档查询上限的行为相同。猜中不代表取得了能排除相反世界的证据。</p>
  <p class="branch-note">控件读取已保存结果，没有现场运行神经模型。脚本token不等于模型生成成本；最坏查询深度最优，也不保证任意世界分布下平均成本最优。</p>
 </section>
</template>
<style scoped src="./seed-adaptive-lab.css"></style>
