<script setup>
import { computed, ref } from 'vue'
import { groups, counts, byTurn, gradeChange } from '../utils/vision-scores.mjs'

const category = ref(0)
const turn = ref(4)
const transfer = ref(false)
const current = computed(() => gradeChange(category.value, turn.value, transfer.value))
const bars = computed(() => [
  ['所有回答直接平均',current.value.micro],
  ['九个组均分再平均',current.value.macro]
])

function chooseTurn(t) {
  if (t === 1) transfer.value = false
  turn.value = t
}
function chooseCategory(event) {
  const id = Number(event.target.value)
  const max = counts[id].filter(Boolean).length
  chooseTurn(Math.min(turn.value, max))
  category.value = id
}
</script>

<template>
  <section class="turn-weight" aria-label="对话轮次与分数权重">
    <div class="row">
      <strong>给一个回答加 1 分</strong>
      <label>图片类别
        <select :value="category" @change="chooseCategory">
          <option v-for="(group,i) in groups" :key="group.key" :value="i">{{ group.name }}</option>
        </select>
      </label>
    </div>
    <div class="tabs" role="group" aria-label="选择加分的轮次">
      <button v-for="(n,i) in counts[category]" :key="i" type="button"
        :disabled="!n" :aria-pressed="turn===i+1" @click="chooseTurn(i+1)">
        第 {{ i+1 }} 轮<small>{{ n ? n+' 条' : '无回答' }}</small>
      </button>
    </div>
    <label class="move">
      <input v-model="transfer" :disabled="turn===1" type="checkbox">
      <span>同时给同一段对话的首轮减 1 分<span v-if="turn===1">（先选后续轮次）</span></span>
    </label>
    <output aria-live="polite" aria-atomic="true">
      <span>{{ groups[category].name }}共 {{ current.categorySize }} 条回答。所有类别合计，第 {{ turn }} 轮有 {{ current.turnSize }} 条。</span>
      <span v-for="([name,gain],i) in bars" :key="name" class="chart">
        <span class="row">{{ name }}<b>{{ gain===0?'不变':'+'+gain.toFixed(5) }}</b></span>
        <span class="axis" aria-hidden="true"><span :style="{width:gain/0.12*100+'%'}" :class="{joint:i===1}"></span></span>
      </span>
      <span class="math">{{ transfer ? '同类加减抵消，轮序组还剩' : '变化来自两个组' }}</span>
      <span class="formula">(1/{{ transfer?current.turnSize:current.categorySize }} {{ transfer?'−':'+' }} 1/{{ transfer?byTurn[0]:current.turnSize }}) ÷ {{ current.bins }}</span>
    </output>
    <small>两条刻度都从 0 到 0.12 分。分组取自公开对话，加减分是练习设定。</small>
  </section>
</template>

<style scoped>
.turn-weight { --ink:#155f61; --mark:#ae4c17; --paper:#f3f8f6; margin:1.35em 0; padding:clamp(.65rem,2vw,1.35rem); border-block:2px solid var(--ink); line-height:1.6; background:var(--paper); font-variant-numeric:tabular-nums; }
.dark .turn-weight { --ink:#84ded3; --mark:#ffb389; --paper:#19292a }
.turn-weight .row, .turn-weight label { display:flex; flex-wrap:wrap; gap:.3em .7em; align-items:center; justify-content:space-between }
.turn-weight select, .turn-weight button { appearance:auto; font:inherit; cursor:pointer; min-width:0; min-height:44px; background:var(--vp-c-bg); color:inherit; padding:.32em .48em; border:1px solid var(--vp-c-divider); border-radius:5px }
.turn-weight { container-type:inline-size }
.turn-weight .tabs { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.4em; margin-top:.85em }
@container (min-width:25em) {
  .turn-weight .tabs { grid-template-columns:repeat(4,minmax(0,1fr)) }
}
.turn-weight .tabs button { appearance:none }
.turn-weight .tabs button[aria-pressed=true] { background:var(--ink); color:var(--paper); font-weight:650 }
.turn-weight .tabs button:disabled { cursor:default; color:var(--vp-c-text-2); background:transparent; border-style:dashed }
.turn-weight small { display:block; font-size:.86em }
.turn-weight .move { display:grid; grid-template-columns:auto 1fr; min-height:44px; gap:.55em; margin:.65em 0; cursor:pointer }
.turn-weight input { appearance:auto; width:1.1em; height:1.1em; accent-color:var(--ink) }
.turn-weight :is(input,select,button):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:3px }
.turn-weight output, .chart, .axis, .axis span, .formula, .math { display:block }
.turn-weight output { border-top:1px solid var(--vp-c-divider); padding:.85em 0 .45em }
.turn-weight .chart { margin: .68em 0 }
.turn-weight .chart b { font-family:var(--vp-font-family-mono); font-weight:650 }
.turn-weight .axis { width:100%; margin-top:.25em; background:var(--vp-c-divider); border-radius:2px; overflow:hidden }
.turn-weight .axis span { height:.58em; background:var(--ink) }
.turn-weight .axis .joint { background:var(--mark) }
.turn-weight .formula { color:var(--mark); font-weight:650; overflow-wrap:anywhere }
.turn-weight > small { color:var(--vp-c-text-2) }
</style>
