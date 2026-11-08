<script setup>
import { computed, ref } from 'vue'
import { rewardGroups, compareGroup } from '../utils/magistral.mjs'

const group = ref('all_correct')
const editable = ref({ ...rewardGroups.all_correct.at(-1) })
function selectGroup(event) {
  group.value = event.target.value
  editable.value = { ...rewardGroups[group.value].at(-1) }
}
const candidates = computed(() => [...rewardGroups[group.value].slice(0, -1), editable.value])
const comparison = computed(() => compareGroup(candidates.value))
const last = computed(() => comparison.value.scores.at(-1))
const names = ['甲', '乙', '丙', '丁']
const format = units => Number((units / 10000).toFixed(3)).toString()
</script>
<template>
  <section class="magistral-lab" aria-label="工序卡奖励计算器">
    <label class="magistral-preset">起始样例
      <select :value="group" @change="selectGroup">
        <option value="all_correct">四份凭据都正确</option>
        <option value="all_wrong">三份凭据都有错</option>
        <option value="equal_reward">三份凭据同分</option>
      </select>
    </label>
    <fieldset>
      <legend>修改候选{{ names[candidates.length - 1] }}</legend>
      <label>凭据
        <select v-model="editable.outcome">
          <option value="correct">四步有效</option>
          <option value="wrong">计算有错</option>
          <option value="missing_eos">缺结束符</option>
        </select>
      </label>
      <label><input v-model="editable.language" type="checkbox"> 语言标签符合要求</label>
      <label>附加记录 {{ editable.notes }} 条
        <input v-model.number="editable.notes" type="range" min="0" max="6" step="1" aria-label="附加记录条数">
      </label>
    </fieldset>
    <p v-if="last.parts">这份凭据共 {{ last.length }} token。格式 {{ format(last.parts.format) }}，正确性 {{ format(last.parts.task) }}，语言 {{ format(last.parts.language) }}，长度 {{ format(last.parts.length) }}。</p>
    <p v-else>这份输出共 {{ last.length }} token，缺少 EOS。格式检查在这里结束，总奖励为 0。</p>
    <table>
      <caption>候选奖励与组内优势</caption>
      <thead><tr><th scope="col">候选</th><th scope="col">长度</th><th scope="col">奖励</th><th scope="col">减去组均值</th></tr></thead>
      <tbody><tr v-for="(score, index) in comparison.scores" :key="index">
        <th scope="row">{{ names[index] }}</th><td>{{ score.length }}</td><td>{{ format(score.total) }}</td><td>{{ format(comparison.advantages[index]) }}</td>
      </tr></tbody>
    </table>
    <output aria-live="polite">组均值 {{ format(comparison.mean) }}。{{ comparison.filtered ? '所有优势为零，过滤这组。' : '组内有奖励差异，保留这组。' }}</output>
  </section>
</template>
<style scoped src="./magistral-lab.css"></style>
