<script setup>
import { computed, ref, useId } from 'vue'
import { rubricDelivery } from '../utils/seed-delivery-lab.mjs'
const uid=useId(),threshold=ref(70),rows=[[2,2],[0,8],[5,10],[19,20]]
const metrics=computed(()=>rubricDelivery(rows,threshold.value))
</script>
<template>
 <section class="delivery-lab" data-delivery-rubric :aria-labelledby="uid+'-title'">
  <header>02 / 验收账本 <span>四项原创工作，固定检查结果</span></header>
  <h3 :id="uid+'-title'">提高门槛以后，哪些任务还算通过</h3>
  <label :for="uid+'-threshold'">每项任务至少通过 {{threshold}}% 的检查</label>
  <input :id="uid+'-threshold'" v-model.number="threshold" type="range" min="0" max="100" step="5" data-control="delivery-threshold">
  <div class="delivery-rubrics"><div v-for="(row,i) in rows" :key="i"><strong>工作{{['一','二','三','四'][i]}}</strong><span>{{row[0]}} / {{row[1]}}项</span><span>{{(100*row[0]/row[1]).toFixed(0)}}%</span><b :class="{success:100*row[0]>=threshold*row[1]}">{{100*row[0]>=threshold*row[1]?'达标':'未达标'}}</b></div></div>
  <div class="delivery-stats" data-value="rubric-result" aria-live="polite"><p>评分项放一起<strong>{{metrics.passed}} / {{metrics.total}}</strong><span>{{(metrics.pooled*100).toFixed(2)}}%</span></p><p>每项工作等权<strong>{{(metrics.mean*100).toFixed(2)}}%</strong></p><p>达到当前门槛<strong>{{metrics.qualified}} / {{metrics.tasks}}</strong><span>{{(100*metrics.qualified/metrics.tasks).toFixed(2)}}%</span></p></div>
  <p class="delivery-note">拖动门槛只改变“任务是否达标”，没有修改原始输出。门槛恰好相等算通过；0%门槛连0项通过的工作也包含，因此它不表示工作已经完成。</p>
 </section>
</template>
<style scoped src="./seed-delivery-lab.css"></style>
