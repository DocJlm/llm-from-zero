<script setup>
import { computed, ref } from 'vue'
import { oneVotes, splitAt } from '../utils/document-splits.mjs'

const number = ref(2)
const tie = ref(0)
const result = computed(() => splitAt(number.value, tie.value))
const ones = computed(() => oneVotes(result.value.train))
const presets = [2, 4, 15, 18, 21, 49]
const explanation = computed(() => {
  const { shared, checks, fallback } = result.value
  if (shared.length === checks.length) return '四段都能查表，平票规则用不上。'
  if (ones.value !== 2) return `票数不同，回退按多数猜 ${fallback}。`
  const ids = checks.filter(row => !row.lookup).map(row => row.id)
  return `训练票数相同，${ids.join('、')} 按平票规则猜 ${fallback}。`
})
</script>

<template>
  <section class="split-desk" aria-label="从八段中选择四段训练">
    <div class="controls">
      <div class="selection">
        <label for="split-number">第 <b>{{ number }}</b> 种 / 70</label>
        <span>验证答对 <b>{{ result.correct }}</b> / 4</span>
      </div>
      <input id="split-number" v-model.number="number" type="range" min="1" max="70" step="1"
        :aria-valuetext="'第 ' + number + ' 种，共 70 种'" />
      <div class="switches" role="group" aria-label="跳到指定分法">
        <button v-for="n in presets" :key="n" type="button"
          :aria-pressed="number === n" @click="number = n">第 {{ n }} 种</button>
      </div>
    </div>

    <div class="board">
      <div class="train">
        <strong>训练</strong>
        <span v-for="id in result.train" :key="id">{{ id }}</span>
      </div>
      <div class="vote-line">
        <div class="votes">
          <span>标签 0 <b>{{ 4 - ones }}</b> 票</span>
          <span>标签 1 <b>{{ ones }}</b> 票</span>
        </div>
        <div class="tie" role="group" aria-label="训练票数相同时的回退规则">
          <label v-for="value in [0, 1]" :key="value">
            <input v-model="tie" type="radio" name="split-tie" :value="value" />
            平票猜 {{ value }}
          </label>
        </div>
      </div>
      <div class="rule">共有文档 {{ result.shared.join('、') || '无' }} · 未见时猜 {{ result.fallback }}</div>
      <div class="checks">
        <div v-for="row in result.checks" :key="row.id" class="check" :class="{miss:!row.correct}">
          <div class="identity"><b>{{ row.id }}</b><span>{{ row.lookup ? '查表' : '回退' }}</span></div>
          <div>预测 {{ row.guess }}</div>
          <div>实际 {{ row.truth }}</div>
          <strong>{{ row.correct ? '✓ 答对' : '× 答错' }}</strong>
        </div>
      </div>
      <div role="status" aria-atomic="true">
        第 {{ number }} 种，查表 {{ result.shared.length }} 段，回退 {{ 4 - result.shared.length }} 段。共答对 {{ result.correct }} 段。
        <span>{{ explanation }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.split-desk {
  --ink: #164f4c;
  --pale: #e1f3ed;
  --strong: #0c655d;
  --miss: #95371f;
  --miss-bg: #fff0e6;
  --line: color-mix(in srgb, var(--ink) 27%, transparent);
  margin: 1.5rem 0;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--vp-c-bg);
  line-height: 1.55;
  font-variant-numeric: tabular-nums;
  container-type: inline-size;
}
.dark .split-desk {
  --ink: #b0e7d9;
  --pale: #173735;
  --strong: #91e3cd;
  --miss: #ffc5a7;
  --miss-bg: #422723;
}
.controls, .board { padding: 1em; }
.controls { background: var(--pale); color: var(--ink); border-radius: 11px 11px 0 0; }
.selection, .train, .identity {
  display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .4em;
}
.selection b { font: 650 1.65em/1.15 var(--vp-font-family-mono); }
input { accent-color: var(--strong); cursor: pointer; }
input[type=range] { width: 100%; margin: .3em 0; height: 40px; }
.vote-line, .votes, .tie, .tie label { display: flex; align-items: center; }
.vote-line { flex-wrap: wrap; justify-content: space-between; margin-top: .65em; gap: .4em; }
.votes { gap: 1em; font-size: .9em; }
.votes b { font: 650 1.2em/1.2 var(--vp-font-family-mono); color: var(--ink); }
.tie { gap: .4em; }
.tie label {
  justify-content: center; gap: .35em; min-height: 44px; padding: .3em .6em;
  border: 1px solid var(--line); border-radius: 6px; font-size: .9em; cursor: pointer;
}
.tie label:has(:checked) { color: var(--ink); background: var(--pale); border-color: var(--ink); }
.tie input { appearance: auto; width: 1em; height: 1em; margin: 0; }
.tie label:focus-within { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.switches { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: .4em; }
button {
  flex: 1 0 auto; min-height: 44px; padding: .35em .65em; border: 1px solid var(--line);
  border-radius: 6px; font-size: .9em; font-weight: 600; color: var(--ink);
}
button:hover { border-color: currentColor; }
button[aria-pressed="true"] { background: var(--ink); color: var(--vp-c-bg); }
input[type=range]:focus-visible, button:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.train { justify-content: flex-start; align-items: center; }
.train span { background: var(--vp-c-bg-soft); padding: .25em .45em; border-radius: 4px; font: 600 1em var(--vp-font-family-mono); }
.rule { margin: .65em 0 .9em; color: var(--vp-c-text-2); font-size: .9em; }
.checks { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: .5em; }
.check { padding: .65em; color: var(--ink); background: var(--pale); border-top: 3px solid; font-size: .9em; }
.miss { color: var(--miss); background: var(--miss-bg); }
.identity { align-items: center; padding-bottom: .45em; margin-bottom: .4em; border-bottom: 1px dashed currentColor; }
.identity b { font: 700 1.23em var(--vp-font-family-mono); }
.identity span { font-size: .9em; }
.check strong { display: block; margin-top: .6em; }
[role=status] { padding-top: .85em; font-size: .9em; }
/* The reader can enlarge the text without changing the viewport width. */
@container (max-width: 34em) {
  .checks { grid-template-columns: repeat(2,minmax(0,1fr)); }
  .switches { grid-template-columns: repeat(3,minmax(0,1fr)); }
  .tie { width: 100%; }
  .tie label { flex: 1; }
  .controls, .board { padding: .72em; }
  .check { padding: .5em; }
}
@container (max-width: 19em) {
  .selection { flex-direction: column; gap: .1em; }
  .switches { grid-template-columns: repeat(2,minmax(0,1fr)); }
  .tie label { padding-inline: .15em; }
  .controls, .board { padding: .53em; }
  button { padding: .25em; }
  .train { gap: .25em; font-size: .85em; }
}
@container (max-width: 11em) {
  .checks, .switches { grid-template-columns: 1fr; }
  .tie, .votes { flex-wrap: wrap; }
  .tie label { flex-basis: 100%; }
}
</style>
