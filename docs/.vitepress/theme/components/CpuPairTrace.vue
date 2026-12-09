<script setup>
import { computed, ref } from 'vue'
import trace from '../data/cpu-pair.json'

const step = ref(2), rank = ref(0), source = ref('restored')
const boundary = computed(() => trace.records.find(item => item.step === step.value))
const sample = computed(() => boundary.value.samples[rank.value])
const trial = computed(() => sample.value[source.value])
const baseline = computed(() => step.value === 2
  ? trace.history[2].window_starts_by_rank[rank.value] : sample.value.restored)
const same = computed(() => JSON.stringify(baseline.value) === JSON.stringify(trial.value))
const sameFile = computed(() => boundary.value.continuous_sha256 === boundary.value.other_sha256)
const checks = computed(() => Object.values(boundary.value.equal))
function reset() {
  step.value = 2
  rank.value = 0
  source.value = 'restored'
}
</script>

<template>
  <section class="pair-trace" aria-label="恢复后的抽样窗口">
    <header><strong>下一批从哪里开始？</strong><button type="button" @click="reset">复位</button></header>
    <div class="selectors">
      <label>保存位置
        <select v-model.number="step">
          <option v-for="record in trace.records" :key="record.step" :value="record.step">第 {{ record.step }} 步后</option>
        </select>
      </label>
      <label>进程
        <select v-model.number="rank"><option :value="0">rank 0</option><option :value="1">rank 1</option></select>
      </label>
      <label>怎样继续抽样
        <select v-model="source">
          <option value="restored">读回抽样器状态</option>
          <option value="reset">重设为起始种子</option>
        </select>
      </label>
    </div>
    <div aria-live="polite" aria-atomic="true" class="match" :class="{ miss: !same }">
      <div class="line">
        <span>窗口起点</span><span>第一微批</span><span>第二微批</span>
      </div>
      <div class="line">
        <strong>{{ step === 2 ? '第 3 步实录' : '末尾试抽' }}</strong>
        <span v-for="(pair, i) in baseline" :key="i">{{ pair.join(' · ') }}</span>
      </div>
      <div class="line selected">
        <strong>{{ source === 'reset' ? '重设种子' : '读回状态' }}</strong>
        <span v-for="(pair, i) in trial" :key="i">{{ pair.join(' · ') }}</span>
      </div>
      <div class="verdict">
        <strong>{{ same ? '两批起点都对得上' : '回到了第 1 步的起点' }}</strong>
        <div>{{ step === 2 ? '对照的是连续训练第 3 步实际读到的窗口。' : '第 4 步后只抽样，未执行第 5 步更新。' }}</div>
      </div>
    </div>
    <div class="note">每格的两个数分别是两个窗口的起点，从 0 数起。切换选项只查看保存的数据。</div>
    <details>
      <summary>第 {{ step }} 步的两份原检查点</summary>
      <div class="audit">
        <strong>文件摘要{{ sameFile ? '相同' : '不同' }}，状态 {{ checks.filter(Boolean).length }} / {{ checks.length }} 项相同</strong>
        <span>连续训练</span><code>{{ boundary.continuous_sha256 }}</code>
        <span>{{ step === 2 ? '中断前' : '恢复后' }}</span><code>{{ boundary.other_sha256 }}</code>
        <span>这里始终比较两份真实文件。重设种子只做试抽，没有另存模型。</span>
      </div>
    </details>
  </section>
</template>

<style scoped>
.pair-trace { --edge:var(--vp-c-divider); --ink:var(--vp-c-brand-1); container-type:inline-size; margin:1.5rem 0; border:1px solid var(--edge); border-top:3px solid var(--ink); border-radius:7px; padding:clamp(12px,3vw,22px); background:var(--vp-c-bg); font-size:15px; line-height:1.65; }
header, .selectors { display:flex; gap:12px; align-items:center; justify-content:space-between; }
header strong { font-size:18px; }
button, select { min-height:44px; padding:6px 12px; border:1px solid var(--edge); border-radius:5px; cursor:pointer; color:var(--ink); background:var(--vp-c-bg); font:inherit; }
button { white-space:nowrap; }
select { display:block; width:100%; margin-top:5px; appearance:auto; color:var(--vp-c-text-1); }
button:focus-visible, select:focus-visible, summary:focus-visible { outline:3px solid var(--ink); outline-offset:2px; }
.selectors { display:grid; grid-template-columns:1fr 1fr 1.45fr; margin:18px 0; }
label { min-width:0; font-weight:600; }
.line { display:grid; grid-template-columns:1fr 1fr 1fr; gap:2px; text-align:center; align-items:center; min-height:48px; border-bottom:1px solid var(--edge); font-variant-numeric:tabular-nums; }
.line:first-child, .note { color:var(--vp-c-text-2); font-size:.92em; }
.selected { font-weight:700; color:var(--ink); }
.verdict { margin-top:12px; background:var(--vp-c-brand-soft); padding:13px; border-left:3px solid var(--ink); }
.verdict strong { color:var(--ink); }
.miss { --ink:var(--vp-c-warning-1); }
.miss .verdict { background:var(--vp-c-warning-soft); }
.note { margin:12px 0; }
details { padding:0; margin:0; border:0; }
summary { cursor:pointer; padding:10px 0; font-weight:600; color:var(--vp-c-brand-1); }
.audit { display:grid; gap:7px; font-size:14px; }
.audit code { overflow-wrap:anywhere; white-space:normal; }
@container (max-width:490px) {
  .selectors { grid-template-columns:1fr 1fr; }
  label:last-child { grid-column:span 2; }
  .line { font-size:clamp(13px,4cqw,15px); grid-template-columns:1fr 1.17fr 1.17fr; }
  select { padding:6px 4px; }
}
</style>
