<script setup>
import { computed, ref, watch } from 'vue'

const pictures = [
  ['stamp', '小方印', 64, 64], ['label', '宽标签', 80, 320], ['thin-label', '细长标签', 48, 320],
  ['square', '方形封面', 256, 256], ['one-extra-pixel', '多一行像素的封面', 257, 256],
  ['ledger', '横排账页', 384, 640], ['turned-ledger', '转过来的账页', 640, 384],
  ['wide', '宽屏截图', 720, 1280], ['poster', '横幅海报', 1080, 1920], ['portrait', '竖幅海报', 1920, 1080]
]
const selected = ref('thin-label')
const maximum = ref(3600)
const picture = computed(() => pictures.find(([id]) => id === selected.value))
const grid = computed(() => {
  const [, , h, w] = picture.value
  const raw = Math.max(1, Math.floor(h / 16) * Math.floor(w / 16))
  const budget = Math.min(maximum.value, Math.max(raw, 256))
  // Use integer comparisons: a sub-pixel rounding error can create an extra row.
  let numerator = 0, denominator = 1
  for (let r = 1; r <= budget; r++) {
    const c = Math.floor(budget / r)
    const pair = r * w <= c * h ? [r, h] : [c, w]
    if (pair[0] * denominator > numerator * pair[1]) [numerator, denominator] = pair
  }
  const rows = Math.ceil(h * numerator / denominator)
  const columns = Math.ceil(w * numerator / denominator)
  return {raw, budget, rows, columns, valid: rows * columns}
})
const slot = ref(1)
watch([selected, maximum], () => { slot.value = 1 })
const address = computed(() => {
  const {valid, columns} = grid.value
  if (slot.value > valid) return '补齐行，掩码为 0'
  const r = Math.floor((slot.value - 1) / columns) + 1
  const c = (slot.value - 1) % columns + 1
  return '网格第 ' + r + ' 行、第 ' + c + ' 列，掩码为 1'
})
</script>

<template>
  <section class="patch-budget" aria-label="图块预算实验">
    <div class="patch-inputs">
      <label>原图<select v-model="selected"><option v-for="[id, label, h, w] in pictures" :key="id" :value="id">{{ label }} · {{ h }} × {{ w }}</option></select></label>
      <label>图块上限<select v-model.number="maximum"><option :value="2048">2048</option><option :value="3600">3600</option></select></label>
    </div>
    <p class="patch-budget-line">原图整格估计 {{ grid.raw }}，本图目标预算 {{ grid.budget }}。</p>
    <figure>
      <div class="patch-grid" aria-hidden="true" :style="{
        width: (100 * grid.columns / Math.max(grid.rows, grid.columns)) + '%',
        aspectRatio: grid.columns + ' / ' + grid.rows,
        backgroundSize: (100 / grid.columns) + '% ' + (100 / grid.rows) + '%'
      }"></div>
      <figcaption>有效网格 {{ grid.rows }} 行 × {{ grid.columns }} 列，缩放后 {{ grid.rows * 16 }} × {{ grid.columns * 16 }} 像素（高 × 宽）。</figcaption>
    </figure>
    <p class="patch-memory">数组前 {{ grid.valid }} 行装图块，随后 {{ maximum - grid.valid }} 行补齐。</p>
    <label class="patch-slider">查看数组第 {{ slot }} 行<input v-model.number="slot" type="range" min="1" :max="maximum" step="1"></label>
    <div class="patch-jumps">
      <button type="button" @click="slot = grid.valid">最后一个图块</button>
      <button type="button" :disabled="grid.valid === maximum" @click="slot = grid.valid + 1">第一行补齐</button>
    </div>
    <p class="patch-address" aria-live="polite">第 {{ slot }} 行对应{{ address }}。</p>
  </section>
</template>

<style scoped>
.patch-budget { border:1px solid var(--vp-c-divider); border-radius:.5rem; padding:clamp(.7rem,2vw,1.2rem); }
.patch-inputs { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr)); gap:.7rem; }
.patch-budget label { display:grid; gap:.2em; font-weight:600; min-width:0; }
.patch-budget select { appearance:auto; width:100%; min-width:0; font:inherit; padding:.2em; border:1px solid var(--vp-c-divider); border-radius:.25rem; background:var(--vp-c-bg); }
.patch-budget figure { margin:1em 0; }
.patch-grid { margin-inline:auto; max-width:27rem; border:1px solid var(--vp-c-brand-1); background-color:var(--vp-c-brand-soft); background-image:linear-gradient(to right,var(--vp-c-brand-1) 1px,transparent 1px),linear-gradient(to bottom,var(--vp-c-brand-1) 1px,transparent 1px); }
.patch-budget figcaption { color:var(--vp-c-text-2); margin-top:.45em; }
.patch-slider input { width:100%; accent-color:var(--vp-c-brand-1); }
.patch-jumps { display:flex; flex-wrap:wrap; gap:.5em; margin-block:.6em; }
.patch-jumps button { border:1px solid var(--vp-c-divider); border-radius:.3rem; padding:.2em .55em; }
.patch-jumps button:disabled { opacity:.55; cursor:default; }
.patch-address { border-left:3px solid var(--vp-c-brand-1); padding-inline-start:.65em; }
</style>
