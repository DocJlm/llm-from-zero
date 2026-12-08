<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { withBase } from 'vitepress'

const split = ref('combination_holdout')
const row = ref(0)
const variant = ref('mode')
const data = shallowRef(null)
const error = ref('')
const surface = ref(null)
const ready = ref(false)
const group = computed(() => data.value?.[split.value])
const keys = computed(() => ['input', 'AE-mode', 'KL-' + variant.value, 'VQ-mode'])
const labels = ['原图', '普通 AE', 'KL', 'VQ']
const cache = new Map()
const src = file => withBase('/labs/first-reconstruction/' + file)
let generation = 0

watch(split, () => { row.value = 0 }, {flush:'sync'})
function getImage(file) {
  if (!cache.has(file)) {
    cache.set(file, new Promise((resolve,reject) => {
      const im = new Image()
      im.onload = () => resolve(im)
      im.onerror = () => { cache.delete(file); reject(new Error(file)) }
      im.src = src(file)
    }))
  }
  return cache.get(file)
}
async function paint() {
  const token = ++generation
  ready.value = false
  if (!group.value) return
  try {
    const entries = keys.value.map(key => group.value.images[key])
    const slot = row.value
    const images = await Promise.all(entries.map(entry => getImage(entry.file)))
    await nextTick()
    if (token !== generation || !surface.value) return
    const canvases = surface.value.querySelectorAll('canvas')
    for (let i=0; i<images.length; i++) {
      const cols = entries[i].cols
      const ctx = canvases[i].getContext('2d')
      ctx.drawImage(images[i], 32*(slot%cols), 32*Math.floor(slot/cols), 32,32, 0,0,32,32)
    }
    error.value = ''
    ready.value = true
  } catch (e) {
    if (token === generation) error.value = '图像读取失败 · ' + e.message
  }
}
function decimal(value) { return value == null ? '缺失' : value.toFixed(6) }
watch([group,row,variant], paint, {flush:'post'})
onMounted(async () => {
  try {
    const result = await fetch(src('lesson.json'))
    if (!result.ok) throw Error(String(result.status))
    data.value = await result.json()
  } catch (e) { error.value = '实验记录读取失败 · ' + e.message }
})
onBeforeUnmount(() => { generation++; cache.clear() })
</script>

<template>
<section ref="surface" class="first-reconstruction" aria-label="三种自编码器的重建比较">
  <p v-if="error" role="status">{{ error }}</p>
  <template v-if="group">
    <div class="controls">
      <label>数据划分<select v-model="split"><option value="train">训练集</option><option value="dev">开发集</option><option value="combination_holdout">组合留出集</option></select></label>
      <label>KL 解码输入<select v-model="variant"><option value="mode">后验均值</option><option v-for="i in 4" :key="i" :value="'draw'+(i-1)">后验抽样 {{ i }}</option></select></label>
      <label>图像行号 {{ row }} / {{ group.rows.length-1 }}<input v-model.number="row" type="range" aria-label="图像行号" :max="group.rows.length-1" min="0" step="1"></label>
    </div>
    <p>原图编号 <code>{{ group.rows[row] }}</code>。损失按 0 到 1 的颜色尺度计算。</p>
    <div class="pictures" :data-rendered="ready ? split+'-'+row+'-'+variant : ''">
      <figure v-for="(key,i) in keys" :key="i">
        <figcaption>{{ labels[i] }}</figcaption>
        <canvas width="32" height="32" role="img" :aria-label="labels[i]+'，图像行号 '+row" :style="{visibility:ready?'visible':'hidden'}"></canvas>
        <template v-if="i">
          <p>全图 {{ decimal(group.images[key].scores[row].full) }}<br>细线 {{ decimal(group.images[key].scores[row].stripe) }}</p>
          <p>模板{{ group.images[key].scores[row].accepted?'通过':'未通过' }}</p>
        </template>
      </figure>
    </div>
    <details><summary>查看本划分的完整计数</summary>
      <table><thead><tr><th>重建方式</th><th>模板通过</th><th>细线位置正确</th></tr></thead><tbody>
      <tr v-for="(key,i) in keys.slice(1)" :key="key"><td>{{ labels[i+1] }}</td><td>{{ group.summary[key].accepted }} / {{ group.rows.length }}</td><td>{{ group.summary[key].detail }} / {{ group.rows.length }}</td></tr>
      </tbody></table>
    </details>
  </template>
  <p v-else-if="!error" role="status">正在读取重建记录</p>
</section>
</template>

<style scoped>
.first-reconstruction{border:1px solid var(--vp-c-divider);padding:1rem;border-radius:.5rem;margin:1rem 0}
.controls{display:flex;gap:.6rem 1rem;flex-wrap:wrap;align-items:end}
.controls label{display:grid;gap:.25rem;font-weight:600}
.controls select{color:var(--vp-c-text-1);background:var(--vp-c-bg-soft);border:1px solid var(--vp-c-divider);border-radius:.25rem;padding:.25rem .5rem}
.pictures{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.6rem}
figure{margin:0}figcaption{font-weight:600}canvas{width:100%;max-width:144px;height:auto;image-rendering:pixelated}
figure p{font-size:.83rem;line-height:1.45;margin:.35rem 0}
details{margin-top:.6rem}
@media(max-width:540px){.pictures{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
