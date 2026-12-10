<script setup>
import { computed, ref } from 'vue'

const first = [10, 9, 8, 7, 1, 0, -1]
const second = [2, 6, 12, 11, 9, 4, 5]
const visible = ref(5)
const budget = ref(2)
const pinLatest = ref(true)

const result = computed(() => {
  const groups = []
  for (let pos = 0; pos < visible.value; pos += 2) {
    groups.push({ id: pos / 2, score: Math.max(...first.slice(pos, Math.min(pos + 2, visible.value))) })
  }
  const newest = groups.length - 1
  groups.sort((a, b) => {
    if (pinLatest.value && a.id !== b.id) {
      if (a.id === newest) return -1
      if (b.id === newest) return 1
    }
    return b.score - a.score
  })
  const blocks = groups.slice(0, budget.value).map(g => g.id).sort((a,b) => a-b)
  const slots = first.map((_,i) => i).filter(i => blocks.includes(Math.floor(i/2)))
  const reachable = slots.filter(i => i < visible.value)
  const picked = [...reachable].sort((a,b) => second[b] - second[a]).slice(0,2)
  return { blocks, slots, reachable, picked }
})
</script>

<template>
  <section class="candidate-trace" aria-label="候选块与可见位置实验">
    <div class="choices">
      <label>已看见的位置数
        <select v-model.number="visible"><option v-for="n in 7" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label>可选块数
        <select v-model.number="budget"><option v-for="n in 3" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label><input v-model="pinLatest" type="checkbox">保留最新位置所在块</label>
    </div>
    <div class="groups" aria-label="第一层的分块和位置分数">
      <div v-for="block in 4" :key="block" class="block" :class="{ selected: result.blocks.includes(block-1) }">
        <strong>块 {{ block-1 }}</strong>
        <span v-for="pos in [2*(block-1),2*(block-1)+1].filter(i => i < first.length)" :key="pos">
          位置 {{ pos }} · {{ pos < visible ? first[pos]+' 分' : '未到' }}
        </span>
      </div>
    </div>
    <dl aria-live="polite">
      <dt>选中的块</dt><dd data-field="blocks">{{ result.blocks.join('、') }}</dd>
      <dt>块所覆盖的位置</dt><dd data-field="slots">{{ result.slots.join('、') }}</dd>
      <dt>其中已可见</dt><dd data-field="reachable">{{ result.reachable.join('、') }}</dd>
      <dt>下一层重排后选中</dt><dd data-field="picked">{{ result.picked.join('、') }}</dd>
    </dl>
  </section>
</template>

<style scoped>
.candidate-trace { margin:1rem 0; padding:1rem; border:1px solid var(--vp-c-divider); border-radius:.5rem; }
.choices,.choices label { display:flex; align-items:center; flex-wrap:wrap; gap:.5rem; }
.choices { gap:.65rem 1.1rem; }
select { color:var(--vp-c-text-1); background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:.3rem; font:inherit; padding:.25rem .65rem; }
input { accent-color:var(--vp-c-brand-1); }
.groups { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,8em),1fr)); gap:.5rem; margin:1rem 0; }
.block { display:grid; gap:.15rem; padding:.45rem .6rem; border:1px solid var(--vp-c-divider); border-radius:.3rem; }
.selected { border-color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); }
dl { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:.25rem .8rem; margin:0; }
dd { margin:0; font-variant-numeric:tabular-nums; }
</style>
