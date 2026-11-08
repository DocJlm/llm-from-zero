<script setup>
import { computed, ref } from 'vue'
import { clipContribution } from '../utils/magistral.mjs'

const advantage = ref(1)
const percent = ref(130)
const upper = ref(0.28)
const ratio = computed(() => percent.value / 100)
const raw = computed(() => ratio.value * advantage.value)
const actual = computed(() => clipContribution(ratio.value, advantage.value, upper.value))
</script>
<template>
  <section class="magistral-lab" aria-label="概率比值裁剪实验">
    <fieldset>
      <legend>调整一个输出 token 的训练信号</legend>
      <label>优势
        <select v-model.number="advantage"><option :value="1">+1</option><option :value="-1">−1</option></select>
      </label>
      <label>比值上界
        <select v-model.number="upper"><option :value="0.26">1.26</option><option :value="0.28">1.28</option></select>
      </label>
      <label>新概率 ÷ 采样时概率 {{ ratio.toFixed(2) }}
        <input v-model.number="percent" type="range" min="70" max="140" :aria-valuetext="ratio.toFixed(2)" aria-label="新旧概率比值">
      </label>
    </fieldset>
    <dl class="magistral-values">
      <div><dt>直接相乘</dt><dd>{{ raw.toFixed(2) }}</dd></div>
      <div><dt>比值夹进区间再乘</dt><dd>{{ (Math.min(1 + upper, Math.max(0.8, ratio)) * advantage).toFixed(2) }}</dd></div>
    </dl>
    <output aria-live="polite">取两者较小值，该 token 对目标的贡献为 {{ actual.toFixed(2) }}。</output>
  </section>
</template>
<style scoped src="./magistral-lab.css"></style>
