<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import lesson from '../../../../research/first-edition-review/part16-c-native/lesson.json'

import snapshots from '../data/cifar-observations.json'
import { locateFrame, differenceFromPNG } from '../utils/cifar-snapshots.mjs'

const showSources = ref(false)
const slot = ref(0)
const position = ref(6)
const view = ref('state')
const labels = { ddpm1000: 'DDPM · 1000 步', ddim100: 'DDIM · 100 步', ddim50: 'DDIM · 50 步' }
const stages = ['起点 999', '799', '599', '399', '199', '末次网络调用', '最终图像']
const cards = computed(() => Object.entries(labels).map(([route,label]) => {
  const row = lesson.routes[route][slot.value]
  const t = row.times[position.value]
  const location = locateFrame(route, t, view.value, position.value === 6)
  const frame = location.key
  const digest = snapshots.routes[route][slot.value][frame]
  const caption = position.value === 6 ? '反向链结束' : '代码时间 ' + t + (view.value === 'state' ? ' 的输入' : ' 的干净图预测')
  return { route, label, row, caption, location, digest, src: withBase('/labs/cifar-chains/'+row.frames[frame].file) }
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
  <p>样本 {{ slot }} 的起点种子为 {{ cards[0].row.seed }}。最终两张 DDIM 图在 0 到 1 的显示尺度上，取整前每个颜色分量平均相差 {{ difference.toFixed(5) }}，从 PNG 读回后为 {{ differenceFromPNG(snapshots.pixelSums[slot]).toFixed(5) }}。</p>
  <button class="source-toggle" type="button" :aria-expanded="showSources" @click="showSources = !showSources">
    {{ showSources ? '收起' : '查看' }}数组位置
  </button>
  <div v-if="showSources" class="snapshots">
    <p>每条路线都打开 <code>slot-0{{ slot }}/states.npz</code>。用数组名找数据，再比对原始字节的 SHA-256 前 12 位。</p>
    <dl aria-live="polite">
      <div v-for="card in cards" :key="card.route" class="route-source">
        <dt>{{ card.label }}</dt>
        <dd>
          <code>{{ card.location.key }}</code>
          <span v-if="card.location.source === 'initial'">起始噪声，查 initial_sha256</span>
          <span v-else-if="card.location.source === 'estimate'">在 {{ card.location.from }} 预测的干净图</span>
          <span v-else>更新 {{ card.location.from }} → {{ card.location.to === -1 ? '−1（结束）' : card.location.to }}</span>
        </dd>
        <dd class="digest">{{ card.digest }}</dd>
      </div>
    </dl>
    <a href="#which-state">怎样找到对应记录？</a>
  </div>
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
figure{margin:0;display:flex;flex-direction:column}
figcaption{flex:1;display:flex;flex-direction:column;justify-content:space-between;line-height:1.35;gap:.25rem;margin-bottom:.4rem}
figcaption span{font-size:.85rem}
figure img{display:block;width:100%;max-width:170px;height:auto;aspect-ratio:1;image-rendering:pixelated}
.source-toggle{font:inherit;color:var(--vp-c-brand-1);font-weight:600;text-align:left;min-height:44px}
.source-toggle:hover{text-decoration:underline}
.source-toggle:focus-visible{outline:2px solid currentColor;outline-offset:3px}
.snapshots{margin:.4rem 0 1rem;font-size:.94em;overflow-wrap:anywhere;container-type:inline-size}
.snapshots p{margin:.4rem 0}
.snapshots dl{margin:.75rem 0;border-top:1px solid var(--vp-c-divider)}
.route-source{display:grid;grid-template-columns:1fr;gap:.12rem .5rem;padding:.65rem 0;border-bottom:1px solid var(--vp-c-divider)}
.route-source dt{font-weight:600}
.route-source dd{margin:0}
.route-source code{margin-right:.45em}
.route-source dd span{display:inline-block;max-width:100%;text-wrap:balance}
.digest{font-family:var(--vp-font-family-mono);font-size:.93em;user-select:all}
@container (min-width: 30em){.route-source{grid-template-columns:minmax(0,1fr) auto}.route-source dt{grid-column:1 / -1}.digest{align-self:end}}
.scroll{max-width:100%;overflow-x:auto}
.scroll td,.scroll th{text-align:left}
@media(max-width:520px){.images{gap:.35rem}figcaption{min-height:4.4rem;font-size:.85rem}}
</style>
