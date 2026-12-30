<script setup>
import { computed, ref } from 'vue'
import controls from '../data/adam-control.json'
import { compareUpdate } from '../utils/adam-comparison.mjs'

const task = ref('B2')
const updated = ref(false)
const data = computed(() => controls[task.value])
const rows = computed(() => compareUpdate(data.value,updated.value))
</script>

<template>
  <section class="adam-comparison" aria-label="第八步清空 Adam 状态的对照">
    <strong>同一个检查点，下一步还会走到一起吗？</strong>
    <div class="tasks" role="group" aria-label="选择训练任务">
      <button v-for="(name,key) in { B2:'条纹', B1:'八峰点' }" :key="key" type="button"
        :aria-pressed="task===key" @click="task=key">{{ name }}</button>
    </div>
    <div class="stages" role="group" aria-label="比较第八步">
      <button type="button" :aria-pressed="!updated" @click="updated=false">更新前</button>
      <button type="button" :aria-pressed="updated" @click="updated=true">更新后</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <p class="outcome" v-if="updated">执行第 8 次更新后，原始权重逐个相减，绝对值最大的是 <b>{{ data.max_raw_parameter_difference.toFixed(8) }}</b>。</p>
      <p class="outcome" v-else>第 8 步先算损失和梯度。此时还没有让 Adam 改动权重。</p>
      <div class="measure" v-for="row in rows" :key="row.field">
        <div class="label"><b>{{ row.label }}</b><span :class="{ changed: !row.equal }">{{ row.equal ? '相同' : '不同' }}</span></div>
        <dl>
          <div><dt>完整恢复</dt><dd>{{ row.left }}</dd></div>
          <div><dt>清空 Adam</dt><dd>{{ row.right }}</dd></div>
        </dl>
      </div>
    </div>
    <p class="note">损失和范数显示六位小数，其他项显示 SHA-256 的前 12 位。比较用保存的完整数值或摘要。</p>
  </section>
</template>

<style scoped>
.adam-comparison { margin:1.4em 0; padding:clamp(.75rem,2vw,1.25rem); border:1px solid var(--vp-c-divider); border-radius:12px; }
.tasks,.stages { display:flex; gap:8px; margin-top:10px; flex-wrap:wrap; }
button { min-height:44px; flex:1 0 5em; padding:.4em; font-size:1rem; border:1px solid var(--vp-c-divider); border-radius:7px; color:var(--vp-c-text-1); }
button[aria-pressed=true] { color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); border-color:currentColor; }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.label { display:flex; justify-content:space-between; gap:.5rem; align-items:baseline; flex-wrap:wrap; }
.label span { color:var(--vp-c-text-2); }
.label .changed { color:var(--vp-c-brand-1); font-weight:700; }
.measure { border-top:1px solid var(--vp-c-divider); padding:.6em 0; }
dl { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,12em),1fr)); gap:6px; margin:.4rem 0 0; }
dl div { display:flex; align-items:baseline; gap:.3rem; flex-wrap:wrap; justify-content:space-between; border-radius:5px; padding:.4rem .5rem; background:var(--vp-c-bg-soft); }
dt,.note { color:var(--vp-c-text-2); font-size:.92em; }
dd { margin:0; font: .93em var(--vp-font-family-mono); overflow-wrap:anywhere; }
.adam-comparison .note { margin-bottom:0; }
</style>
