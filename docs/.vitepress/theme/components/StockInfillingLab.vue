<script setup>
import { computed, ref } from 'vue'
import experiment from '../data/stock-infilling.json'

const event = ref('入库')
const format = ref('psm')
const model = ref('mixed')
const formats = { psm: '先前缀，再后缀（PSM）', spm: '先后缀，再前缀（SPM）', ar: '只给前缀（AR）' }
const models = { mixed: '普通与两种填空混合', ordinary: '只学普通顺序', 'prefix-first': '只学 PSM', 'suffix-first': '只学 SPM' }
const card = computed(() => experiment.cards[event.value])
const visible = computed(() => card.value.histories[format.value].slice(-2))
const row = computed(() => experiment.sample.find(x => x.model === model.value && x.format === format.value && x.event === event.value))
const aggregate = computed(() => experiment.test[model.value].find(x => x.format === format.value))
const pieces = value => JSON.stringify(value)
</script>

<template>
  <section class="stock-lab" aria-label="库存函数补全实验">
    <div class="stock-options">
      <label>库存事件 <select v-model="event"><option v-for="(_, key) in experiment.cards" :key="key" :value="key">{{ key }}</option></select></label>
      <label>训练方式 <select v-model="model"><option v-for="(label, key) in models" :key="key" :value="key">{{ label }}</option></select></label>
      <label>提问顺序 <select v-model="format"><option v-for="(label, key) in formats" :key="key" :value="key">{{ label }}</option></select></label>
    </div>
    <pre class="stock-document" aria-label="要补全的函数"><code>{{ card.prefix }}<mark>？</mark>{{ card.suffix }}</code></pre>
    <dl>
      <dt>预测前的最后两项</dt>
      <dd><code v-for="(token, i) in visible" :key="i">{{ pieces(token) }}</code></dd>
      <dt>首个预测 / 参考符号</dt>
      <dd><code>{{ pieces(row.first) }}</code> / <code>{{ pieces(row.target) }}</code></dd>
    </dl>
    <output aria-live="polite">
      <template v-if="format !== 'ar'">
        <strong>{{ row.ended ? '已生成结束符' : '四步内未生成结束符' }}</strong>
        <span>生成的中段为 <code>{{ pieces(row.span.join('')) }}</code>。拼回函数后，四个库存输入的检查{{ row.behavior ? '全部通过' : '未全部通过' }}。</span>
        <span>本组 48 份测试中，{{ aggregate.first_symbol_correct }} 份首符号正确，{{ aggregate.behavior_and_ended }} 份按时结束且行为正确。</span>
      </template>
      <span v-else>普通续写只核首个预测。本组 48 份测试中，{{ aggregate.first_symbol_correct }} 份首符号正确。</span>
    </output>
  </section>
</template>

<style scoped>
.stock-lab { margin: 1.4rem 0; padding: clamp(.75rem,2vw,1.35rem); border: 1px solid var(--vp-c-divider); border-left: 4px solid var(--vp-c-brand-1); border-radius: 6px; min-width: 0; }
.stock-options { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap: .75rem; }
.stock-options label { display: grid; align-content: start; gap: .25rem; min-width: 0; }
.stock-options select { width: 100%; min-width: 0; padding: .35em; border: 1px solid var(--vp-c-text-2); border-radius: 4px; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); appearance: auto; }
.stock-options select:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.stock-lab .stock-document { margin: 1em 0; padding: .7em; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); white-space: pre-wrap; overflow-wrap: anywhere; }
.stock-document mark { background: var(--vp-c-brand-1); color: var(--vp-c-bg); }
.stock-lab dt { margin-top: .65em; font-weight: 600; }
.stock-lab dd { margin: .3em 0; }
.stock-lab dd code { margin-right: .35em; }
.stock-lab output { display: grid; gap: .4em; border-top: 1px solid var(--vp-c-divider); padding-top: .75em; overflow-wrap: anywhere; }
</style>
