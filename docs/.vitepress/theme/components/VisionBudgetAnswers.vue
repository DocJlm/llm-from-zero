<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { coverage } from '../utils/budget-observations.mjs'
import answers from '../../../../research/first-edition-review/part16-connector-record/budget-answers.json'
import previews from '../../../public/labs/vision-budget-previews/index.json'

const question = ref(answers.rows[0].id)
const budgetIndex = ref(0)
const selected = computed(() => answers.rows.find(row => row.id === question.value))
const active = computed(() => selected.value.outputs[budgetIndex.value])
const stats=computed(()=>coverage(answers.rows,active.value.budget))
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
    <div class="coverage" role="status" aria-atomic="true">
      <strong>本档上限 {{ active.budget }} 像素</strong>
      <p class="counts">已准备 {{ stats.planned }} 份输入，已有 {{ stats.observed }} 份回答，待测 {{ stats.pending }} 份。</p>
      <p class="outcome" v-if="stats.observed">在已有回答中，逐字相符 {{ stats.exact }} / {{ stats.observed }}，达到长度上限 {{ stats.truncated }} 份。</p>
      <p class="outcome" v-else>还没有回答，无法计算本档的逐字相符率。</p>
      <p class="current">当前请求 {{ selected.id }} · {{ active.visual }} 个视觉位置，输入共 {{ active.input }} 个位置。{{ active.finish ? '已有回答，见下表。' : '仅有输入，尚未生成回答。' }}</p>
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
      <tbody><tr v-for="item in selected.outputs" :key="item.budget" :aria-current="item.budget===active.budget?'true':undefined">
        <td data-label="像素上限">{{ item.budget }}</td><td data-label="视觉位置">{{ item.visual }}</td><td data-label="输入总长度">{{ item.input }}</td>
        <td v-if="hasAnswers" class="budget-answer" data-label="模型回答">{{ item.finish ? (item.answer || '（空回答）') : '待测' }}</td>
        <td v-if="hasAnswers" data-label="整段核对">{{ !item.finish ? '—' : item.finish === 'length' ? '达到长度上限' : item.score.strict ? '逐字相符' : item.score.normalized ? '规范化后相符' : '不符' }}</td>
      </tr></tbody>
    </table>
  </section>
</template>

<style scoped>
.budget-observations { margin-block: 1.5rem; min-width:0; container-type:inline-size; }
.coverage { background:var(--vp-c-bg-soft); border-left:3px solid var(--vp-c-brand-1); margin-top:1rem; padding:.85rem 1rem; overflow-wrap:anywhere; }
.coverage p { margin:.3em 0 0; }
.coverage .current { margin-top:.75em; }
.budget-observations tr[aria-current=true] td { background-color:var(--vp-c-brand-soft); }
.budget-observations select { min-width:0; min-height:44px; font-size:1em; text-overflow:ellipsis; }
@container (max-width:34em) {
  .budget-observations table, .budget-observations tbody { display:block; width:100%; }
  .budget-observations thead { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  .budget-observations tr { display:block; border:1px solid var(--vp-c-divider); border-radius:.35rem; margin-bottom:.7em; overflow:hidden; }
  .budget-observations tr[aria-current=true] { border-color:var(--vp-c-brand-1); }
  .budget-observations td { width:100%; display:flex; flex-wrap:wrap; justify-content:space-between; gap:.25em; padding:.4em .55em; border:none; font-size:.92em; }
  .budget-observations td::before { content:attr(data-label); font-weight:600; }
}
.budget-selectors, .budget-images { display: flex; flex-wrap: wrap; gap: .85rem 1.5rem; }
.budget-selectors label { display: grid; grid-template-columns: minmax(0, 1fr); gap: .25rem; min-width: 0; max-width: 100%; font-weight: 600; }
select { color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: .4rem; max-width: 100%; }
figure { margin: 0; max-width: 100%; }
figure img { height: auto; max-width: min(100%, 25rem); max-height: 21rem; object-fit: contain; object-position: left; }
figcaption { color: var(--vp-c-text-2); font-size: .85rem; }
.budget-answer { white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
