<script setup>
import { computed, ref } from 'vue'
import { cachePositions, schedules } from '../utils/cache-positions.mjs'
const plan = ref(schedules[1])
const windowed = ref(true)
const query = ref(5)
const state = computed(() => cachePositions(plan.value,query.value,windowed.value))
const values = { '窗外':'past','未来':'future','未写':'empty','可见':'on' }
</script>

<template>
  <section class="study cache-positions" aria-label="分块时每个查询能看哪些位置">
    <div class="choices plans" role="group" aria-label="分块长度">
      <button v-for="p in schedules" :key="p" type="button" :aria-pressed="plan===p" @click="plan=p">{{ p }}</button>
    </div>
    <div class="choices rules" role="group" aria-label="注意力规则">
      <button v-for="(label,i) in ['全历史','窗口 4']" :key="label" type="button"
              :aria-pressed="windowed===Boolean(i)" @click="windowed=Boolean(i)">{{ label }}</button>
    </div>
    <strong>选择查询的绝对位置</strong>
    <div class="queries" role="group" aria-label="查询位置">
      <button v-for="n in 7" :key="n" type="button" :aria-pressed="query===n-1" @click="query=n-1">{{ n-1 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv">本块新位置 <b>{{ state.start === state.end-1 ? state.start : state.start+' 到 '+(state.end-1) }}</b></div>
      <div class="slots">
        <div v-for="(label,i) in state.states" :key="i" :class="values[label]">
          <b>{{ i }}</b><span>{{ label }}</span>
        </div>
      </div>
      <div class="kv">本轮返回给注意力 <b>{{ state.returned.join('、') }}</b></div>
      <div class="kv">查询 {{ query }} 可见 <b>{{ state.visible.join('、') }}</b></div>
      <div class="kv">为下一轮保留 <b>{{ state.kept.join('、') }}</b></div>
      <div class="result">
        <div class="kv">累计处理位置数 <b>{{ state.end }}</b></div>
        <div class="kv">保留元素的载荷 <b>{{ state.retainedBytes }} B</b></div>
        <div class="kv">对应的底层存储 <b>{{ state.backingBytes }} B</b></div>
      </div>
    </div>
    <div class="quiet">“未来”已经在本块中写入，当前查询还不能看。“未写”表示本轮结束时尚未填入。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices,.queries,.slots { display:grid; gap:.38em; }
.choices { grid-template-columns:repeat(2,minmax(0,1fr)); margin-bottom:.5em; }
.queries { grid-template-columns:repeat(7,minmax(0,1fr)); margin:.45em 0 1em; }
.study button { padding:.25em .1em; min-height:44px; }
.study button[aria-pressed=true],.slots .on { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.slots { grid-template-columns:repeat(6,minmax(0,1fr)); margin:.6em 0 1em; }
.slots div { text-align:center; padding:.3em 0; border:1px solid transparent; border-radius:.25em; background:var(--tint); }
.slots b { display:block; }
.slots span { font-size:.85em; }
.slots .empty { background:transparent; border:1px dashed var(--vp-c-divider); color:var(--vp-c-text-2); }
.slots .future { color:var(--alt); border-color:currentColor; }
.quiet { margin-top:.65em; }
@container (max-width:23em) {
  .queries,.slots { grid-template-columns:repeat(4,minmax(0,1fr)); }
}
</style>
