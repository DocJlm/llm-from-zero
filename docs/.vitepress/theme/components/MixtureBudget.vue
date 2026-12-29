<script setup>
import { computed, ref } from 'vue'
import data from '../data/mixture-draws.json'
import { mixtureEvents } from '../utils/mixture-budget.mjs'

const plans = [
  ['uniform_documents', '均匀抽文档'],
  ['desired_tokens', '概念占一半'],
  ['power_tokens', '平方根']
]
const domains = [['concept', '概念'], ['code', '代码'], ['qa', '问答']]
const plan = ref('desired_tokens')
const budget = ref(77)
const events = computed(() => mixtureEvents(data, plan.value))
const row = computed(() => events.value[budget.value - 1])
function show(token) {
  return token === ' ' ? '空格' : token === '\n' ? '换行' : token
}
</script>

<template>
  <section class="mixture-budget" aria-label="Lab37 抽样记录回放">
    <label>抽样方案
      <select v-model="plan">
        <option v-for="[key, name] in plans" :key="key" :value="key">{{ name }}</option>
      </select>
    </label>
    <label>读到第 {{ budget }} 次，共 256 次
      <input type="range" min="1" max="256" v-model.number="budget" aria-label="已呈现的目标数">
    </label>
    <div role="group" aria-label="跳到指定次数">
      <button v-for="n in [77, 78, 194, 256]" :key="n" type="button"
              :aria-pressed="budget === n" @click="budget = n">{{ n }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="event">
        <strong>{{ row.id }} · 第 {{ row.offset + 1 }} 个目标</strong>
        <span>{{ show(row.input) }} → {{ show(row.target) }}</span>
        {{ row.fresh ? '首次读到这个位置' : '这个位置以前读过' }}
      </p>
      <p>已覆盖 <b>{{ row.unique }}</b> / 194 个位置，<wbr>重复呈现 <b>{{ budget - row.unique }}</b> 次。</p>
      <div class="track" aria-hidden="true"><i :style="{width: (100 * row.unique / 194) + '%'}"></i></div>
      <dl>
        <div v-for="[key, name] in domains" :key="key">
          <dt>{{ name }}</dt><dd>{{ row.counts[key] }} 次</dd>
        </div>
      </dl>
    </div>
  </section>
</template>

<style scoped>
.mixture-budget { background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 14px; margin: 1.5em 0; padding: clamp(12px, 3vw, 22px); }
label { display: block; font-weight: 600; margin-bottom: .5em; }
select, button { font: inherit; background: var(--vp-c-bg); color: var(--vp-c-text-1); border: 1px solid var(--vp-c-divider); border-radius: 8px; cursor: pointer; min-height: 44px; }
select { appearance: auto; display: block; padding: .35em .6em; width: 100%; margin-top: .25em; }
input { display: block; width: 100%; height: 36px; margin: 0; cursor: pointer; accent-color: var(--vp-c-brand-1); }
[role="group"] { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .35em; }
button { font-weight: 600; }
button[aria-pressed="true"] { background: var(--vp-c-brand-3); color: var(--vp-c-white); border-color: var(--vp-c-brand-3); }
:is(select, input, button):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.event { display: grid; gap: .25em; padding: .75em; border-radius: .6em; background: var(--vp-c-bg); }
.event span { font-size: 1.24em; font-weight: 650; color: var(--vp-c-brand-1); }
p { margin: .8em 0; }
.track { height: 10px; overflow: hidden; border-radius: 5px; background: var(--vp-c-divider); }
i { display: block; height: 100%; background: var(--vp-c-brand-1); }
dl { display: grid; grid-template-columns: repeat(3, 1fr); gap: .25em; margin: .8em 0 0; }
dl div { min-width: 0; font-size: .93em; }
dt { color: var(--vp-c-text-2); }
dd { margin: 0; font-variant-numeric: tabular-nums; font-weight: 600; }
</style>
