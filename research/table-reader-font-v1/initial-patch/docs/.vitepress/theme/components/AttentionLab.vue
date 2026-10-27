<script setup>
import { computed, ref } from 'vue'
import { attentionExample } from '../utils/attention.mjs'

const mode = ref('causal')
const changed = ref(false)
const query = ref(1)
const run = computed(() => attentionExample(mode.value, changed.value))
const baseline = computed(() => attentionExample(mode.value, false))
const difference = computed(() => run.value.output[query.value].map((n, d) => n - baseline.value.output[query.value][d]))
const changedOutput = computed(() => difference.value.some(n => Math.abs(n) > 1e-10))
const vector = row => `[${row.map(n => n.toFixed(6)).join(', ')}]`
const explanations = {
  causal: '先挡住未来分数，再归一化。第 0、1 行不能读取第 2 行。',
  unmasked: '每个位置都能读取整段输入。用它预测下一 token，会提前看到未来内容。',
  leak: '先把下一行加到当前行，再使用因果掩码。未来内容已经混入第 1 行，掩码无法抹掉它。'
}
</script>

<template>
  <section class="attention-lab" aria-label="因果注意力交互实验">
    <h3>改一下未来，前面会跟着变吗？</h3>
    <p class="intro">使用本章的三个向量和固定投影，现场计算分数、权重与输出。选择第 1 行，先改动输入，再切换计算方式。</p>
    <div class="controls">
      <label>计算方式
        <select v-model="mode" aria-label="注意力计算方式">
          <option value="causal">正确的因果掩码</option>
          <option value="unmasked">去掉掩码</option>
          <option value="leak">提前混入未来，再加掩码</option>
        </select>
      </label>
      <label>观察哪一行
        <select v-model.number="query" aria-label="观察查询行">
          <option :value="0">第 0 行</option>
          <option :value="1">第 1 行</option>
          <option :value="2">第 2 行</option>
        </select>
      </label>
    </div>
    <label class="change-input"><input v-model="changed" type="checkbox">把原始第 2 行从 [1, 1] 改成 [10, −5]</label>
    <p>{{ explanations[mode] }}</p>
    <div class="readout" aria-live="polite" aria-atomic="true">
      <p><strong>第 {{ query }} 行输出</strong><br><code>{{ vector(run.output[query]) }}</code></p>
      <p>改动前：<code>{{ vector(baseline.output[query]) }}</code></p>
      <p>{{ !changed ? '尚未改动输入。' : changedOutput ? '这一行的输出随改动而变化。' : '这一行的输出保持不变。' }}</p>
    </div>
    <table>
      <caption>第 {{ query }} 行如何读取三个位置（数值显示到小数点后三位）</caption>
      <thead><tr><th scope="col">读取位置</th><th scope="col">缩放分数</th><th scope="col">权重</th></tr></thead>
      <tbody>
        <tr v-for="j in [0, 1, 2]" :key="j" :class="{ blocked: !run.allowed[query][j] }">
          <th scope="row">位置 {{ j }}</th>
          <td>{{ run.allowed[query][j] ? run.scores[query][j].toFixed(3) : '被挡住' }}</td>
          <td class="weight"><span :style="{ width: `${run.weights[query][j] * 100}%` }" aria-hidden="true"></span><b>{{ (run.weights[query][j] * 100).toFixed(3) }}%</b></td>
        </tr>
      </tbody>
    </table>
    <details>
      <summary>查看实际进入 Attention 的表示</summary>
      <p>Q = K = X；V 的两个分量分别乘 2、4。出现很小的权重时，表中可能四舍五入为 0%，不代表它一定被掩码挡住。</p>
      <ul><li v-for="(row, i) in run.x" :key="i">位置 {{ i }}：X = {{ JSON.stringify(row) }}，V = {{ JSON.stringify(run.values[i]) }}</li></ul>
    </details>
    <p class="footnote">这是单层向量运算，没有训练模型。因果模式的最后一行允许读取当前输入，所以改动第 2 行可以改变第 2 行输出。</p>
  </section>
</template>

<style scoped>
.attention-lab { margin: 28px 0; padding: 22px; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg-soft); }
.attention-lab h3 { margin-top: 0; }
.attention-lab p { margin: 12px 0; }
.intro, .footnote { color: var(--vp-c-text-2); font-size: 14px; }
.controls { display: flex; flex-wrap: wrap; gap: 16px; }
.controls label { display: grid; gap: 6px; font-size: 14px; flex: 1 1 180px; }
select { width: 100%; min-width: 0; padding: 8px; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; }
.change-input { display: flex; gap: 9px; align-items: flex-start; margin: 18px 0 8px; font-size: 14px; }
input { margin-top: 5px; flex-shrink: 0; }
:is(input, select, summary):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 4px; }
.readout { padding: 4px 14px; border-left: 3px solid var(--vp-c-brand-1); background: var(--vp-c-bg); }
.readout code { white-space: normal; overflow-wrap: anywhere; }
table { display: table; width: 100%; font-size: calc(var(--ev-table-unit) * 13); table-layout: fixed; }
caption { text-align: left; color: var(--vp-c-text-2); margin: 12px 0 8px; font-size: calc(var(--ev-table-unit) * 12); }
th, td { padding: 8px 5px; text-align: left; }
.weight { position: relative; }
.weight span { position: absolute; top: 0; bottom: 0; left: 0; background: var(--vp-c-brand-soft); }
.weight b { position: relative; font-variant-numeric: tabular-nums; font-weight: 500; }
.blocked { color: var(--vp-c-text-2); }
details { font-size: 14px; }
summary { cursor: pointer; }
@media (max-width: 520px) { .attention-lab { padding: 15px; } .readout { padding: 4px 10px; } }
</style>
