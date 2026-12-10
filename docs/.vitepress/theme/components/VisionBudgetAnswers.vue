<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import answers from '../../../../research/first-edition-review/part16-connector-record/budget-answers.json'
import previews from '../../../public/labs/vision-budget-previews/index.json'

const question = ref(answers.rows[0].id)
const budgetIndex = ref(0)
const selected = computed(() => answers.rows.find(row => row.id === question.value))
const active = computed(() => selected.value.outputs[budgetIndex.value])
const hasAnswers = computed(() => selected.value.outputs.some(item => item.finish))
const preview = (asset) => previews[`${active.value.budget}/${asset}.png`]
const imageUrl = (asset) => withBase(`/labs/vision-budget-previews/${active.value.budget}/${asset}.png`)
const textOf = msg => typeof msg.content === 'string' ? msg.content :
  msg.content.map(part => part.type === 'image' ? '〔图〕' : part.text).join(' ')
</script>

<template>
  <section class="budget-observations" aria-label="三档分辨率的实测回答">
    <div class="budget-selectors">
      <label>选择请求
        <select v-model="question">
          <option v-for="row in answers.rows" :key="row.id" :value="row.id">{{ row.id }} · {{ textOf(row.messages[row.messages.length-1]) }}</option>
        </select>
      </label>
      <label>查看输入像素
        <select v-model="budgetIndex">
          <option v-for="(item, i) in selected.outputs" :key="item.budget" :value="i">最多 {{ item.budget }} 像素</option>
        </select>
      </label>
    </div>
    <ol><li v-for="(msg, i) in selected.messages" :key="i">{{ msg.role === 'user' ? '提问' : '历史回答' }} · {{ textOf(msg) }}</li></ol>
    <div class="budget-images">
      <figure v-for="(asset,i) in selected.images" :key="i">
        <img :src="imageUrl(asset)" :alt="`第 ${i+1} 张输入图卡，${asset}`" :width="preview(asset).width" :height="preview(asset).height">
        <figcaption>图 {{ i+1 }} · {{ preview(asset).width }} × {{ preview(asset).height }} · {{ preview(asset).tokens }} 个视觉位置</figcaption>
      </figure>
    </div>
    <p>参考答案 <strong>{{ selected.target }}</strong></p>
    <table>
      <thead><tr><th scope="col">像素上限</th><th scope="col">视觉位置</th><th scope="col">输入总长度</th><th v-if="hasAnswers" scope="col">模型回答</th><th v-if="hasAnswers" scope="col">整段核对</th></tr></thead>
      <tbody><tr v-for="item in selected.outputs" :key="item.budget">
        <td>{{ item.budget }}</td><td>{{ item.visual }}</td><td>{{ item.input }}</td>
        <td v-if="hasAnswers" class="budget-answer">{{ item.finish ? (item.answer || '（空回答）') : '待测' }}</td>
        <td v-if="hasAnswers">{{ !item.finish ? '—' : item.finish === 'length' ? '达到长度上限' : item.score.strict ? '逐字相符' : item.score.normalized ? '规范化后相符' : '不符' }}</td>
      </tr></tbody>
    </table>
  </section>
</template>

<style scoped>
.budget-observations { margin-block: 1.5rem; }
.budget-selectors, .budget-images { display: flex; flex-wrap: wrap; gap: .85rem 1.5rem; }
.budget-selectors label { display: grid; grid-template-columns: minmax(0, 1fr); gap: .25rem; min-width: 0; max-width: 100%; font-weight: 600; }
select { color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: .4rem; max-width: 100%; }
figure { margin: 0; max-width: 100%; }
figure img { height: auto; max-width: min(100%, 25rem); max-height: 21rem; object-fit: contain; object-position: left; }
figcaption { color: var(--vp-c-text-2); font-size: .85rem; }
.budget-answer { white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
