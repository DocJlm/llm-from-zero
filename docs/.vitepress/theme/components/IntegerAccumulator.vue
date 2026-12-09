<script setup>
import { computed, ref } from 'vue'
import { accumulate, examples } from '../utils/integerAccumulator.mjs'

const selected = ref(0)
const bits = ref(8)
const reverse = ref(false)
const sample = computed(() => examples[selected.value])
const result = computed(() => accumulate(sample.value, bits.value, reverse.value))
const final = computed(() => result.value.steps.at(-1))
</script>

<template>
  <section class="sum-codes" aria-label="整数累加的逐步对照">
    <div class="examples" role="group" aria-label="选择两组码">
      <button v-for="(item,i) in examples" :key="item.name" type="button"
              :aria-pressed="selected === i" @click="selected = i">{{ item.name }}</button>
    </div>
    <div class="settings">
      <label>有符号位数
        <select v-model="bits">
          <option v-for="n in [8,9,10,11]" :value="n" :key="n">{{ n }}</option>
        </select>
      </label>
      <label><input v-model="reverse" type="checkbox">倒序</label>
    </div>
    <div class="codes">
      <div>权重码 <samp>{{ sample.w.join(' ') }}</samp></div>
      <div>输入码 <samp>{{ sample.x.join(' ') }}</samp></div>
    </div>
    <p class="range">能保存的整数范围为 {{ result.low }} 到 {{ result.high }}</p>
    <ol aria-label="按实际相加顺序排列的五步">
      <li v-for="(row,i) in result.steps" :key="row.term" :class="{ outside: row.outside }">
        <div class="step">
          <b>第 {{ i + 1 }} 步</b>
          <span>第 {{ row.term }} 项乘积 <b>{{ row.product }}</b></span>
          <strong v-if="row.outside">精确和越界</strong>
        </div>
        <dl>
          <div><dt>精确</dt><dd>{{ row.exact }}</dd></div>
          <div><dt>回绕</dt><dd :class="{ changed: row.wrap !== row.exact }">{{ row.wrap }}</dd></div>
          <div><dt>饱和</dt><dd :class="{ changed: row.clip !== row.exact }">{{ row.clip }}</dd></div>
        </dl>
      </li>
    </ol>
    <div role="status" aria-atomic="true">
      <b>{{ result.first ? '第 ' + result.first + ' 步首次越界。' : '五步都在范围内。' }}</b>
      乘回尺度后，精确值为 {{ final.exact / 16 }}，回绕为 {{ final.wrap / 16 }}，饱和为 {{ final.clip / 16 }}。
    </div>
  </section>
</template>

<style scoped>
.sum-codes {
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  padding: clamp(10px, 3vw, 20px);
  margin: 1.4em 0;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
  line-height: 1.55;
}
.examples { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 7em), 1fr)); gap: 6px; }
button, select {
  font: inherit;
  border: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
  border-radius: 8px;
  min-height: 44px;
  padding: .2em .45em;
}
button[aria-pressed=true] { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1); font-weight: 600; }
select { min-width: 3.6em; }
button:hover, select:hover { border-color: var(--vp-c-brand-1); }
:is(button, select, input):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.settings, label, .codes, .step { display: flex; flex-wrap: wrap; align-items: center; }
.settings { gap: .2em 1.2em; margin: .7em 0; }
label { min-height: 44px; gap: .45em; cursor: pointer; }
input { width: 1em; height: 1em; accent-color: var(--vp-c-brand-1); }
.codes { gap: .2em 1.5em; }
samp { font-family: var(--vp-font-family-mono); color: var(--vp-c-text-1); }
.sum-codes .range { margin: .4em 0 .6em; }
.sum-codes ol { margin: 0; padding: 0; list-style: none; }
.sum-codes li { background: var(--vp-c-bg-soft); border-radius: 8px; margin: .4em 0; padding: .45em .65em; }
.step { justify-content: space-between; gap: .1em .65em; font-size: .92em; }
dl { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); margin: .3em 0 0; }
dl > div { text-align: center; }
dl > div + div { border-inline-start: 1px solid var(--vp-c-divider); }
dt { font-size: .85em; color: var(--vp-c-text-2); }
dd { margin: 0; font-weight: 600; }
.sum-codes .outside { background: var(--vp-c-warning-soft); }
.step strong, dd.changed { color: var(--vp-c-warning-1); }
[role=status] { margin-top: .8em; }
</style>
