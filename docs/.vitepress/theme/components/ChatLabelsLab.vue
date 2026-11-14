<script setup>
import { computed, ref, useId } from 'vue'

const heading = useId()
const length = ref(7)
const filterById = ref(false)
const word = ['BOS', 'USER', '甲', 'EOT', 'ASSISTANT', '乙', 'EOT',
  'USER', '丙', 'EOT', 'ASSISTANT', '丁', 'EOT']
const ids = [2, 3, 6, 5, 4, 7, 5, 3, 8, 5, 4, 9, 5]
const answers = new Set([5, 6, 11, 12])
const rows = computed(() => word.map((token, i) => {
  const real = i < length.value
  const id = real ? ids[i] : 5
  const scored = real && answers.has(i) && !(filterById.value && id === 5)
  return { i, token: real ? token : 'PAD', id, label: scored ? id : -100, scored }
}))
const selected = computed(() => rows.value.filter(row => row.scored))
</script>

<template>
  <section class="chat-labels" :aria-labelledby="heading">
    <h3 :id="heading">哪一格还教模型停下来？</h3>
    <p>从右侧截断两轮对话，再补齐到 13 格。这里故意让 PAD 和 EOT 共用编号 5。</p>
    <label :for="heading+'-length'">保留前 <output>{{ length }}</output> 个真实 token</label>
    <input :id="heading+'-length'" v-model.number="length" type="range" min="1" max="13" step="1">
    <label class="choice"><input v-model="filterById" type="checkbox">试试把所有编号 5 的标签都屏蔽</label>
    <p class="readout" role="status">有效目标 {{ selected.length }} 个，回答结束符 {{ selected.filter(r => r.token === 'EOT').length }} 个。<span v-if="!selected.length">没有可用于平均损失的目标。</span></p>
    <ol class="tokens" aria-label="按完整序列位置排列的标签">
      <li v-for="row in rows" :key="row.i" :class="{scored: row.scored}">
        <small>位置 {{ row.i }}</small><strong>{{ row.token }}</strong><span>编号 {{ row.id }}</span>
        <span>标签 {{ row.label }}</span>
        <small v-if="row.scored">由位置 {{ row.i - 1 }} 预测</small>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.chat-labels { margin: 1.4rem 0; padding: 1rem; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: .75rem; }
.chat-labels h3 { margin: 0; }
.chat-labels label { display: block; font-weight: 600; }
.chat-labels input[type=range] { width: 100%; margin: .4rem 0 .7rem; }
.chat-labels input { accent-color: var(--vp-c-brand-1); }
.chat-labels .choice { display: flex; gap: .5rem; align-items: center; }
.readout { font-weight: 600; }
.chat-labels .tokens { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,6.8rem),1fr)); gap: .4rem; margin: .6rem 0 0; padding: 0; list-style: none; }
.chat-labels .tokens li { display: flex; flex-direction: column; margin: 0; padding: .4rem; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; font-size: .82rem; line-height: 1.5; }
.chat-labels .tokens .scored { border-color: var(--vp-c-brand-1); }
.chat-labels strong { font-family: var(--vp-font-family-mono); }
</style>
