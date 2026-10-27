<script setup>
import { computed, ref, useId } from 'vue'
import { contextEvidence } from '../utils/seed-audio.mjs'
const uid=useId(),alpha=ref(9),threshold=ref(.05)
const result=computed(()=>contextEvidence(alpha.value,threshold.value))
const fmt=n=>(n*100).toFixed(2)+'%'
function reset(){alpha.value=9;threshold.value=.05}
</script>
<template>
  <section class="seed-audio-lab" data-context-speech :aria-labelledby="uid+'-title'">
    <header>01 / 声音与上下文<span>三候选概率是原创算例，不是模型识别结果</span></header>
    <h3 :id="uid+'-title'">上一句话会把哪个词推到前面</h3>
    <p>先前谈到“星核”，但这一段声音更支持“星河”。增加上下文权重，再观察声学筛选能否挡住几乎没听到的词。</p>
    <div class="sa-controls">
      <label :for="uid+'-alpha'">α：{{alpha}}，上下文占{{fmt(result.weight)}}<input :id="uid+'-alpha'" v-model.number="alpha" data-context-alpha type="range" min="0" max="20" step="1" /></label>
      <label :for="uid+'-threshold'">原创声学门槛：{{fmt(threshold)}}<input :id="uid+'-threshold'" v-model.number="threshold" data-context-threshold type="range" min="0" max="1" step=".01" /></label>
    </div>
    <div class="sa-scroll" role="region" aria-label="三个候选的概率与保留状态，窄屏可横向滚动" tabindex="0"><table>
      <caption>混合前后的同一组候选</caption><thead><tr><th scope="col">候选</th><th scope="col">只听声音</th><th scope="col">声音＋上下文</th><th scope="col">混合概率</th><th scope="col">声学筛选</th></tr></thead>
      <tbody><tr v-for="(r,i) in result.rows" :key="r.label"><th scope="row">{{r.label}}</th><td>{{fmt(r.acoustic)}}</td><td>{{fmt(r.context)}}</td><td :data-context-joint="i">{{fmt(r.joint)}}</td><td :class="['sa-tag',{warning:!r.allowed}]">{{r.allowed?'保留':'剔除'}}</td></tr></tbody>
    </table></div>
    <div class="sa-result" :class="{warning:result.after===null}" role="status" aria-live="polite"><strong data-context-winner>只按混合：{{result.before}}；声学筛选后：{{result.after??'没有候选'}}</strong><p>筛选后的数值仍是原混合概率，不会因为只剩一个词就改成100%。原报告先做声学候选限制；本例用明确阈值模拟这一约束，真实阈值未公开。</p></div>
    <p class="sa-note">这是概率的加权和。把两个logit相加、或把上下文概率当作独立证据相乘，都是不同算法。真实识别还要在整段序列上搜索。</p>
    <button type="button" data-context-reset @click="reset">恢复三词例子</button>
  </section>
</template>
<style scoped src="./seed-audio-lab.css"></style>
