<script setup>
import { computed, ref } from 'vue'
import trace from '../data/lab67-bmm.json'
import { profileEvent } from '../utils/profile-events.mjs'
const shape = ref('T8')
const selected = ref(157)
const current = computed(() => profileEvent(trace, shape.value, selected.value))
function change(value) {
  if (value === shape.value) return
  shape.value = value
  selected.value = value === 'T4' ? 123 : 157
}
const names = { forward:'前向', backward:'反向' }
</script>

<template>
  <section class="study bmm-events" aria-label="Lab67 补采报告的批量矩阵乘事件">
    <div class="tools" role="group" aria-label="输入长度">
      <button v-for="label in ['T4','T8']" type="button" :key="label" :aria-pressed="shape === label"
              @click="change(label)">{{ label }}</button>
      <span>每条输入有 {{ shape.slice(1) }} 个位置</span>
    </div>
    <p class="quiet">选一个事件编号，再看它的上级区间。</p>
    <div class="choices" role="group" aria-label="按出现顺序列出 12 次矩阵乘法">
      <button v-for="row of trace[shape]" :key="row.id" type="button" :aria-pressed="row.id === selected"
              @click="selected = row.id">{{ row.id }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv"><strong>事件 {{ selected }} · {{ names[current.stage] }}</strong><b>{{ current.us }} μs</b></div>
      <div class="shapes">左 [{{ current.left.join(',') }}]　右 [{{ current.right.join(',') }}]</div>
      <div class="path">
        <div v-for="([id,key],i) of current.path" :key="id">
          <span>{{ i ? '↑' : '●' }} {{ id }}</span><code>{{ key }}</code>
        </div>
      </div>
      <div class="result">相同输入形状共 <b>{{ current.group.length }}</b> 次，其中前向 <b>{{ current.forward }}</b> 次，反向 <b>{{ current.backward }}</b> 次。</div>
    </div>
    <p class="quiet">时间是这一次调用的 CPU total，含采集影响。向上读时，父区间已经包含子区间。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:.35em; margin-bottom:1em; }
.study button { min-height:44px; padding:.25em .2em; min-width:0; }
.tools button { min-width:3.2em; }
.study button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.shapes { margin:.4em 0; }
.path div { display:grid; grid-template-columns:4.6em minmax(0,1fr); gap:.3em; align-items:baseline; padding:.25em 0; border-top:1px solid var(--vp-c-divider); }
.path span { color:var(--mark); }
.path code { overflow-wrap:anywhere; white-space:normal; }
@container (max-width:31em) { .choices { grid-template-columns:repeat(4,minmax(0,1fr)); } }
@container (max-width:20em) { .choices { grid-template-columns:repeat(3,minmax(0,1fr)); } .path div { grid-template-columns:1fr; gap:0; } }
@container (max-width:14em) { .choices { grid-template-columns:repeat(2,minmax(0,1fr)); } }
</style>
