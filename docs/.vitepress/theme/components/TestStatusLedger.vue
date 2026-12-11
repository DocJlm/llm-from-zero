<script setup>
import { computed, ref } from 'vue'
import report from '../../../../labs/165-repair-submissions/score-view.json'

const options = {
  archive: ['存档 · 收集时中断', '十个名字都没有各自的运行状态。一次导入错误中断了收集，评分表将这十个名字逐一记在失败栏。'],
  MISSING: ['构造 · 首项缺失', '第一项没有记录。评分器查不到这个名字，给它记一次失败。其余九项通过。'],
  SKIPPED: ['构造 · 首项跳过', '第一项有记录，状态为 SKIPPED。评分时它既没进成功栏，也没进失败栏。'],
  all_skipped: ['构造 · 全部跳过', '十项都被跳过，没有一项显式通过。这个版本的计分函数在分母为零时直接返回 1。'],
  FAILED: ['构造 · 首项失败', '第一项有明确的 FAILED 记录。它和没有记录时得到的总分相同，查错时需要的证据不同。'],
  ERROR: ['构造 · 首项报错', '第一项有 ERROR 记录。它被计作失败。定位原因还要看这次报错的上下文。'],
  XFAIL: ['构造 · 首项预期失败', '第一项是 XFAIL，表示这次失败在预期之中。这个版本把它计入成功，日志中明确写通过的仍只有九项。'],
  PASSED: ['构造 · 全部通过', '十个名字都能找到 PASSED 记录，十项都被计入成功。']
}
const words = { MISSING: '缺', SKIPPED: '跳', FAILED: '败', ERROR: '错', XFAIL: '预', PASSED: '过' }
const selected = ref('archive')
const row = computed(() => report.cases.find(r => r.state === selected.value))
const cells = computed(() => {
  const key = selected.value
  const first = key === 'archive' ? 'MISSING' : key === 'all_skipped' ? 'SKIPPED' : key
  const rest = ['archive', 'all_skipped'].includes(key) ? first : 'PASSED'
  return Array.from({ length: 10 }, (_, i) => {
    const log = i === 0 ? first : rest
    const grade = log === 'SKIPPED' ? '除' : (log === 'PASSED' || log === 'XFAIL') ? '过' : '败'
    return { log: words[log], grade }
  })
})
</script>

<template>
  <section class="status-ledger" aria-label="十个测试名怎样计分">
    <label>
      <span>选择一份记录</span>
      <select v-model="selected">
        <option v-for="r in report.cases" :key="r.state" :value="r.state">{{ options[r.state][0] }}</option>
      </select>
    </label>
    <div class="display" aria-live="polite" aria-atomic="true" :data-case="selected">
      <div class="intro">{{ row.source === 'historical' ? '四份提交的相同现象' : '构造对照' }} · 有记录的测试名 {{ row.logged }} / 10</div>
      <div class="ledger">
        <div v-for="(cell, index) in cells" :key="index" class="cell">
          <small>{{ index + 1 }}</small>
          <span class="log" :data-mark="cell.log">{{ cell.log }}</span>
          <b class="grade" :data-mark="cell.grade">{{ cell.grade }}</b>
        </div>
      </div>
      <div class="legend">每列一个测试名，上行读日志，下行看计分。<br>
        过为通过，败为失败，缺为无记录，跳为跳过，错为报错，预为预期失败，除为不计入分母。
      </div>
      <div class="summary">
        <div>计入成功 <b data-count="passed">{{ row.passed }}</b></div>
        <div>计入失败 <b data-count="failed">{{ row.failed }}</b></div>
        <div>排除 <b data-count="omitted">{{ row.omitted }}</b></div>
      </div>
      <div class="decision">
        <strong v-if="row.denominator">{{ row.passed }} / {{ row.denominator }}</strong>
        <strong v-else>分母为 0，返回 1</strong>
        <span>报告判定为{{ row.resolved ? '已解决' : '未解决' }}</span>
      </div>
      <div class="note">{{ options[selected][1] }}</div>
    </div>
  </section>
</template>

<style scoped>
.status-ledger {
  container-type: inline-size;
  margin: 1.3em 0;
  border-block: 1px solid var(--vp-c-divider);
  padding: 1em 0;
  line-height: 1.6;
  font-size: var(--ev-doc-font-size, 16px);
  font-variant-numeric: tabular-nums;
}
label, .summary, .decision { display: flex; flex-wrap: wrap; align-items: center; gap: .3em 1em; }
label { justify-content: space-between; }
select {
  font: inherit; color: var(--vp-c-text-1); appearance: auto;
  padding: .32em .55em; border: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg); border-radius: .32em;
  min-width: 0; max-width: 100%;
}
select:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: .15em; }
.intro { margin: 1em 0 .45em; }
.ledger { display: grid; grid-template-columns: repeat(10, minmax(0, 1fr)); gap: .3em; text-align: center; }
.cell { display: grid; gap: .22em; }
small, .legend { color: var(--vp-c-text-2); font-size: .88em; }
.log, .grade { padding: .22em 0; border-radius: .24em; }
.log { border: 1px solid var(--vp-c-divider); }
.log[data-mark="缺"] { border-style: dashed; }
.grade { background: var(--vp-c-default-soft); }
.grade[data-mark="过"] { color: var(--vp-c-green-1); background: var(--vp-c-green-soft); }
.grade[data-mark="败"] { color: var(--vp-c-red-1); background: var(--vp-c-red-soft); }
.legend { margin: .8em 0; }
.summary { justify-content: space-between; gap: .2em .6em; padding-block: .7em; border-top: 1px solid var(--vp-c-divider); }
.decision { justify-content: space-between; background: var(--vp-c-bg-soft); padding: .55em .7em; }
.note { margin-top: .7em; }
@container (max-width: 25em) {
  .ledger { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: .5em .36em; }
  select { width: 100%; }
  .summary { justify-content: start; }
}
</style>
