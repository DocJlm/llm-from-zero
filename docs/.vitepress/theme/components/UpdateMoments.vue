<script setup>
import { computed, ref } from 'vue'
import trace from '../data/lab66-moments.json'
import { updateMoment } from '../utils/update-moments.mjs'
const index = ref(3)
const entry = computed(() => updateMoment(index.value, trace))
</script>

<template>
  <section class="study update-moments" aria-label="Lab66 两轮训练的时点">
    <div class="tools">
      <button type="button" :disabled="index === 0" @click="index--">上一处</button>
      <button type="button" :disabled="index === trace.length-1" @click="index++">下一处</button>
      <button type="button" @click="index=3">回到首次更新</button>
    </div>
    <input v-model.number="index" type="range" min="0" :max="trace.length-1" step="1"
           aria-label="训练时点" :aria-valuetext="entry.label" />
    <div role="status" aria-atomic="true">
      <strong>{{ entry.label }}</strong>
      <div class="kv">当前权重<b>第 {{ entry.version }} 版</b></div>
      <div class="kv">带梯度的参数对象<b>{{ entry.gradient }} 个</b></div>
      <div class="kv">Adam 状态<b>{{ entry.entries }} 项</b></div>
      <div class="kv">保留的损失<b :class="{ previous: entry.stale }">{{ entry.shown }}</b></div>
      <p v-if="entry.stale" class="quiet">参数已经更新。这个数由更新前的权重算出。</p>
      <p v-else-if="index === 10" class="quiet">记录到此结束。第 2 版没有新的前向读数。</p>
      <p v-else class="quiet">只有前向计算会给出这批输入的新损失。</p>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools button { min-height:44px; }
.tools button:disabled { opacity:.55; cursor:default; text-decoration:none; }
input { display:block; width:100%; margin:.3em 0; min-height:44px; accent-color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); }
strong { display:block; color:var(--mark); margin-bottom:.6em; }
.kv { padding:.45em 0; border-top:1px solid var(--vp-c-divider); }
.previous { color:var(--alt); }
</style>
