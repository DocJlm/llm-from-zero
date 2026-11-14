<script setup>
import { computed, ref } from 'vue'
import data from '../../../../labs/179-strip-block-search/strips.json'

const length = ref(8)
const budget = ref(18)
const selected = ref('0135')
const ids = data.blocks.map((_, i) => i)
const names = { state: '递推', history: '存历史', point: '逐点' }
function predict(strip, keep) {
  let values = strip
  for (const index of keep) {
    const [kind,a,b] = data.blocks[index]
    let memory = 0
    const keys = [], past = []
    values = values.map(x => {
      if (kind === 'point') return x + b*Math.tanh(a*x)
      if (kind === 'state') {
        memory = a*memory + x
        return x + b*memory
      }
      keys.push(a*x)
      past.push(b*Math.tanh(x))
      const logits = keys.map(k => x*k)
      const peak = Math.max(...logits)
      const weights = logits.map(v => Math.exp(v-peak))
      return x + weights.reduce((s,w,i) => s+w*past[i],0)/weights.reduce((s,w) => s+w)
    })
  }
  return values
}
const reference = Object.fromEntries(['calibration','validation'].map(k => [k,data[k].map(x => predict(x,ids))]))
function error(keep, split) {
  let sum = 0, count = 0
  for (const [i,strip] of data[split].entries()) {
    predict(strip,keep).forEach((x,j) => {
      sum += (x-reference[split][i][j])**2
      count++
    })
  }
  return sum/count
}
const singles = ids.map(i => error(ids.filter(j => j!==i),'calibration'))
const choices = []
for (const i of ids) {
  for (const j of ids.slice(i+1)) {
    const keep = ids.filter(k => k!==i && k!==j)
    choices.push({key:keep.join(''),keep,removed:[i,j],proxy:singles[i]+singles[j],
      joint:error(keep,'calibration'),validation:error(keep,'validation')})
  }
}
choices.sort((a,b) => a.key.localeCompare(b.key))
const rows = computed(() => choices.map(row => {
  const cost = {state:1, history:2*length.value, point:0}
  const slots = row.keep.map(i => cost[data.blocks[i][0]])
  return {...row,slots,total:slots.reduce((a,b) => a+b)}
}))
const current = computed(() => rows.value.find(row => row.key===selected.value))
const feasible = computed(() => rows.value.filter(row => row.total<=budget.value))
function best(field) {
  return feasible.value.reduce((winner,row) => !winner || row[field]<winner[field] ? row : winner,null)
}
const selection = computed(() => ['proxy','joint'].map(field => best(field)?.keep.join('、') ?? '无可行候选'))
const metrics = computed(() => [current.value.proxy,current.value.joint,current.value.validation])
const fmt = n => n.toFixed(6)
</script>

<template>
<section class="strip-lab" aria-label="纸带工序实验">
  <div class="strip-options">
    <label>部署纸带长度<select v-model.number="length"><option v-for="n in [4,8,16]" :key="n" :value="n">{{ n }}</option></select></label>
    <label>能保留几个历史数<select v-model.number="budget"><option v-for="n in [0,2,9,10,17,18,33,34]" :key="n" :value="n">{{ n }}</option></select></label>
  </div>
  <p class="strip-count" aria-live="polite">15 个候选中，{{ feasible.length }} 个符合预算。</p>
  <dl class="strip-winners">
    <div><dt>按单删误差之和选</dt><dd>{{ selection[0] }}</dd></div>
    <div><dt>按联合校准误差选</dt><dd>{{ selection[1] }}</dd></div>
  </dl>
  <label class="strip-pick">检查保留的四道工序<select v-model="selected"><option v-for="row in rows" :key="row.key" :value="row.key">{{ row.keep.join('、') }}</option></select></label>
  <p class="strip-cost">共用 {{ current.total }} 个历史数，{{ current.total<=budget ? '符合预算' : '超过预算' }}。</p>
  <dl class="strip-metrics">
    <div v-for="(label,i) in ['单删误差之和','联合校准均方差','独立验证均方差']" :key="label"><dt>{{ label }}</dt><dd>{{ fmt(metrics[i]) }}</dd></div>
  </dl>
  <details><summary>逐道核算占用和被删工序的误差</summary>
    <ul class="strip-slots"><li v-for="(id,i) in current.keep" :key="id">第 {{ id }} 道（{{ names[data.blocks[id][0]] }}）保留 {{ current.slots[i] }} 个数</li></ul>
    <ul class="strip-singles"><li v-for="id in current.removed" :key="id">只删第 {{ id }} 道时，校准均方差为 {{ fmt(singles[id]) }}</li></ul>
  </details>
</section>
</template>

<style scoped>
.strip-lab { border: 1px solid var(--vp-c-divider); border-radius: .55rem; padding: 1rem; font-variant-numeric: tabular-nums; }
.strip-options { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap: .6rem; }
.strip-lab label { display: grid; gap: .2rem; }
.strip-lab select { width: 100%; color: inherit; background: var(--vp-c-bg); font: inherit; border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .22em; }
.strip-count { font-weight: 600; }
.strip-lab dl div { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .2em .7em; border-bottom: 1px solid var(--vp-c-divider); padding: .25em 0; }
.strip-lab dd { margin: 0; }
.strip-lab details { overflow-wrap: anywhere; }
</style>
