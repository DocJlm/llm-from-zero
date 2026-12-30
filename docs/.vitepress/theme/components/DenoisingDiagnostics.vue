<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import lesson from '../data/denoising-diagnostics.json'
import evaluateSource from '../../../../labs/109-latent-image-generation/b_saved_diagnostics.py?raw'

const splits = { train: '训练集', dev: '开发集', combination_holdout: '组合留出集' }
const routes = { PIX: '原图像素', AE: '普通 AE', KL: 'KL', VQ: 'VQ' }
const split = ref('dev')
const route = ref('KL')
const group = computed(() => lesson[split.value][route.value])
const time = ref(64)
const values = computed(() => group.value.rows[group.value.times.indexOf(time.value)])
const delta = computed(() => values.value.ema_null - values.value.ema_given)
const download = 'data:text/plain;charset=utf-8,' + encodeURIComponent(evaluateSource)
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
  <p class="swipe">左右滑动表格查看全部五列，左侧保留时间。</p>
  <table tabindex="0" aria-label="按加噪时间查看五项误差">
    <caption>{{ routes[route] }} · {{ splits[split] }} {{ group.n }} 张图的噪声均方误差</caption>
    <thead><tr><th scope="col">时间 t</th><th v-for="[key,label] in metrics" :key="key" scope="col">{{ label }}</th></tr></thead>
    <tbody><tr v-for="(row,i) in group.rows" :key="group.times[i]" :class="{ current: time===group.times[i] }"><th scope="row">{{ group.times[i] }}</th>
      <td v-for="[key] in metrics" :key="key">{{ row[key].toFixed(5) }}</td>
    </tr></tbody>
    <tfoot><tr><th scope="row">八点均值</th><td v-for="[key] in metrics" :key="key">{{ group.means[key].toFixed(5) }}</td></tr></tfoot>
  </table>
  <div class="pair">
    <label>对照时间
      <select v-model.number="time">
        <option v-for="t in group.times" :key="t" :value="t">{{ t }}</option>
      </select>
    </label>
    <div aria-live="polite" aria-atomic="true">
      <p>固定 EMA，空条件误差减去有条件误差</p>
      <div class="arithmetic">
        <span>{{ values.ema_null.toFixed(7) }}</span> − <span>{{ values.ema_given.toFixed(7) }}</span> ≈
        <b>{{ delta.toFixed(7) }}</b>
      </div>
      <p class="interpretation">{{ splits[split] }}的 {{ group.n }} 张图取平均，{{ delta > 0 ? '给出条件后误差更低' : delta < 0 ? '给出条件后误差更高' : '两边的误差相同' }}。</p>
    </div>
  </div>
  <details class="rerun">
    <summary>从保存的权重复算 {{ routes[route] }} 的八个时间点</summary>
    <p>先解压下方实验包，按 START.txt 安装 CPU 依赖。把
      <a :href="download" download="b_saved_diagnostics.py">只读评估脚本</a>
      存入包里的 <code>labs/109-latent-image-generation</code> 文件夹，保留文件名 <code>b_saved_diagnostics.py</code>。</p>
    <p>在解压后能看见 labs 和 research 的目录运行下面这条命令。它会创建输出目录，重跑时请换一个新目录。</p>
    <pre tabindex="0" aria-label="运行当前路线的只读评估"><code>python -B -X utf8 labs/109-latent-image-generation/b_saved_diagnostics.py --route {{ route }} --out my-evaluation/DE-{{ route }}-101</code></pre>
    <p>在新目录的 <code>report.json</code> 中从 <code>results</code> 依次找到
      <code>{{ split }}</code>、<code>by_time</code>、<code>{{ time }}</code>、<code>scores</code>。比较
      <code>ema_null</code> 和 <code>ema_given</code> 的 <code>mse</code>。</p>
  </details>
</section>
</template>

<style scoped>
.denoising-diagnostics{margin:1.2rem 0}
label{display:inline-flex;gap:.6rem;align-items:center;font-weight:600}
.swipe { display:none; }
table:focus-visible { outline:2px solid var(--vp-c-brand-1); }
table th:first-child { position:sticky; left:0; z-index:1; background:var(--vp-c-bg-soft); }
table .current td,table .current th { color:var(--vp-c-brand-1); font-weight:600; }
@media(max-width:700px) {
  .denoising-diagnostics .swipe { display:block; color:var(--vp-c-text-2); font-size:.92rem; }
  .denoising-diagnostics table { display:block; max-width:100%; overflow-x:auto; font-size:1rem; }
  .denoising-diagnostics table :is(th,td) { padding:.5rem; }
}
.pair { padding:.9rem; border-radius:9px; background:var(--vp-c-bg-soft); }
.pair p { margin:.55em 0; }
.pair .interpretation { margin-bottom:0; }
.arithmetic { font-family:var(--vp-font-family-mono); display:flex; flex-wrap:wrap; gap:.3rem .55rem; font-size:.92em; }
.arithmetic b { color:var(--vp-c-brand-1); }
.rerun { margin-top:1rem; overflow-wrap:anywhere; }
.rerun pre { font-size:1rem; white-space:pre-wrap; overflow-wrap:anywhere; padding:.75rem; background:var(--vp-c-bg-soft); }
.rerun code { white-space:inherit; overflow-wrap:anywhere; }
select{min-height:44px;border:1px solid var(--vp-c-divider);border-radius:.3rem;padding:.2rem .6rem;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
figure{margin:.8rem 0 1rem}img{display:block;width:min(100%,720px);height:auto}
figcaption,caption{font-size:.9rem}caption{text-align:left;padding:.4rem 0;color:var(--vp-c-text-1)}
table{font-variant-numeric:tabular-nums}th,td{white-space:nowrap}tfoot{font-weight:600}
</style>
