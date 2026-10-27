<script setup>
import { computed, ref } from 'vue'

const scenario = ref('current')
const step = ref(0)
const labels = ['用户提问', '模型请求工具', '应用检查并执行', '工具返回结果', '组织回答']
const cases = {
  current: {
    label: '可以读取本期手册',
    execution: '当前用户可以读取课程手册；查询程序执行检索。',
    result: '成功｜handbook-v2｜本期手册 v2\n本期练习讲评安排在周五19:30。',
    answer: '根据本期手册 v2，练习讲评在周五 19:30。',
    note: '答案里的时间可以在这次返回的段落中找到。'
  },
  old: {
    label: '只能查到旧手册',
    execution: '当前用户可以读取课程手册；查询程序只找到旧版。',
    result: '成功｜handbook-v1｜上期手册 v1\n上期练习讲评安排在周四19:00。',
    answer: '我只查到上期手册中的周四 19:00，不能据此确认本期时间。',
    note: '查询成功不代表资料能回答当前问题；版本信息必须保留。'
  },
  denied: {
    label: '当前用户没有读取权限',
    execution: '应用检查身份后拒绝读取；没有执行手册内容查询。',
    result: '失败｜没有读取权限\n未返回任何手册正文。',
    answer: '当前无法读取课程手册，请提供可访问的本期安排。',
    note: '无法读取和资料不存在是不同的状态。'
  },
  missing: {
    label: '可以读取，但没有相关内容',
    execution: '当前用户可以读取课程手册；查询程序执行检索。',
    result: '成功｜0 条匹配\n这次查询没有找到相关段落。',
    answer: '这次查询没有找到讲评安排，现有结果不足以确定时间。',
    note: '0 条匹配不能证明全部资料中都没有答案，也可能是查询词或检索范围的问题。'
  }
}
const current = computed(() => cases[scenario.value])
const content = computed(() => [
  '请查课程手册，本期讲评什么时候开始？',
  '调用编号：lookup-01\n工具：查课程手册\n查询词：本期 讲评 时间',
  current.value.execution,
  current.value.result,
  current.value.answer
][step.value])
const roles = ['界面把问题交给应用', '这里只生成请求，还没有读取资料', '访问条件由应用检查', '结果与 lookup-01 对应', '根据现有证据表达答案']
function changeScenario() { step.value = 0 }
</script>

<template>
  <section class="request-walkthrough" aria-label="一次查询请求的过程演示">
    <p class="demo-label">教学预设 · 本页不调用模型或外部工具</p>
    <label for="request-scenario">改变资料条件</label>
    <select id="request-scenario" v-model="scenario" @change="changeScenario">
      <option v-for="(item, key) in cases" :key="key" :value="key">{{ item.label }}</option>
    </select>
    <ol class="steps" aria-label="请求的五个步骤">
      <li v-for="(label, i) in labels" :key="label">
        <button type="button" :aria-current="step === i ? 'step' : undefined" @click="step = i">
          <span class="step-number">{{ i + 1 }}</span>{{ label }}
        </button>
      </li>
    </ol>
    <div class="step-content" aria-live="polite" aria-atomic="true">
      <p class="role">{{ roles[step] }}</p>
      <p class="trace">{{ content }}</p>
      <p v-if="step === 4" class="explanation">{{ current.note }}</p>
    </div>
    <div class="controls">
      <button type="button" :disabled="step === 0" @click="step--">上一步</button>
      <span>{{ step + 1 }} / 5</span>
      <button type="button" :disabled="step === 4" @click="step++">下一步</button>
    </div>
    <p class="demo-note">流程与回答均为人工编写的示例，不是模型运行记录。真实系统可能循环多轮，也可能直接由程序查询。</p>
  </section>
</template>

<style scoped>
.request-walkthrough { margin: 24px 0; border: 1px solid var(--vp-c-divider); border-radius: 14px; padding: 22px; background: var(--vp-c-bg-soft); }
.request-walkthrough .demo-label { margin: 0 0 14px; font-size: 12px; color: var(--vp-c-text-2); }
label { display: block; font-size: 14px; font-weight: 600; margin-bottom: 8px; }
select { max-width: 100%; width: 100%; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: 7px; padding: 10px 12px; font: inherit; font-size: 14px; }
.steps { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 7px; list-style: none; padding: 0; margin: 18px 0; }
.steps li { margin: 0; min-width: 0; }
.steps button { display: flex; width: 100%; height: 100%; flex-direction: column; align-items: center; gap: 7px; padding: 10px 5px; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg); font-size: 12px; line-height: 1.6; }
.steps button[aria-current='step'] { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); font-weight: 600; }
.step-number { display: inline-grid; place-items: center; border-radius: 50%; width: 22px; height: 22px; border: 1px solid currentColor; flex-shrink: 0; }
.step-content { min-height: 180px; background: var(--vp-c-bg); border-radius: 9px; padding: 16px; }
.step-content .role { font-size: 13px; color: var(--vp-c-text-2); margin: 0 0 12px; }
.step-content .trace { white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; font-size: 15px; line-height: 1.8; }
.step-content .explanation { margin: 12px 0 0; font-size: 13px; color: var(--vp-c-text-2); }
.controls { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: 16px; font-size: 13px; }
.controls button { padding: 7px 15px; border: 1px solid var(--vp-c-divider); border-radius: 7px; background: var(--vp-c-bg); }
button { cursor: pointer; color: inherit; }
button:disabled { opacity: .45; cursor: default; }
button:focus-visible, select:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
.request-walkthrough .demo-note { margin: 14px 0 0; font-size: 12px; color: var(--vp-c-text-2); line-height: 1.8; }
@media (max-width: 540px) {
  .request-walkthrough { padding: 15px; }
  .steps { grid-template-columns: 1fr; gap: 5px; }
  .steps button { flex-direction: row; padding: 7px 10px; gap: 10px; text-align: left; font-size: 13px; }
  .step-content { min-height: 180px; padding: 13px; }
}
</style>
