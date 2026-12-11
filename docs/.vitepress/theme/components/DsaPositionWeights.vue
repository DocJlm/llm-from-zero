<script setup>
import { computed, ref } from 'vue'

const indexScores = [
  [1, 3, 2, 4],
  [2, 1, 4, 3],
  [1, 4, 2, 3],
  [4, 2, 3, 1]
]
const heads = [[0, 1, 2, 3], [2, -1, 0, 1]]
const position = ref(0)
const budget = ref(2)
const decode = ref(false)

const selection = computed(() => {
  const scores = indexScores[position.value]
  const available = scores.map((_, i) => i).slice(0, position.value + 1)
  available.sort((a, b) => scores[b] - scores[a])
  const chosen = available.slice(0, budget.value)
  const padding = decode.value ? 0 : budget.value - chosen.length
  const weights = heads.map(head => {
    const total = chosen.reduce((sum, i) => sum + Math.exp(head[i]), 0)
    return head.map((score, i) => chosen.includes(i) ? Math.exp(score) / total : 0)
  })
  return { chosen, slots: [...chosen, ...Array(padding).fill('空位')], weights }
})
</script>

<template>
  <section class="dsa" aria-label="四个位置的候选与权重">
    <div class="controls">
      <label>查询位置
        <select v-model.number="position">
          <option v-for="n in 4" :key="n" :value="n - 1">{{ n - 1 }}</option>
        </select>
      </label>
      <label>名额
        <select v-model.number="budget">
          <option v-for="n in 4" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
      <label><input v-model="decode" type="checkbox">逐词解码</label>
    </div>
    <div class="slots" aria-live="polite" aria-atomic="true">
      <strong>{{ decode ? '解码' : '预填' }}返回的槽</strong>
      <span v-for="(slot, i) in selection.slots" :key="i" :class="{ empty: slot === '空位' }" data-slot>
        {{ slot }}
      </span>
    </div>
    <div v-for="(score, i) in indexScores[position]" :key="i" class="position" :data-position="i">
      <div class="entry">
        <strong>位置 {{ i }}</strong>
        <span v-if="i > position">尚未到达</span>
        <span v-else :class="{ picked: selection.chosen.includes(i) }">
          {{ score }} 分 · {{ selection.chosen.includes(i) ? '入选' : '落选' }}
        </span>
      </div>
      <div class="weights">
        <div v-for="(weights, h) in selection.weights" :key="h" class="head">
          <span>头 {{ h + 1 }}</span>
          <span class="track" aria-hidden="true"><span :style="{ width: (weights[i] * 100) + '%' }"></span></span>
          <span class="value" :data-weight="weights[i]">{{ weights[i].toFixed(4) }}</span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.dsa {
  container-type: inline-size;
  margin: 1.25em 0;
  font-size: var(--ev-doc-font-size, 16px);
  font-variant-numeric: tabular-nums;
  line-height: 1.55;
  border-block: 1px solid var(--vp-c-divider);
}
.controls, label, .slots { display: flex; flex-wrap: wrap; gap: .4em; align-items: center; }
.controls { padding: .85em 0; gap: .5em 1.1em; }
label { cursor: pointer; min-height: 2.2em; }
select {
  min-width: 3.3em;
  font: inherit;
  appearance: auto;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: .3em;
  padding: .28em .45em;
}
input { accent-color: var(--vp-c-brand-1); width: 1.1em; height: 1.1em; }
:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: .2em; }
.slots { background: var(--vp-c-bg-soft); padding: .7em; }
.slots strong { margin-right: .4em; }
.slots span {
  min-width: 2.6em;
  text-align: center;
  padding: .15em .35em;
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  border: 1px solid currentColor;
  border-radius: .25em;
}
.slots .empty { background: transparent; border-style: dashed; color: var(--vp-c-text-2); }
.position { display: grid; grid-template-columns: 8.3em 1fr; gap: .6em; padding: .7em .1em; }
.position + .position { border-top: 1px solid var(--vp-c-divider); }
.entry { display: grid; }
.entry span { color: var(--vp-c-text-2); }
.entry .picked { color: var(--vp-c-brand-1); }
.head { display: grid; grid-template-columns: auto 1fr 4em; align-items: center; gap: .65em; }
.value { text-align: right; }
.track { height: .55em; background: var(--vp-c-default-soft); }
.track span { display: block; height: 100%; background: var(--vp-c-brand-1); }
.head + .head .track span { background: var(--vp-c-green-1, #14926b); }
@container (max-width: 24em) {
  .position { grid-template-columns: 1fr; gap: .25em; }
  .entry { display: flex; justify-content: space-between; flex-wrap: wrap; gap: .25em; }
  .slots strong { flex-basis: 100%; }
}
</style>
