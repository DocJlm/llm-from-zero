<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const routes = { PIX: '原图像素', AE: '普通 AE', KL: 'KL', VQ: 'VQ' }
const metrics = { nearest_condition: '最近模板符合请求', accepted: '模板接受', matched: '接受且符合请求' }
const route = ref('VQ')
const scale = ref(1)
const seed = ref(22)
const conditionId = ref('c0s0p0')
const scope = ref('all')
const data = shallowRef(null)
const error = ref('')
const asset = name => withBase('/labs/conditional-ddim/' + name)
const pair = computed(() => data.value?.pairs.find(p =>
  p.route === route.value && p.guidance === scale.value && p.sampling_seed === seed.value))
const condition = computed(() => data.value?.conditions.find(item => item.id === conditionId.value))
const table = computed(() => {
  if (!pair.value) return null
  if (scope.value === 'condition') return pair.value.conditions[conditionId.value].transitions
  if (scope.value === 'all') return pair.value.transitions
  return pair.value.split_totals[scope.value]
})
const denominator = computed(() => Object.values(table.value.matched).reduce((sum, count) => sum + count, 0))
onMounted(async () => {
  try {
    const result = await fetch(asset('steps.json'))
    if (!result.ok) throw Error(String(result.status))
    data.value = await result.json()
  } catch (reason) {
    error.value = '读取配对结果失败（' + reason.message + '）'
  }
})
</script>

<template>
  <section class="ddim-steps" aria-label="16 步与 64 步采样比较">
    <div v-if="pair">
      <div class="controls">
        <label>生成路线<select v-model="route"><option v-for="(name, key) in routes" :key="key" :value="key">{{ name }}</option></select></label>
        <label>引导强度<select v-model.number="scale"><option :value="1">1</option><option :value="3">3</option></select></label>
        <label>采样种子<select v-model.number="seed"><option :value="11">11</option><option :value="22">22</option></select></label>
        <label>请求条件<select v-model="conditionId"><option v-for="c in data.conditions" :key="c.id" :value="c.id">{{ c.label }}（{{ c.source }}）</option></select></label>
      </div>
      <div class="pictures">
        <figure v-for="(job, index) in pair.jobs" :key="job">
          <figcaption>{{ index === 0 ? 16 : 64 }} 步 · {{ condition.label }}的前四张</figcaption>
          <img :src="asset(job + '-' + conditionId + '.png')" width="128" height="32"
               :alt="routes[route] + '，' + condition.label + '，' + (index === 0 ? 16 : 64) + ' 步，按相同起点顺序排列'">
          <p class="quality">此请求的 128 张图覆盖 {{ pair.conditions[conditionId].coverage[index] }}/{{ pair.conditions[conditionId].target_modes }} 种目标变体，总变差距离 {{ pair.conditions[conditionId].tv[index].toFixed(4) }}。</p>
        </figure>
      </div>
      <label>配对计数范围<select v-model="scope">
        <option value="all">全部 24 种请求</option><option value="condition">当前请求</option>
        <option value="seen">18 种已见请求</option><option value="holdout">6 种留出请求</option>
      </select></label>
      <table>
        <caption>同一批 {{ denominator.toLocaleString('zh-CN') }} 个起点，在两个步数下各判一次</caption>
        <thead><tr><th scope="col">判定</th><th scope="col">两次均未通过</th><th scope="col">仅 16 步通过</th><th scope="col">仅 64 步通过</th><th scope="col">两次均通过</th></tr></thead>
        <tbody><tr v-for="(label, key) in metrics" :key="key"><th scope="row">{{ label }}</th>
          <td>{{ table[key].neither }}</td><td>{{ table[key].lost }}</td><td>{{ table[key].gained }}</td><td>{{ table[key].both }}</td>
        </tr></tbody>
      </table>
    </div>
    <p v-else role="status">{{ error || '正在读取两种步数的评分' }}</p>
  </section>
</template>

<style scoped>
.controls { display: flex; flex-wrap: wrap; gap: .65rem 1.2rem; }
label { display: grid; gap: .25rem; width: fit-content; max-width: 100%; font-weight: 600; }
select { padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); border-radius: .3rem; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); }
.pictures { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .8rem; margin: 1rem 0; }
figure { margin: 0; } figure img { width: 100%; max-width: 288px; height: auto; image-rendering: pixelated; }
figcaption, caption { font-size: .9rem; text-align: left; }
.quality { margin: .3rem 0; font-size: .86rem; }
table { font-variant-numeric: tabular-nums; } td { white-space: nowrap; }
@media (max-width: 600px) { .pictures { grid-template-columns: minmax(0, 1fr); } }
</style>
