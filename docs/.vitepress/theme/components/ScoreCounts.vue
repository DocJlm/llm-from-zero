<script setup>
import { computed, ref } from 'vue'
import { compatibleCounts, maxQuestions, scoreCounts, showScore } from '../utils/score-counts.mjs'

const input = ref('256')
const n = computed(() => /^[1-9][0-9]{0,3}$/.test(input.value) ? Number(input.value) : 0)
const rows = computed(() => n.value > 0 && n.value <= maxQuestions ? scoreCounts(n.value) : [])
const matches = computed(() => rows.value.filter(r => r.match !== null).length)
const expanded = ref(false)
const available = computed(compatibleCounts)
</script>

<template>
  <section class="study score-counts" aria-label="由两个百分数反查可能的题数">
    <div class="tools">
      <label>题数
        <input v-model="input" inputmode="numeric" type="text" autocomplete="off"
          aria-label="试卷题数，1 到 1319" :aria-invalid="!rows.length"
          @keydown.enter.prevent />
      </label>
      <button type="button" @click="input = '256'; expanded = false">重置</button>
    </div>
    <div class="choices presets" role="group" aria-label="常用题数">
      <span class="quiet">试一试</span>
      <button type="button" v-for="size in [256,284,1319]" :key="size"
        :aria-pressed="n === size" @click="input = String(size)">{{ size }} 题</button>
    </div>
    <div role="status" aria-atomic="true">
      <p v-if="!rows.length" class="warn">请填 1 到 1319 之间的整数。</p>
      <template v-else>
        <div class="outcomes">
          <div class="sheet" v-for="row in rows" :key="row.target" :class="{ hit: row.match !== null }">
            <div class="kv"><strong>{{ showScore(row.target) }}</strong>
              <b>{{ row.match === null ? '凑不出' : '可得到' }}</b></div>
            <div v-for="item in row.near" :key="item.count" class="kv example"
              :class="{ exact: item.count === row.match }">
              <span>答对 {{ item.count }} 题</span><span>{{ showScore(item.points) }}</span>
            </div>
          </div>
        </div>
        <p v-if="matches === 2" class="verdict">{{ n }} 题能同时解释这两个数。还得核对实际计入的题号。</p>
        <p v-else class="verdict">{{ n }} 题{{ matches ? '只能解释其中一个数。' : '无法得到这两个数中的任何一个。' }}</p>
      </template>
    </div>
    <button type="button" class="reveal" :aria-expanded="expanded" @click="expanded = !expanded">
      {{ expanded ? '收起可行题数' : '找出范围内所有可行题数' }}
    </button>
    <div v-if="expanded" class="choices options" aria-label="可同时得到两个百分数的题数" role="group">
      <button type="button" v-for="size in available" :key="size" :aria-pressed="n === size"
        @click="input = String(size)">{{ size }}</button>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.score-counts :is(input,button) { min-height:44px; max-width:100%; }
.score-counts input {
  width:4.85em; padding:.32em .5em; color:var(--vp-c-text-1);
  border:1px solid var(--vp-c-text-2); border-radius:.35em; background:var(--vp-c-bg);
  font:inherit; font-weight:600; text-align:center;
}
.score-counts input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
.choices { display:flex; align-items:center; flex-wrap:wrap; gap:.4em; margin-top:.7em; }
.choices button { padding-inline:.55em; }
.choices button[aria-pressed=true] { background:var(--vp-c-brand-soft); border-color:var(--mark); text-decoration:underline; text-underline-offset:.18em; }
.options { display:grid; grid-template-columns:repeat(9,minmax(0,1fr)); gap:.28em; }
.options button { padding-inline:.08em; }
@container (max-width:29em) {
  .choices { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.26em; }
  .choices button { padding-inline:.06em; }
  .presets .quiet { display:none; }
  .tools { gap:.42em; }
}
.outcomes { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.6em; margin-top:1em; }
.sheet { border-radius:.5em; background:var(--tint); padding:.7em .8em; }
.sheet strong { font-size:1.24em; }
.sheet b, .warn { color:var(--alt); }
.hit b,.exact { color:var(--mark); font-weight:700; }
.example { margin-top:.45em; font-size:.94em; }
.score-counts p { margin:.85em 0; }
.reveal { text-align:left; }
@container (max-width:30em) { .outcomes { grid-template-columns:minmax(0,1fr); } }
</style>
