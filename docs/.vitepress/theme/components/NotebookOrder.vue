<script setup>
import { computed, ref } from 'vue'
import { cells, inspect, replay, runCell } from '../utils/notebook-order.mjs'

const state = ref(replay('ABC'))
const presets = ['ABC', 'ABBC', 'ACBC']
const order = computed(() => {
  const { recent, execution } = state.value
  return (execution > recent.length ? '… → ' : '') + (recent.join(' → ') || '未运行')
})
const marks = computed(() => {
  const n = state.value.appended
  if (n === null) return '尚未定义'
  if (n > 4) return '8、6 和 ' + n + ' 个 10'
  return '[8, 6' + ', 10'.repeat(n) + ']'
})
</script>

<template>
  <section class="cell-lab" aria-label="按不同顺序运行三个代码格">
    <div class="cell-controls" role="group" aria-label="从空内核重放">
      <strong>从头重放</strong>
      <button v-for="s in presets" :key="s" type="button" @click="state = replay(s)">{{ s }}</button>
      <button type="button" class="cell-reset" @click="state = replay('')">清空重来</button>
    </div>
    <div class="cell-trace"><span>执行顺序</span><strong>{{ order }}</strong></div>
    <div v-for="(cell, i) in cells" :key="cell.key" class="cell-row">
      <button type="button" :aria-label="'运行 ' + cell.key + '，' + cell.action" @click="state = runCell(state, cell.key)">
        <svg viewBox="0 0 10 12" width="10" height="12" aria-hidden="true"><path d="M1 1l8 5-8 5Z" fill="currentColor" /></svg>
        {{ cell.key }}
      </button>
      <div class="cell-body">
        <div class="cell-line">
          <span>{{ cell.action }}</span>
          <span class="cell-count" :aria-label="state.counts[i] ? '最后运行编号 ' + state.counts[i] : '未运行'">[{{ state.counts[i] ?? ' ' }}]</span>
        </div>
        <code>{{ cell.source }}</code>
        <div v-if="state.display[i]" :class="['cell-output', { 'cell-error': state.display[i] === 'NameError' }]">
          输出 <b>{{ state.display[i] }}</b>
        </div>
      </div>
    </div>
    <div class="cell-status" role="status" aria-atomic="true">
      <div><span>内核里的 marks</span> <b>{{ marks }}</b></div>
      <div>{{ inspect(state) }}</div>
      <span class="visually-hidden">最近一次操作后，执行顺序为 {{ order }}。</span>
    </div>
  </section>
</template>

<style scoped>
.cell-lab {
  container-type: inline-size;
  --edge: var(--vp-c-divider);
  margin: 24px 0;
  border: 1px solid var(--edge);
  border-radius: 12px;
  background: var(--vp-c-bg);
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.cell-controls, .cell-trace, .cell-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
}
.cell-controls, .cell-trace, .cell-status, .cell-row { padding: 14px clamp(10px, 4cqi, 22px); }
.cell-lab button {
  min-height: 44px;
  padding: .3em .64em;
  color: var(--vp-c-brand-1);
  border: 1px solid var(--edge);
  border-radius: 7px;
  font: inherit;
  font-size: max(15px, .92em);
  font-weight: 600;
  line-height: 1.4;
}
.cell-lab button:is(:hover, :focus-visible) { background: var(--vp-c-brand-soft); border-color: currentColor; }
.cell-lab button:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
.cell-controls strong { margin-right: 4px; }
.cell-controls .cell-reset { margin-left: auto; color: var(--vp-c-text-2); }
.cell-trace { padding-block: 9px; background: var(--vp-c-bg-soft); font-size: .9em; }
.cell-trace span, .cell-count, .cell-status span { color: var(--vp-c-text-2); }
.cell-row {
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr);
  align-items: start;
  gap: 12px;
  border-top: 1px solid var(--edge);
}
.cell-row button { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-width: 54px; }
.cell-line { justify-content: space-between; font-size: .92em; }
.cell-count { white-space: pre; font-variant-numeric: tabular-nums; }
.cell-body code {
  display: block;
  background: none;
  padding: 3px 0;
  font-size: max(14px, .84em);
  line-height: 1.55;
  color: var(--vp-c-text-1);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.cell-output { font-size: .92em; color: var(--vp-c-text-2); }
.cell-output b { margin-left: 4px; font-size: 1.25em; color: var(--vp-c-brand-1); font-variant-numeric: tabular-nums; }
.cell-error b { color: var(--vp-c-danger-1); }
.cell-status { background: var(--vp-c-bg-soft); border-top: 1px solid var(--edge); border-radius: 0 0 12px 12px; font-size: .94em; }
.cell-status b { font-variant-numeric: tabular-nums; }
.cell-status > div + div { margin-top: 6px; }
.visually-hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@container (max-width: 515px) {
  .cell-controls { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
  .cell-controls strong, .cell-controls .cell-reset { grid-column: 1 / -1; }
  .cell-controls button { padding-inline: 2px; }
  .cell-controls .cell-reset { margin-left: 0; }
  .cell-row { gap: 8px; }
}
</style>
