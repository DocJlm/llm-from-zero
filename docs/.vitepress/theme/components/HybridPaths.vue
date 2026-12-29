<script setup>
import { computed, ref } from 'vue'
import data from '../data/hybrid-paths.json'
import { traceSources } from '../utils/hybrid-paths.mjs'

const selected = ref(0)
const position = ref(6)
const zero = ref(false)
const run = computed(() => data.cases[selected.value])
const split = computed(() => run.value.group !== 'single')
const layers = computed(() => traceSources(run.value.pattern, run.value.group, position.value))
const layersName = {L: '局部', G: '全局'}
function name(r) {
  if (r.group === 'isolated') return 'GL · 两层都隔离'
  if (r.group === 'leaking_global') return 'GL · 全局层漏隔离'
  return r.pattern + ' · ' + [...r.pattern].map(letter => layersName[letter]).join('、')
}
const canZero = computed(() => run.value.pattern === 'GL' && !split.value && position.value === 6)
const cleared = computed(() => canZero.value && zero.value)
const grad = computed(() => cleared.value ? data.zeroGlobal[0] : run.value.gradient[position.value][0])
const connected = computed(() => layers.value.at(-1).keys.includes(0))
</script>

<template>
  <section class="hybrid-paths" aria-label="Lab44 从输出沿掩码追到原输入">
    <label>从第一层到最后一层
      <select v-model="selected" @change="zero = false">
        <option v-for="(r,i) in data.cases" :key="i" :value="i">{{ name(r) }}</option>
      </select>
    </label>
    <label>从输出位置 {{ position }} 往回追
      <input type="range" min="0" max="6" step="1" aria-label="输出位置"
             v-model.number="position" @input="zero = false">
    </label>
    <p v-if="split" class="legend">文档 A 占 0–2，B 占 3–6。</p>
    <p v-else class="legend">同一篇文档，局部窗口含当前和前两个位置。</p>
    <div class="path" v-for="step in layers" :key="step.layer">
      <strong>第 {{ step.layer }} 层 · {{ layersName[step.kind] }}</strong>
      <span>{{ step.layer === 1 ? '追到输入' : '读第 ' + (step.layer - 1) + ' 层' }}</span>
      <div class="cells" :class="{split}" aria-hidden="true">
        <span v-for="i in 7" :key="i" :class="{on: step.keys.includes(i - 1)}">{{ i - 1 }}</span>
      </div>
      <span class="sr">按规则可达 {{ step.keys.join('、') }}</span>
    </div>
    <label v-if="canZero" class="toggle">
      <input v-model="zero" type="checkbox">清零全局层输出投影
    </label>
    <div role="status" aria-atomic="true">
      <div class="summary">输入 0 → 输出 {{ position }} · {{ connected ? '可达' : '无路径' }}</div>
      <div>输入 0 的梯度绝对值之和 <b>{{ grad.toFixed(6) }}</b></div>
      <p v-if="cleared">权重清零后，掩码允许的路径还在，梯度却为零。</p>
      <p v-else-if="split && position >= 3">{{ connected ? '全局层读到了文档 A，第二层无法撤销这次读取。' : '两层都挡住了来自文档 A 的信息。' }}</p>
      <p v-else>{{ connected ? '在这组固定权重下，确实测到了非零梯度。' : '按这组窗口规则，输入 0 传不到所选输出。' }}</p>
      <small>读完七个位置后，紧凑 KV 缓存共 <span style="white-space: nowrap">{{ run.bytes }} 字节。</span></small>
    </div>
  </section>
</template>

<style scoped>
.hybrid-paths {
  background: var(--vp-c-bg-soft);
  border: 1px solid var(--vp-c-divider);
  padding: clamp(12px, 3vw, 22px);
  border-radius: 14px;
  margin: 1.4em 0;
  font-variant-numeric: tabular-nums;
  line-height: 1.5;
}
label, select, input[type=range] { display: block; width: 100%; font: inherit; font-weight: 600; }
label + label { margin-top: .8em; }
select, input[type=range] { min-height: 44px; cursor: pointer; }
select { background: var(--vp-c-bg); color: var(--vp-c-text-1); appearance: auto; margin-top: .25em; padding: .25em; border: 1px solid var(--vp-c-divider); border-radius: .4em; }
input { accent-color: #1465b4; }
input[type=range] { appearance: auto; margin: 0; }
.toggle { display: flex; gap: .4em; align-items: center; cursor: pointer; min-height: 44px; margin-top: .5em; font-size: .94em; }
.toggle input { appearance: auto; width: 20px; height: 20px; flex-shrink: 0; }
:is(select,input):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
p { margin: .4em 0; line-height: inherit; }
.legend, small, .path > span { font-size: .9em; color: var(--vp-c-text-2); }
.path { margin-top: .8em; }
.path strong { margin-right: .7em; }
.cells { display: grid; grid-template-columns: repeat(7, minmax(0,1fr)); gap: .25em; margin-top: .35em; }
.cells span { border-radius: .3em; text-align: center; padding: .35em 0; background: var(--vp-c-bg); color: var(--vp-c-text-2); }
.cells .on { color: white; background: #135fa7; font-weight: 700; }
.split span:nth-child(4) { position: relative; }
.split span:nth-child(4)::before { content: ''; position: absolute; width: 2px; left: calc(-.125em - 1px); top: -.1em; bottom: -.1em; background: var(--vp-c-text-1); }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
[role=status] { margin-top: .9em; background: var(--vp-c-bg); border-radius: .6em; padding: .75em; }
.path > span { display: inline-block; }
.summary, .legend, [role=status] { text-wrap: balance; }
.summary { font-size: .94em; font-weight: 650; margin-bottom: .3em; }
b { color: var(--vp-c-brand-1); }
</style>
