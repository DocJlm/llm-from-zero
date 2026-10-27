<script setup>
import {computed,ref,useId} from 'vue'
import {filterPrograms} from '../utils/seed-code-lab.mjs'
import fixture from '../data/seed-code-lab.json'
const uid=useId(),mode=ref('style'),split=ref('all'),threshold=ref(7)
const result=computed(()=>filterPrograms(fixture.rows,{mode:mode.value,split:split.value,threshold:threshold.value}))
const names=['紧凑写法','带文档注释','改变量名','加括号']
</script>
<template>
 <section class="seed-code-lab" data-seed-code-filter :aria-labelledby="uid+'-title'">
  <header>01 / 筛选材料 <span>704份原创程序 · 人工规则与解析参照</span></header>
  <h3 :id="uid+'-title'">少留一些，是否就更正确？</h3>
  <div class="code-controls">
   <label :for="uid+'-mode'">筛选方法<select :id="uid+'-mode'" v-model="mode"><option value="style">按风格分数</option><option value="all">全部保留</option><option value="oracle">独立正确性参照</option><option value="hash">与当前门槛同数量的抽样</option></select></label>
   <label :for="uid+'-split'">查看划分<select :id="uid+'-split'" v-model="split"><option value="all">全部704份</option><option value="train">训练区512份</option><option value="validation">验证区64份</option><option value="test">测试区128份</option></select></label>
  </div>
  <label :for="uid+'-threshold'" class="code-range">保留门槛：{{threshold}}分及以上<input :id="uid+'-threshold'" v-model.number="threshold" type="range" min="0" max="10" step="1" :disabled="mode==='all'||mode==='oracle'" /></label>
  <div class="code-stats" aria-live="polite" data-code-result>
   <p>保留程序<strong data-code-kept>{{result.kept}} / {{result.total}}</strong></p>
   <p>保留集正确率<strong data-code-ratio>{{result.ratio===null?'无样本':(result.ratio*100).toFixed(1)+'%'}}</strong></p>
   <p>留有正确程序的语义组<strong data-code-covered>{{result.covered}} / {{result.groups}}</strong></p>
  </div>
  <p class="code-verdict" data-code-errors>保留正确 {{result.correct}} 份，保留错误 {{result.wrong}} 份，错删正确 {{result.droppedCorrect}} 份。</p>
  <div class="code-style-rows"><div v-for="(row,i) in result.styles" :key="i"><strong>{{names[i]}}</strong><span>保留 {{row.kept}} / {{row.total}}</span><span>其中正确 {{row.correct}}</span></div></div>
  <p class="code-note">分数由明确的风格规则给出，不是真实模型评分。正确性参照掌握独立目标；哈希抽样在各划分内匹配当前门槛的保留数量。训练、验证、测试只是固定分区，此处没有训练模型。空保留集显示“无样本”。</p>
 </section>
</template>
<style scoped src="./seed-code-lab.css"></style>
