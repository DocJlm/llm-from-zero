<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import lesson from '../../../../research/first-edition-review/part16-c-native/lesson.json'

const slot = ref(0)
const position = ref(6)
const view = ref('state')
const labels = { ddpm1000: 'DDPM · 1000 步', ddim100: 'DDIM · 100 步', ddim50: 'DDIM · 50 步' }
const stages = ['起点 999', '799', '599', '399', '199', '末次网络调用', '最终图像']
const cards = computed(() => Object.entries(labels).map(([route,label]) => {
  const row = lesson.routes[route][slot.value]
  const t = row.times[position.value]
  const frame = position.value === 6 ? 'final' : view.value + '_' + t
  const caption = position.value === 6 ? '反向链结束' : '代码时间 ' + t + (view.value === 'state' ? ' 的输入' : ' 的干净图预测')
  return { route, label, row, caption, src: withBase('/labs/cifar-chains/'+row.frames[frame].file) }
}))
const difference = computed(() => lesson.display_float_mean_absolute_difference[slot.value].ddim100_ddim50)
</script>

<template>
<section class="cifar-chains" aria-label="同一份噪声的三条真实反向链">
  <div class="controls">
    <label>初始噪声<select v-model.number="slot"><option v-for="i in 4" :key="i" :value="i-1">样本 {{ i-1 }}</option></select></label>
    <label>反向位置<select v-model.number="position"><option v-for="(stage,i) in stages" :key="stage" :value="i">{{ stage }}</option></select></label>
    <label>查看内容<select v-model="view" :disabled="position===6"><option value="state">网络输入</option><option value="clean">预测的干净图</option></select></label>
  </div>
  <div class="images">
    <figure v-for="card in cards" :key="card.route">
      <figcaption><strong>{{ card.label }}</strong><span>{{ card.caption }}</span></figcaption>
      <img :src="card.src" :alt="card.label+'，样本 '+slot+'，'+card.caption" width="32" height="32">
    </figure>
  </div>
  <p>样本 {{ slot }} 的起点种子为 {{ cards[0].row.seed }}。最终两张 DDIM 图在 0 到 1 的显示尺度上，每个颜色分量平均相差 {{ difference.toFixed(4) }}。</p>
  <details>
    <summary>查看最终图在五万张训练图中的最近邻</summary>
    <p>逐像素比较保留局部纹理。另一种比较先将每个 8×8 小块取均值，每种颜色只留下 4×4 个数。表中记录两种均方根距离与各自选中的原始行号。</p>
    <div class="scroll"><table>
      <thead><tr><th>采样方式</th><th>像素距离 / 近邻</th><th>块均值距离 / 近邻</th></tr></thead>
      <tbody><tr v-for="card in cards" :key="card.route"><th>{{ card.label }}</th>
        <td>{{ card.row.pixel.rms.toFixed(4) }}<br><code>{{ card.row.pixel.id }}</code></td>
        <td>{{ card.row.pooled.rms.toFixed(4) }}<br><code>{{ card.row.pooled.id }}</code></td>
      </tr></tbody>
    </table></div>
  </details>
</section>
</template>

<style scoped>
.cifar-chains{margin:1rem 0;padding:1rem;border:1px solid var(--vp-c-divider);border-radius:.5rem}
.controls{display:flex;flex-wrap:wrap;gap:.5rem 1rem}
.controls label{display:grid;gap:.2rem;font-weight:600}
select{border:1px solid var(--vp-c-divider);border-radius:.25rem;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);padding:.25rem .5rem}
.images{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.75rem;margin:1rem 0}
figure{margin:0}figcaption{display:grid;line-height:1.35;gap:.25rem;margin-bottom:.4rem}
figcaption span{font-size:.85rem}
figure img{display:block;width:100%;max-width:170px;height:auto;aspect-ratio:1;image-rendering:pixelated}
.scroll{max-width:100%;overflow-x:auto}
.scroll td,.scroll th{text-align:left}
@media(max-width:520px){.images{gap:.35rem}figcaption{min-height:4.4rem;font-size:.85rem}}
</style>
