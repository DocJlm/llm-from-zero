<script setup>
import { computed, ref } from 'vue'
import reference from '../../../../labs/165-repair-submissions/reference.json'
import fixtures from '../../../../labs/165-repair-submissions/cases.json'

const titles = {
  'zero-stock': '零库存', 'half-open': '预约时段', 'ticket-order': '票号排序',
  remaining: '剩余数量', 'label-order': '标签去重', 'billing-blocks': '计费时长'
}
const rules = {
  first_resolved: '只交第一份', delivered_resolved: '按信号交付',
  any_in_consumed: '已试候选覆盖', any_of_three: '三份候选覆盖'
}
const actions = { finish: '宣布结束', edit: '继续编辑', inspect: '检查文件' }
const issue = ref('ticket-order')
const rule = ref('delivered_resolved')
const row = computed(() => reference.rows.find(item => item.issue === issue.value))
const fixture = computed(() => fixtures.find(item => item.key === issue.value))
const considered = computed(() => {
  if (rule.value === 'first_resolved') return [1]
  if (rule.value === 'any_of_three') return row.value.attempts.map(a => a.number)
  return row.value.consumed
})
const outcome = computed(() => {
  if (rule.value === 'first_resolved' || rule.value === 'delivered_resolved') {
    const submitted = rule.value === 'first_resolved'
      ? (row.value.attempts[0].nonempty ? 1 : null) : row.value.submitted
    if (submitted === null) return '没有非空补丁可交'
    return '交付第 ' + submitted + ' 份，' + (row.value[rule.value] ? '全部测试通过' : '有测试未通过')
  }
  const passed = row.value.attempts.filter(a => considered.value.includes(a.number) && a.resolved)
  return passed.length ? '通过全部测试的候选编号：' + passed.map(a => a.number).join('、') : '所比较的候选均未修好'
})
</script>

<template>
  <section class="repair-lab" aria-label="补丁交付实验">
    <div class="repair-choices">
      <label>问题<select v-model="issue"><option v-for="(label,key) in titles" :key="key" :value="key">{{ label }}</option></select></label>
      <label>计分规则<select v-model="rule"><option v-for="(label,key) in rules" :key="key" :value="key">{{ label }}</option></select></label>
    </div>
    <p>{{ fixture.issue }}</p>
    <output aria-live="polite">
      <strong>{{ outcome }}</strong>
      <span>本规则查看第 {{ considered.join('、') }} 次。六题中有 {{ reference.counts[rule] }} 题计为成功。</span>
    </output>
    <details v-for="a in row.attempts" :key="issue + a.number" class="repair-attempt">
      <summary>第 {{ a.number }} 次 · {{ actions[a.action] }} · {{ a.nonempty ? '有改动' : '空补丁' }}</summary>
      <pre v-if="a.nonempty" aria-label="候选补丁">{{ a.diff.trimEnd() }}</pre>
      <p v-else>文件与原始版本逐字相同。</p>
      <ul>
        <li v-for="(t,i) in a.tests" :key="i">
          {{ t.suite === 'visible' ? '原有用例' : '边界用例' }} · {{ t.pass ? '通过' : '失败' }}<br>
          输入参数 <code>{{ JSON.stringify(t.inputs) }}</code>，实际 <code>{{ JSON.stringify(t.actual) }}</code>，期望 <code>{{ JSON.stringify(t.expected) }}</code>
        </li>
      </ul>
    </details>
  </section>
</template>

<style scoped>
.repair-lab { margin: 1.5em 0; padding: clamp(.75rem,2vw,1.35rem); border: 1px solid var(--vp-c-divider); border-inline-start: 4px solid var(--vp-c-brand-1); border-radius: 6px; min-width: 0; }
.repair-choices { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12em),1fr)); gap: .75rem; }
.repair-choices label { display: grid; gap: .3em; min-width: 0; }
.repair-choices select { width: 100%; min-width: 0; padding: .35em; appearance: auto; border: 1px solid var(--vp-c-text-2); border-radius: 4px; font: inherit; background: var(--vp-c-bg); color: var(--vp-c-text-1); }
.repair-choices select:focus-visible,.repair-attempt summary:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.repair-lab output { display: grid; gap: .35em; margin-bottom: .8em; padding: .65em; background: var(--vp-c-bg-soft); }
.repair-attempt { padding: .45em 0; border-top: 1px solid var(--vp-c-divider); }
.repair-attempt summary { cursor: pointer; }
.repair-attempt pre { padding: .65em; white-space: pre-wrap; overflow-wrap: anywhere; background: var(--vp-c-bg-soft); }
.repair-attempt li { overflow-wrap: anywhere; }
</style>
