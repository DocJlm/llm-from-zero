<script setup>
import {computed, ref, useId} from 'vue'
import {denominatorChange} from '../utils/workflow-selection.mjs'
const uid=useId(),old=ref(31.3),current=ref(22.8)
const result=computed(()=>denominatorChange(old.value,current.value))
const maxTime=computed(()=>Math.max(old.value,current.value))
const percent=value=>(value*100).toFixed(2)+'%'
const select=(a,b)=>{old.value=a;current.value=b}
</script>
<template>
  <section class="branch-lab denominator-lab" data-denominator :aria-labelledby="uid+'-title'">
    <header><span>把分母写出来</span><small>同一工作量，两种变化</small></header>
    <h3 :id="uid+'-title'">快了多少，省了多久？</h3>
    <div class="branch-actions" role="group" aria-label="选择时间例子"><button type="button" @click="select(31.3,22.8)">31.3 → 22.8分钟</button><button type="button" @click="select(30,15)">耗时减半</button><button type="button" @click="select(20,25)">反而更慢</button></div>
    <div class="branch-controls"><label :for="uid+'-old'">原耗时 <b>{{old.toFixed(1)}}分钟</b><input :id="uid+'-old'" v-model.number="old" data-control="old" type="range" min="0.1" max="60" step="0.1"></label><label :for="uid+'-new'">新耗时 <b>{{current.toFixed(1)}}分钟</b><input :id="uid+'-new'" v-model.number="current" data-control="current" type="range" min="0.1" max="60" step="0.1"></label></div>
    <div class="time-comparison" aria-label="原耗时与新耗时的比例"><div><b>原耗时</b><span>{{old.toFixed(1)}}分钟</span><div class="time-track" aria-hidden="true"><i :style="{width:old/maxTime*100+'%'}"></i></div></div><div><b>新耗时</b><span>{{current.toFixed(1)}}分钟</span><div class="time-track" aria-hidden="true"><i :style="{width:current/maxTime*100+'%'}"></i></div></div></div>
    <div class="branch-metrics" aria-live="polite"><div><span>单位时间完成量变化</span><strong data-value="speed">{{percent(result.speed)}}</strong><small>原耗时 ÷ 新耗时 − 1</small></div><div><span>耗时减少比例</span><strong data-value="time">{{percent(result.time)}}</strong><small>节省时间 ÷ 原耗时</small></div><div><span>节省时间</span><strong data-value="saved">{{result.saved.toFixed(1)}}分钟</strong><small>原耗时 − 新耗时</small></div></div>
    <p class="branch-condition" aria-live="polite">{{result.saved<0?'负数表示耗时增加、速度下降。':result.saved===0?'耗时相同，两项变化都为零。':'速率增加与耗时减少使用不同分母。'}}工作量必须可比，才能把耗时比换成完成速率比。</p>
    <p class="branch-note">默认值来自正文讨论的历史发布说明。滑块是算术例子，不会执行任务；没有把输入、输出和工具等待混成一次实测速率。</p>
    <button type="button" @click="select(31.3,22.8)">恢复历史例子</button>
  </section>
</template>
<style scoped>
.time-comparison{display:grid;gap:.8rem;margin:1.2rem 0}.time-comparison>div{display:grid;grid-template-columns:1fr auto;gap:.35rem}.time-track{grid-column:1/-1;height:9px;background:var(--vp-c-bg-mute);border-radius:3px;overflow:hidden}.time-track i{display:block;height:100%;background:var(--vp-c-text-2)}.time-comparison>div:last-child i{background:var(--vp-c-brand-1)}.denominator-lab .branch-metrics>div{display:flex;flex-direction:column;gap:.35rem;min-width:0}.denominator-lab .branch-metrics strong{white-space:nowrap;font-size:1.5rem;font-variant-numeric:tabular-nums}.denominator-lab small{color:var(--vp-c-text-2)}@media(max-width:560px){.denominator-lab .branch-metrics{grid-template-columns:1fr}.denominator-lab .branch-controls{grid-template-columns:1fr}.denominator-lab .branch-condition{overflow-wrap:anywhere}}
</style>
<style scoped>
.denominator-lab .branch-metrics>div{align-items:stretch}.denominator-lab .branch-metrics span{max-width:none}.denominator-lab .branch-metrics strong{text-align:left}
</style>
