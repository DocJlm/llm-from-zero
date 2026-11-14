<script setup>
import { computed, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import data from '../../../../research/first-edition-review/part16-instruction-record/lesson-observations.json'

const props = defineProps({ mode: { type: String, required: true } })
const step = ref(1)
const policy = ref('last_assistant')
const windowData = computed(() => data.training[policy.value].windows[step.value-1])
const groups = [...new Set(data.evidence.rows.map(r => r.group))]
const group = ref(groups[0])
const conditions = computed(() => data.evidence.rows.filter(r => r.group === group.value))
const id = ref(conditions.value[0].id)
watch(group, () => { id.value = conditions.value[0].id }, { flush: 'sync' })
const row = computed(() => conditions.value.find(r => r.id === id.value) || conditions.value[0])
const describe = output => output.state === 'invalid' ? '整段格式不合规' : output.state === 'length' ? '达到长度上限' : output.success ? '相符' : '答案有误'
</script>

<template>
  <section v-if="props.mode==='training'" class="instruction-window" aria-label="训练窗口实测">
    <div class="selectors">
      <label>监督范围
        <select v-model="policy"><option value="last_assistant">末轮回答</option><option value="all_assistant">全部回答轮</option></select>
      </label>
      <label>更新步数
        <select v-model="step"><option v-for="i in 20" :key="i" :value="i">第 {{ i }} 步</option></select>
      </label>
    </div>
    <p>这一窗的损失除以 <strong>{{ windowData.targets }}</strong> 个目标。平均负对数似然为 {{ windowData.mean_nll.toFixed(5) }}，裁剪前梯度范数为 {{ windowData.gradient_norm.toFixed(5) }}。</p>
    <table><thead><tr><th scope="col">记录</th><th scope="col">监督位置数</th><th scope="col">损失和</th></tr></thead>
      <tbody><tr v-for="(r,i) in windowData.microbatches" :key="i"><td>{{ r.id }}</td><td>{{ r.tokens }}</td><td>{{ r.nll.toFixed(4) }}</td></tr></tbody>
    </table>
  </section>
  <section v-else class="observed-evidence" aria-label="图像与模型原始回答">
    <div class="selectors">
      <label>问题组<select v-model="group"><option v-for="g in groups" :key="g">{{ g }}</option></select></label>
      <label>输入条件<select v-model="id"><option v-for="c in conditions" :key="c.id" :value="c.id">{{ c.id }}</option></select></label>
    </div>
    <p>{{ row.question }}</p>
    <div class="pictures"><figure v-for="(asset,i) in row.images" :key="i">
      <img :src="withBase('/labs/103-evidence/'+asset+'.png')" :alt="'第 '+(i+1)+' 张，'+asset" width="640" height="480">
      <figcaption>第 {{ i+1 }} 张 · {{ asset }}</figcaption>
    </figure></div>
    <p v-if="row.images.length===0">这个条件只发送了问题。</p>
    <p>参考答案 <strong>{{ row.gold }}</strong></p>
    <table><thead><tr><th scope="col">生成上限</th><th scope="col">模型原文</th><th scope="col">结果</th></tr></thead>
      <tbody><tr v-for="limit in [16,64]" :key="limit"><td>{{ limit }} token</td><td class="raw">{{ row.outputs[limit].raw || '（空文本）' }}</td><td>{{ describe(row.outputs[limit]) }}</td></tr></tbody>
    </table>
    <p v-if="row.choices" class="choice-results">对同一个问题限定三个候选，原图选 <strong>{{ row.choices.original.choice }}</strong>，等尺寸灰图选 <strong>{{ row.choices.gray.choice }}</strong>。</p>
  </section>
</template>

<style scoped>
.selectors,.pictures { display:flex; flex-wrap:wrap; gap:.8rem 1.3rem; }
label { display:grid; gap:.25rem; font-weight:600; }
select { color:var(--vp-c-text-1); background:var(--vp-c-bg-soft); padding:.4rem .65rem; border:1px solid var(--vp-c-divider); border-radius:5px; }
figure { margin:0; width:min(100%,18rem); }
figure img { height:auto; width:100%; }
figcaption { font-size:.85rem; color:var(--vp-c-text-2); }
.raw { white-space:pre-wrap; overflow-wrap:anywhere; min-width:7rem; }
</style>
