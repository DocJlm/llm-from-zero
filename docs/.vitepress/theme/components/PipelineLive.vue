<script setup>
import { computed, ref } from 'vue'
import table from '../data/pipeline-live.json'
import { liveSlots } from '../utils/pipeline-live.mjs'

const plan = ref(1)
const tick = ref(12)
const end = computed(()=>Math.max(...table[plan.value].flat().map(pair=>pair[1])))
const result = computed(()=>liveSlots(table[plan.value],Math.min(tick.value,end.value)))
const titles = ['均衡 · 先填后排','均衡 · 1F1B','阶段 1 加倍 · 先填后排','阶段 1 加倍 · 1F1B']
function change(event) {
  plan.value = Number(event.target.value)
  tick.value = Math.min(tick.value,end.value)
}
</script>

<template>
  <section class="study pipeline-live" aria-label="流水线里还有哪些微批">
    <label>选择时间图
      <select :value="plan" @change="change">
        <option v-for="(name,i) in titles" :key="name" :value="i">{{ name }}</option>
      </select>
    </label>
    <div class="kv">
      <button type="button" :disabled="tick===0" @click="tick--" aria-label="前一时刻">−</button>
      <strong>时刻 {{ tick }} / {{ end }}</strong>
      <button type="button" :disabled="tick===end" @click="tick++" aria-label="后一时刻">+</button>
    </div>
    <input type="range" :max="end" min="0" step="1" v-model.number="tick" aria-label="抽象时刻">
    <p class="quiet">着色的编号是这一段仍要保留状态的微批。已经释放和还未进入都留空。</p>
    <div role="status" aria-atomic="true">
      <div v-for="(row,i) in result.stages" :key="i" class="stage">
        <div class="kv"><span>阶段 {{ i }}</span><b>{{ row.active.length }} 份 · {{ row.bytes }} B</b></div>
        <div class="cells">
          <span v-for="m in 8" :key="m" :class="{busy:row.active.includes(m-1)}">{{ row.active.includes(m-1)?m-1:'' }}</span>
        </div>
      </div>
      <div class="result kv">四段同时保留 <b>{{ result.total }} B</b></div>
    </div>
    <p class="quiet">只数题设的保存槽。切换时保留原时刻，超出新图范围则停在终点。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.stage { margin:.65em 0; }
.cells { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:.3em; }
.cells span { border-radius:.22em; text-align:center; font-weight:600; height:1.6em; background:var(--tint); border:1px solid var(--vp-c-divider); }
.cells .busy { background:var(--vp-c-brand-3); color:var(--vp-c-white); border-color:transparent; }
.study select { display:block; width:100%; margin:.35em 0 1em; min-height:44px; }
.study button { min-width:44px; height:44px; padding:.25em; }
.study button:disabled { opacity:.5; }
input[type=range] { width:100%; min-height:34px; cursor:pointer; accent-color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
@container (max-width:18em) { .study select { font-size:.82em; padding-inline:.15em; } }
</style>
