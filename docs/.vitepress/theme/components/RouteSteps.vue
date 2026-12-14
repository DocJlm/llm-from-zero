<script setup>
import { computed, ref } from 'vue'
import { lanes, routes, steps } from '../route-steps.mjs'

const selected = ref([0, 1, 0])
const sameLane = ref(false)
const current = computed(() => routes(selected.value, sameLane.value))
function reset() {
  selected.value = [0, 1, 0]
  sameLane.value = false
}
</script>

<template>
  <section class="study borrow" aria-label="借相机的两套流程">
    <div class="tools">
      <strong>怎样连到下一步</strong>
      <button class="reset" type="button" @click="reset">还原</button>
    </div>
    <div class="rules" role="group" aria-label="连线条件">
      <button type="button" :aria-pressed="!sameLane" @click="sameLane = false">只看步号</button>
      <button type="button" :aria-pressed="sameLane" @click="sameLane = true">还要同一流程</button>
    </div>
    <div class="board">
      <div class="pair headings"><span v-for="lane in lanes" :key="lane">{{ lane }}</span></div>
      <template v-for="(items, i) in steps" :key="i">
        <svg v-if="i" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true">
          <line v-for="edge in current.adjacent" :key="edge.from + '-' + edge.to"
            :x1="25 + edge.from * 50" :x2="25 + edge.to * 50" y1="0" y2="40" />
          <line v-if="selected[i - 1] === selected[i] || !sameLane" class="chosen"
            :class="{cross: selected[i - 1] !== selected[i]}"
            :x1="25 + selected[i - 1] * 50" :x2="25 + selected[i] * 50" y1="0" y2="40" />
        </svg>
        <div class="pair picks" role="group" :aria-label="'第' + (i + 1) + '步'">
          <button v-for="(item, j) in items" :key="item" type="button"
            :aria-label="lanes[j] + '第' + (i + 1) + '步，' + item"
            :aria-pressed="selected[i] === j" @click="selected[i] = j">
            <span>{{ i + 1 }}</span>{{ item }}
          </button>
        </div>
      </template>
    </div>
    <div role="status" aria-atomic="true" class="result">
      <div>规则允许 <b>{{ current.paths.length }}</b> 条路线，所选路线{{ current.accepted ? '能通过' : '被拦下' }}。</div>
      <div v-if="current.changes.length" class="warning">
        第 {{ current.changes.map(n => n + 1).join('、') }} 步换了流程。{{ current.accepted ? '两份说明都不支持这样走。' : '每一步选同一列就能接通。' }}
      </div>
      <div v-else>三步都能在{{ lanes[selected[0]] }}的说明里找到。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.borrow { --ink:#116754; --wash:#e1f1e9; --warn:#954109; }
.dark .borrow { --ink:#8ee0bd; --wash:#173c35; --warn:#ffbf86; }
.borrow button { min-height:44px; padding:.42em .25em; color:var(--vp-c-text-1); }
.borrow .reset { margin-inline-start:auto; padding-inline:.7em; color:var(--ink); }
.rules { display:flex; flex-wrap:wrap; gap:.45em; margin-top:.7em; }
.rules button { flex:auto; padding-inline:.45em; }
.rules button[aria-pressed=true] { background:var(--ink); color:var(--vp-c-bg); border-color:var(--ink); }
.board { max-width:26em; margin:1em auto; }
.pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); text-align:center; }
.headings { color:var(--vp-c-text-2); margin-bottom:.4em; }
.picks button { margin-inline:.3em; position:relative; }
.picks button span { font-size:.85em; margin-right:.32em; font-variant-numeric:tabular-nums; }
.picks button[aria-pressed=true] { color:var(--ink); border-color:currentColor; background:var(--wash); box-shadow:inset 0 0 0 1px; }
.board svg { display:block; width:100%; height:2.1em; pointer-events:none; }
.board line { stroke:var(--vp-c-text-3); stroke-width:1.3; vector-effect:non-scaling-stroke; }
.board .chosen { stroke:var(--ink); stroke-width:3.5; }
.board .cross { stroke:var(--warn); stroke-dasharray:6 3; }
.result b { font-size:1.2em; color:var(--ink); }
.warning { color:var(--warn); }
@container (max-width:17em) {
  .picks button { margin-inline:.18em; font-size:.89em; }
}
</style>
