<script setup>
import {computed,ref,useId} from 'vue'
import {editState,diffusionCost} from '../utils/seed-code-lab.mjs'
const uid=useId(),kind=ref('insert'),step=ref(2),block=ref(32),rounds=ref(4),ms=ref(2)
const edit=computed(()=>editState(kind.value,step.value)),cost=computed(()=>diffusionCost({block:block.value,rounds:rounds.value,ms:ms.value}))
function preset(slow){block.value=32;rounds.value=slow?8:4;ms.value=slow?5:2}
</script>
<template>
 <section class="seed-code-lab" data-seed-code-diffusion :aria-labelledby="uid+'-title'">
  <header>03 / 修改与成本 <span>原创轨迹 · 时间全是假设值</span></header>
  <h3 :id="uid+'-title'">改了两次，结果可以回到起点</h3>
  <div class="code-controls">
   <label :for="uid+'-edit'">编辑方式<select :id="uid+'-edit'" v-model="kind"><option value="insert">插入c，再删除c</option><option value="replace">把2改成3，再改回2</option></select></label>
   <label :for="uid+'-step'" class="code-range">已执行操作：{{step}}次<input :id="uid+'-step'" v-model.number="step" type="range" min="0" max="2" step="1" /></label>
  </div>
  <ol class="code-trace" aria-label="编辑轨迹"><li v-for="(s,i) in edit.states" :key="i"><span>{{i===0?'原文':'操作'+i+'后'}}</span><code>{{s}}</code></li></ol>
  <p class="code-verdict" aria-live="polite" data-edit-result>操作数 {{edit.operations}}，起点到当前的最少编辑距离 {{edit.distance}}。</p>
  <h4>把重复计算和验证也计入时间</h4>
  <p :id="uid+'-cost-note'" class="code-note">以下毫秒是可修改的教学假设，不是硬件实测。固定最终输出128个位置、预填8毫秒、验证10毫秒。</p>
  <div class="code-actions"><button type="button" @click="preset(false)">情境甲：每块4轮</button><button type="button" @click="preset(true)">情境乙：每块8轮</button></div>
  <div class="code-controls" :aria-describedby="uid+'-cost-note'">
   <label :for="uid+'-block'">每块位置数<select :id="uid+'-block'" v-model.number="block"><option :value="16">16</option><option :value="32">32</option><option :value="64">64</option></select></label>
   <label :for="uid+'-rounds'" class="code-range">每块轮数：{{rounds}}<input :id="uid+'-rounds'" v-model.number="rounds" type="range" min="1" max="12" step="1" /></label>
   <label :for="uid+'-ms'" class="code-range">每轮假设耗时：{{ms}}毫秒<input :id="uid+'-ms'" v-model.number="ms" type="range" min="1" max="8" step="1" /></label>
  </div>
  <div class="code-stats" aria-live="polite" data-cost-result><p>内部预测位置<strong data-cost-predicted>{{cost.predicted}}</strong></p><p>最终输出位置<strong>128</strong></p><p>含预填与验证<strong data-cost-total>{{cost.total}} 毫秒</strong></p></div>
  <p class="code-verdict" data-cost-equation>{{cost.blocks}}块 × {{rounds}}轮 × {{ms}}毫秒 ＋ 8 ＋ 10 ＝ {{cost.total}}毫秒。</p>
  <p class="code-note">逐位置1毫秒的对照，加入相同预填与验证后为146毫秒。当前{{cost.total<146?'假设情境更快':cost.total>146?'假设情境更慢':'两种假设耗时相同'}}。改变块大小时，每轮耗时也需重新设定或测量；本面板不预测实际硬件表现。</p>
 </section>
</template>
<style scoped src="./seed-code-lab.css"></style>
