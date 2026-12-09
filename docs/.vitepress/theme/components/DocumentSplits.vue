<script setup>
import { computed, ref } from 'vue'
import { splitAt } from '../utils/document-splits.mjs'

const number = ref(2)
const result = computed(() => splitAt(number.value))
const presets = [2, 4, 15, 49]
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
:global(.dark) .split-desk {
  --ink: #b0e7d9;
  --pale: #173735;
  --strong: #91e3cd;
  --miss: #ffc5a7;
  --miss-bg: #422723;
}
.controls, .board { padding: 1em; }
.controls { background: var(--pale); color: var(--ink); border-radius: 11px 11px 0 0; }
.selection, .switches, .train, .identity {
  display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .4em;
}
.selection b { font: 650 1.65em/1.15 var(--vp-font-family-mono); }
input { width: 100%; margin: .3em 0; height: 40px; accent-color: var(--strong); cursor: pointer; }
button {
  flex: 1 0 auto; min-height: 44px; padding: .35em .65em; border: 1px solid var(--line);
  border-radius: 6px; font-size: .9em; font-weight: 600; color: var(--ink);
}
button:hover { border-color: currentColor; }
button[aria-pressed="true"] { background: var(--ink); color: var(--vp-c-bg); }
input:focus-visible, button:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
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
@container (max-width: 550px) {
  .checks, .switches { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); }
  .controls, .board { padding: .72em; }
  .check { padding: .5em; }
}
@container (max-width: 300px) {
  .selection { flex-direction: column; gap: .1em; }
  .controls, .board { padding: .53em; }
  button { padding: .25em; }
  .train { gap: .25em; font-size: .85em; }
}
</style>
