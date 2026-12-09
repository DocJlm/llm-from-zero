<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const data = shallowRef(null)
const error = ref('')
const route = ref('KL')
const split = ref('dev')
const weight = ref('ema')
const time = ref('64')
const routes = { PIX: '原图像素', AE: '普通 AE', KL: 'KL', VQ: 'VQ' }
const splits = { train: '训练集', dev: '开发集', combination_holdout: '组合留出集' }
const fields = computed(() => ['null', 'given', 'gain', 'wins'].map(key => weight.value + '_' + key))
const selected = computed(() => data.value?.results[route.value][split.value][time.value])
const summaries = { mean: '三次平均', sample_sd: '样本标准差' }

onMounted(async () => {
  try {
    const response = await fetch(withBase('/labs/training-repeats/denoising.json'))
    if (!response.ok) throw new Error(String(response.status))
    data.value = await response.json()
  } catch (reason) {
    error.value = '读取去噪记录失败（' + reason.message + '）'
  }
})
</script>

<template>
  <section class="denoising-repeats" aria-label="同一设置的三次去噪实验">
    <template v-if="data">
      <div class="controls">
        <label>路线<select v-model="route">
          <option v-for="(label,id) in routes" :key="id" :value="id">{{ label }}</option>
        </select></label>
        <label>数据划分<select v-model="split">
          <option v-for="(label,id) in splits" :key="id" :value="id">{{ label }}</option>
        </select></label>
        <label>权重<select v-model="weight">
          <option value="ema">EMA</option><option value="raw">原始</option>
        </select></label>
        <label>加噪时间<select v-model="time">
          <option v-for="t in data.times" :key="t" :value="t">{{ t }}</option>
          <option value="mean">八点均值</option>
        </select></label>
      </div>
      <table>
        <caption>{{ routes[route] }} · {{ splits[split] }}的 {{ data.splits[split] }} 张图，差值为「空条件减去有条件」</caption>
        <thead><tr>
          <th scope="col">种子</th><th scope="col">空条件误差</th><th scope="col">有条件误差</th>
          <th scope="col">差值</th><th scope="col">误差降低的张数</th>
        </tr></thead>
        <tbody>
          <tr v-for="(seed,i) in data.seeds" :key="seed">
            <th scope="row">{{ seed }}</th>
            <td v-for="(key,j) in fields" :key="key">{{ selected[key].values[i].toFixed(j === 3 ? 0 : 6) }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr v-for="(title,stat) in summaries" :key="stat">
            <th scope="row">{{ title }}</th>
            <td v-for="(key,j) in fields" :key="key">{{ selected[key][stat].toFixed(j === 3 ? 2 : 6) }}</td>
          </tr>
        </tfoot>
      </table>
      <p v-if="time === 'mean'">每张图先把八个时间点的误差等权平均，再比较给条件前后的两个数。每张图只计一次。</p>
    </template>
    <p v-else role="status">{{ error || '正在读取三次训练的去噪结果' }}</p>
  </section>
</template>

<style scoped>
.denoising-repeats { margin: 1rem 0; }
.controls { display: flex; flex-wrap: wrap; gap: .6rem 1.2rem; }
label { display: grid; gap: .25rem; font-weight: 600; }
select { padding: .3rem .5rem; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); border: 1px solid var(--vp-c-divider); border-radius: .3rem; }
caption { text-align: left; font-size: .92rem; padding: .4rem 0; }
table { font-variant-numeric: tabular-nums; }
td, th { white-space: nowrap; }
tfoot { background: var(--vp-c-bg-soft); }
</style>
