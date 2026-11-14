<script setup>
import { computed, ref } from 'vue'

const requests = [
  { id: 'A', prompt: 2, outputs: 4, arrival: 1 },
  { id: 'B', prompt: 3, outputs: 1, arrival: 1 },
  { id: 'C', prompt: 4, outputs: 2, arrival: 2 }
]
const mode = ref('continuous')
const round = ref(1)
const frames = computed(() => {
  const counts = [0, 0, 0]
  const history = []
  let slots = []
  while (requests.some((r,i) => counts[i] < r.outputs)) {
    const step = history.length + 1
    if (mode.value === 'continuous' || slots.every(i => counts[i] === requests[i].outputs)) {
      slots = requests.map((_,i) => i).filter(i => requests[i].arrival <= step && counts[i] < requests[i].outputs).slice(0,2)
    }
    const rows = requests.map((r,i) => {
      const active = slots.includes(i) && counts[i] < r.outputs
      const input = active ? (counts[i] === 0 ? r.prompt : 1) : 0
      if (active) counts[i]++
      return {id:r.id, input, output:counts[i], cached:counts[i] ? r.prompt + counts[i] - 1 : 0,
        status:active ? (counts[i] === r.outputs ? '本轮完成' : '本轮生成') : (counts[i] === r.outputs ? '已完成' : (r.arrival > step ? '尚未到达' : '等待'))}
    })
    history.push(rows)
  }
  return history
})
const rows = computed(() => frames.value[round.value-1])
function switchMode(event) {
  mode.value = event.target.value
  round.value = Math.min(round.value, frames.value.length)
}
</script>

<template>
  <section class="batch-round" aria-label="逐轮观察三条请求">
    <h3>C 在哪一轮开始？</h3>
    <label>接纳规则 <select :value="mode" @change="switchMode"><option value="continuous">每轮可以换人</option><option value="locked">等整批结束</option></select></label>
    <label>查看第 <output>{{ round }}</output> 轮，共 {{ frames.length }} 轮
      <input v-model.number="round" type="range" min="1" :max="frames.length" step="1" aria-label="查看轮次">
    </label>
    <div class="requests">
      <div v-for="r in rows" :key="r.id">
        <strong>{{ r.id }} · {{ r.status }}</strong>
        <span>本轮输入 {{ r.input }}</span><span>累计输出 {{ r.output }}</span><span>已处理位置 {{ r.cached }}</span>
      </div>
    </div>
    <p>每项计数的单位都是 token。「已处理位置」累计这条请求算过 K/V 的位置，完成后仍保留读数供对照。</p>
  </section>
</template>

<style scoped>
.batch-round { margin: 1.4rem 0; padding: 1rem; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: .65rem; }
.batch-round h3 { margin: 0 0 .6rem; }
.batch-round label { display: flex; align-items: center; flex-wrap: wrap; gap: .4rem; margin: .55rem 0; }
.batch-round select { padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); border-radius: .35rem; background: var(--vp-c-bg); color: var(--vp-c-text-1); }
.batch-round input { width: 100%; accent-color: var(--vp-c-brand-1); }
.requests { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,8rem),1fr)); gap: .4rem; }
.requests div { padding: .5rem .65rem; display: flex; flex-direction: column; background: var(--vp-c-bg); }
.batch-round p { margin: .6rem 0 0; font-size: .88rem; color: var(--vp-c-text-2); }
</style>
