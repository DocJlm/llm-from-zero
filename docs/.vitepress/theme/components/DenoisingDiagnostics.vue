<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import lesson from '../data/denoising-diagnostics.json'

const splits = { train: '训练集', dev: '开发集', combination_holdout: '组合留出集' }
const routes = { PIX: '原图像素', AE: '普通 AE', KL: 'KL', VQ: 'VQ' }
const split = ref('dev')
const route = ref('KL')
const group = computed(() => lesson[split.value][route.value])
const metrics = [
  ['zero', '零预测'], ['raw_given', '原始·有条件'], ['raw_null', '原始·空条件'],
  ['ema_given', 'EMA·有条件'], ['ema_null', 'EMA·空条件']
]
</script>

<template>
<section class="denoising-diagnostics" :data-split="split" :data-route="route" aria-label="八个时间点的去噪误差">
  <label>数据划分
    <select v-model="split"><option v-for="(label,id) in splits" :key="id" :value="id">{{ label }}</option></select>
  </label>
  <figure>
    <img :src="withBase('/labs/denoising-diagnostics/' + split + '.png')" :alt="splits[split]+'上四条路线的误差比随加噪时间变化，可用下表的两项均方误差复算各点'">
    <figcaption>每个点是有条件 EMA 的误差除以同一批噪声的零预测误差。纵轴使用对数刻度，虚线对应比值 1。</figcaption>
  </figure>
  <label>表中路线
    <select v-model="route"><option v-for="(label,id) in routes" :key="id" :value="id">{{ label }}</option></select>
  </label>
  <table>
    <caption>{{ routes[route] }} · {{ splits[split] }} {{ group.n }} 张图的噪声均方误差</caption>
    <thead><tr><th scope="col">时间 t</th><th v-for="[key,label] in metrics" :key="key" scope="col">{{ label }}</th></tr></thead>
    <tbody><tr v-for="(row,i) in group.rows" :key="group.times[i]"><th scope="row">{{ group.times[i] }}</th>
      <td v-for="[key] in metrics" :key="key">{{ row[key].toFixed(5) }}</td>
    </tr></tbody>
    <tfoot><tr><th scope="row">八点均值</th><td v-for="[key] in metrics" :key="key">{{ group.means[key].toFixed(5) }}</td></tr></tfoot>
  </table>
</section>
</template>

<style scoped>
.denoising-diagnostics{margin:1.2rem 0}
label{display:inline-flex;gap:.6rem;align-items:center;font-weight:600}
select{border:1px solid var(--vp-c-divider);border-radius:.3rem;padding:.2rem .6rem;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
figure{margin:.8rem 0 1rem}img{display:block;width:min(100%,720px);height:auto}
figcaption,caption{font-size:.9rem}caption{text-align:left;padding:.4rem 0;color:var(--vp-c-text-1)}
table{font-variant-numeric:tabular-nums}th,td{white-space:nowrap}tfoot{font-weight:600}
</style>
