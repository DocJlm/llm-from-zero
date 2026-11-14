<script setup>
import { computed, ref, useId } from 'vue'
import corpus from '../../../../labs/20-text-tokenization/corpus.json'
import tokenizer from '../../../../labs/21-language-objectives/tokenizer.json'

const examples = [...corpus, { id: 'empty', text: '' }, { id: 'literal', text: '<eos>' }]
const selected = ref(examples[0].id)
const rounds = ref(2)
const uid = useId()
const source = computed(() => examples.find(example => example.id === selected.value).text)
const rows = computed(() => {
  let ids = Array.from(new TextEncoder().encode(source.value))
  const trace = [{ label: 'UTF-8 字节', ids }]
  for (const [index, [left, right]] of tokenizer.merges.slice(0, rounds.value).entries()) {
    const merged = []
    const next = tokenizer.eos_id + 1 + index
    for (let i = 0; i < ids.length; i++) {
      if (ids[i] === left && ids[i + 1] === right) {
        merged.push(next)
        i++
      } else {
        merged.push(ids[i])
      }
    }
    trace.push({ label: `第 ${index + 1} 轮 · ${left} + ${right} → ${next}`, ids: merged })
    ids = merged
  }
  return trace
})
const pieces = Array.from({ length: 256 }, (_, byte) => [byte])
for (const [index, [left, right]] of tokenizer.merges.entries()) {
  pieces[tokenizer.eos_id + 1 + index] = [...pieces[left], ...pieces[right]]
}
const restored = computed(() => {
  const bytes = rows.value.at(-1).ids.flatMap(id => pieces[id])
  return new TextDecoder('utf-8', { fatal: true }).decode(new Uint8Array(bytes))
})
</script>

<template>
  <section class="byte-merge" :aria-labelledby="uid">
    <h3 :id="uid">用两条固定规则编码</h3>
    <div class="options">
      <label>原文
        <select v-model="selected"><option v-for="sample in examples" :key="sample.id" :value="sample.id">{{ sample.text ? JSON.stringify(sample.text) : '空串' }}</option></select>
      </label>
      <label>使用几轮合并
        <select v-model.number="rounds"><option v-for="n in [0, 1, 2]" :key="n" :value="n">{{ n }} 轮</option></select>
      </label>
    </div>
    <ol class="trace" aria-label="编码步骤">
      <li v-for="row in rows" :key="row.label">
        <span>{{ row.label }}</span>
        <code>{{ '[' + row.ids.join(', ') + ']' }}</code>
      </li>
    </ol>
    <p role="status" aria-live="polite" aria-atomic="true">输出 {{ rows.at(-1).ids.length }} 个编号，还原原文为 <code>{{ JSON.stringify(restored) }}</code>。</p>
  </section>
</template>

<style scoped>
.byte-merge { margin: 1.5rem 0; padding: 1rem 1.25rem; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg-soft); }
.byte-merge h3 { margin: 0 0 .9rem; }
.options { display: flex; flex-wrap: wrap; gap: .65rem 1.25rem; }
.options label { display: grid; gap: .2rem; font-weight: 600; }
.options select { min-width: 7rem; max-width: 100%; padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; }
.trace { list-style: none; padding: 0; margin: 1rem 0; }
.trace li { display: grid; gap: .25rem; padding: .45rem 0; border-top: 1px solid var(--vp-c-divider); }
.trace span { color: var(--vp-c-text-2); font-size: .85rem; }
.trace code { overflow-wrap: anywhere; white-space: normal; width: fit-content; }
.byte-merge p { margin: .6rem 0 0; }
</style>
