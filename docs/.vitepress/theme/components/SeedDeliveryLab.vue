<script setup>
import { computed, ref, useId } from 'vue'
import { repeatedDelivery } from '../utils/seed-delivery-lab.mjs'
const uid=useId(),rows=ref([[1,1,1],[1,1,1],[0,0,0]])
const metrics=computed(()=>repeatedDelivery(rows.value))
function preset(kind){rows.value=kind==='stable'?[[1,1,1],[1,1,1],[0,0,0]]:kind==='variable'?[[1,1,0],[1,0,1],[0,1,1]]:[[0,0,0],[0,0,0],[0,0,0]]}
function toggle(i,j){rows.value[i][j]=1-rows.value[i][j]}
</script>
<template>
 <section class="delivery-lab" data-delivery-repeat :aria-labelledby="uid+'-title'">
  <header>01 / 三次交付 <span>作者构造 · 点击格子可修改</span></header>
  <h3 :id="uid+'-title'">成功次数相同，稳定程度可以不同</h3>
  <div class="delivery-actions"><button type="button" @click="preset('stable')">甲：两项始终成功</button><button type="button" @click="preset('variable')">乙：每项成功两次</button><button type="button" @click="preset('empty')">全部失败</button></div>
  <div class="delivery-grid"><span>任务</span><span v-for="j in 3" :key="j">第{{j}}次</span><template v-for="(row,i) in rows" :key="i"><strong>{{['一','二','三'][i]}}</strong><button v-for="(value,j) in row" :key="j" type="button" :class="{success:value===1}" :aria-pressed="value===1" :aria-label="'任务'+['一','二','三'][i]+'，第'+(j+1)+'次：'+(value?'成功':'失败')" @click="toggle(i,j)">{{value?'✓ 成功':'× 失败'}}</button></template></div>
  <div class="delivery-stats" aria-live="polite" data-value="repeat-result"><p>成功的尝试<strong>{{metrics.successes}} / {{metrics.slots}}</strong></p><p>至少一次成功的任务<strong>{{metrics.any}} / {{metrics.tasks}}</strong></p><p>三次全成功的任务<strong>{{metrics.all}} / {{metrics.tasks}}</strong></p></div>
  <p class="delivery-note">上排按9次尝试计，后两项按3项任务计。三次都成功仍不能保证下一次；本例没有运行模型，也没有替系统选择答案。</p>
 </section>
</template>
<style scoped src="./seed-delivery-lab.css"></style>
