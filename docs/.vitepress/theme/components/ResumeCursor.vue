<script setup>
import { computed, ref } from 'vue'
import { resumeTrace, targets } from '../utils/resume-cursor.mjs'

const reset = ref(false)
const skip = ref(false)
const reference = resumeTrace(false, false).rows
const run = computed(() => resumeTrace(reset.value, skip.value))
const message = computed(() => {
  if (reset.value && skip.value) return '第 2 步的权重和动量都相同，但读了另一批。第 3 步的权重分开了。'
  if (reset.value) return '编号没变。第 2 步的梯度为零，清空动量后权重就停在 2。'
  if (skip.value) return '跳过了 2、3 号。第 2 步的梯度变成 −2，权重升到 4。'
  return '从 2 号接着读。两步的样本、动量和权重都与连续计算一致。'
})
</script>

<template>
  <section class="resume-cursor" aria-label="两步恢复对照">
    <div class="line"><strong>第 1 步保存后</strong><span>权重 2 · 动量 −4</span></div>
    <div class="choices" role="group" aria-label="模拟恢复时的错误">
      <label :class="{ chosen: reset }"><input type="checkbox" v-model="reset" />清空动量</label>
      <label :class="{ chosen: skip }"><input type="checkbox" v-model="skip" />从预取末尾读</label>
    </div>
    <div class="strip" aria-label="八条数据按编号排列">
      <div v-for="(y, i) in targets" :key="i" class="record"
           :class="{ used: i < 2, missed: i >= 2 && i < run.start.cursor,
                     first: run.rows[0].ids.includes(i), second: run.rows[1].ids.includes(i) }">
        <span>{{ i }} 号</span><b>{{ y }}</b>
      </div>
    </div>
    <div class="caption">
      <span>上排是编号，下排是目标值。</span>
      <span>从 <b>{{ run.start.cursor }}</b> 号读，带入动量 <b>{{ run.start.momentum }}</b>。</span>
    </div>
    <div class="steps">
      <div v-for="(row, i) in run.rows" :key="i" class="step" :class="i ? 'second' : 'first'">
        <div class="line">
          <strong>第 {{ row.step }} 步</strong><span class="pair">{{ row.ids.join('、') }} 号</span>
        </div>
        <dl>
          <dt>目标均值</dt><dd>{{ row.mean }}</dd>
          <dt>梯度</dt><dd>{{ row.gradient }}</dd>
          <dt>更新后动量</dt><dd>{{ row.momentum }}</dd>
          <dt>下次从哪读</dt><dd>{{ row.cursor === targets.length ? '已读完' : row.cursor + ' 号' }}</dd>
        </dl>
        <div class="compare" :class="{ changed: row.weight !== reference[i].weight }">
          <span>本次权重 <b>{{ row.weight }}</b></span>
          <span>连续计算 <b>{{ reference[i].weight }}</b></span>
        </div>
      </div>
    </div>
    <div role="status" aria-atomic="true">{{ message }}</div>
  </section>
</template>

<style scoped>
.resume-cursor {
  --a: #115a9f; --b: #096758; --warn: #993a14;
  --wash: #eef4fb; --mint: #e0f4ee; --alert: #ffefe7;
  container-type: inline-size;
  margin: 1.4em 0;
  padding: 16px 0 12px;
  border-block: 2px solid var(--vp-c-text-1);
  color: var(--vp-c-text-1);
  font-size: 16px;
  line-height: 1.55;
  font-variant-numeric: tabular-nums;
}
.dark .resume-cursor {
  --a: #a6d4ff; --b: #81ebce; --warn: #ffb593;
  --wash: #18314b; --mint: #123e34; --alert: #48281c;
}
.line, .caption { display: flex; flex-wrap: wrap; gap: 3px 12px; justify-content: space-between; align-items: baseline; }
.line span, .caption { font-size: 14px; color: var(--vp-c-text-2); }
.choices, .steps { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 12px; }
.choices { margin-block: 14px 18px; }
.choices label {
  display: flex; align-items: center; justify-content: center; gap: 6px;
  min-height: 46px; border-radius: 5px; border: 1px solid var(--vp-c-divider);
  cursor: pointer; font-size: 15px;
}
.choices label.chosen { color: var(--warn); background: var(--alert); border-color: currentColor; }
.choices input { appearance: auto; width: 16px; height: 16px; margin: 0; accent-color: var(--warn); }
.choices label:focus-within { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.strip { display: grid; grid-template-columns: repeat(8,minmax(0,1fr)); gap: 2px; }
.record { text-align: center; padding: 5px 0; color: var(--vp-c-text-2); background: var(--vp-c-bg-soft); }
.record span { display: block; font-size: 12px; }
.record b { font-family: var(--vp-font-family-mono); }
.record.used { text-decoration: line-through; }
.record.missed { background: var(--alert); color: var(--warn); border-bottom: 3px dashed currentColor; }
.first { --tone: var(--a); --fill: var(--wash); }
.second { --tone: var(--b); --fill: var(--mint); }
.record.first, .record.second { color: var(--tone); background: var(--fill); border-bottom: 3px solid currentColor; }
.caption { margin: 8px 0 16px; }
.step { border-top: 3px solid var(--tone); padding-top: 8px; }
.step .line, .step .pair { color: var(--tone); font-weight: 650; }
.step dl { display: grid; grid-template-columns: 1fr auto; margin: 10px 0; font-size: 14px; gap: 4px; }
.step dt, .step dd { margin: 0; padding: 0; font-weight: 400; }
.step dd { text-align: right; font-weight: 650; }
.compare { background: var(--fill); color: var(--tone); padding: 8px 12px; font-size: 14px; }
.compare.changed { color: var(--warn); background: var(--alert); }
.compare span { display: flex; align-items: baseline; justify-content: space-between; }
.compare span:first-child b { font-size: 22px; }
[role=status] { margin-top: 14px; font-size: 15px; }
@container (max-width: 370px) {
  .choices { gap: 8px; }
  .choices label { font-size: 14px; }
  .steps { gap: 10px; }
  .step .line { font-size: 15px; gap: 4px; }
  .step .pair { font-size: 13px; }
  .step dl { font-size: 13px; }
  .compare { padding: 6px; }
}
</style>
