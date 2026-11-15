<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { withBase } from 'vitepress'
import lesson from '../../../../research/first-edition-review/part16-denoising-record/lesson.json'

const task = ref('B2')
const model = ref('101')
const sampler = ref('ddpm256')
const sampling = ref(11)
const split = ref('test')
const index = ref(0)
const samplerName = { ddpm256: 'DDPM 256 步', ddim64: 'DDIM 64 步', ddim16: 'DDIM 16 步' }
const row = computed(() => lesson.samples.find(item =>
  item.task === task.value && item.model === model.value && item.sampler === sampler.value && item.seed === sampling.value))
const trained = computed(() => lesson.tasks[task.value].seeds[model.value])
const canvas = ref(null)
const sample = shallowRef(null)
const message = ref('')
const centers = [-1, 0, 1].flatMap(x => [-1, 0, 1].filter(y => x !== 0 || y !== 0).map(y => [x, y]))
const path = name => withBase('/labs/learned-denoising/' + name)
let active = false
let generation = 0
let controller
let inventory
watch(model, () => {
  if (model.value === 'initial') {
    sampler.value = 'ddim64'
    sampling.value = 11
  }
}, { flush: 'sync' })

async function get(file, signal) {
  const result = await fetch(path(file), { signal })
  if (!result.ok) throw Error('HTTP ' + result.status)
  return result
}
async function load() {
  if (!active || !row.value) return
  const ticket = ++generation
  controller?.abort()
  controller = new AbortController()
  const signal = controller.signal
  const id = row.value.id
  index.value = 0
  sample.value = null
  message.value = '正在读取本组采样点'
  try {
    if (!inventory) inventory = await (await get('media.json', signal)).json()
    if (ticket !== generation) return
    const info = inventory.find(entry => entry.id === id)
    if (!info) throw Error('找不到本组数据')
    const binary = await (await get(id + '.f32', signal)).arrayBuffer()
    if (ticket !== generation) return
    if (binary.byteLength !== info.bytes) throw Error('数据长度与记录不符')
    const view = new DataView(binary)
    const values = new Float32Array(binary.byteLength / 4)
    for (let i = 0; i < values.length; i++) values[i] = view.getFloat32(i*4, true)
    const details = task.value === 'B2' ? await (await get(id+'.json', signal)).json() : null
    if (ticket !== generation) return
    sample.value = { info, values, details }
    message.value = ''
    await nextTick()
    paint()
  } catch (e) {
    if (ticket === generation) message.value = '读取失败 · ' + e.message
  }
}
const point = computed(() => {
  if (task.value !== 'B1' || !sample.value) return null
  const x = sample.value.values[2*index.value]
  const y = sample.value.values[2*index.value+1]
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null
  const distances = centers.map(([cx,cy]) => Math.hypot(x-cx,y-cy))
  const distance = Math.min(...distances)
  return { x, y, center: centers[distances.indexOf(distance)], distance }
})
const stripe = computed(() => sample.value?.details?.[index.value])
const printable = value => Number.isFinite(value) ? value.toFixed(4) : '无有限值'

function paint() {
  if (!canvas.value || !sample.value) return
  const ctx = canvas.value.getContext('2d')
  const { values } = sample.value
  if (task.value === 'B2') {
    const image = ctx.createImageData(16,16)
    for (let i=0; i<256; i++) {
      const v = values[index.value*256+i]
      const gray = Math.round(127.5*(1+Math.min(1,Math.max(-1,v))))
      image.data.set([gray,gray,gray,255],4*i)
    }
    ctx.putImageData(image,0,0)
    return
  }
  const size=320, scale=size/3.3
  const X=x=>(x+1.65)*scale
  const Y=y=>(1.65-y)*scale
  ctx.fillStyle='#fcfbf8'
  ctx.fillRect(0,0,size,size)
  ctx.strokeStyle='#8e9c9d'
  ctx.lineWidth=1
  for (const [x,y] of centers) {
    ctx.beginPath(); ctx.arc(X(x),Y(y),.35*scale,0,2*Math.PI); ctx.stroke()
  }
  for (let i=0; i<values.length; i+=2) {
    const x=values[i], y=values[i+1]
    if (!Number.isFinite(x) || !Number.isFinite(y)) continue
    ctx.fillStyle=centers.some(([cx,cy])=>(x-cx)**2+(y-cy)**2<=.35**2) ? '#23607aac' : '#ac462caf'
    ctx.fillRect(X(x)-1,Y(y)-1,2,2)
  }
  if (point.value) {
    ctx.beginPath(); ctx.strokeStyle='#101510'; ctx.lineWidth=2
    ctx.arc(X(point.value.x),Y(point.value.y),5,0,2*Math.PI); ctx.stroke()
  }
}
watch(row,load)
watch(index,paint,{flush:'post'})
onMounted(()=>{ active=true; load() })
onBeforeUnmount(()=>{ active=false; generation++; controller?.abort() })
</script>

<template>
<section class="denoise-lab" aria-label="学习去噪器的真实样本和测试误差">
  <div class="settings">
    <label>生成任务<select v-model="task"><option value="B1">八峰点</option><option value="B2">灰度条纹</option></select></label>
    <label>模型权重<select v-model="model"><option v-for="s in ['101','202','303']" :key="s" :value="s">EMA · 种子 {{ s }}</option><option value="initial">未训练 · 种子 101</option></select></label>
    <label>采样方式<select v-model="sampler" :disabled="model==='initial'"><option v-for="(label,key) in samplerName" :key="key" :value="key">{{ label }}</option></select></label>
    <label>采样种子<select v-model.number="sampling" :disabled="model==='initial'"><option :value="11">11</option><option :value="22">22</option></select></label>
  </div>
  <template v-if="row">
    <p class="totals">通过几何判据 {{ row.valid }} / {{ row.total }}，覆盖 {{ row.coverage }} / {{ task==='B1'?8:30 }} 个模式，总变差 {{ row.tv.toFixed(4) }}。</p>
    <p role="status" v-if="message">{{ message }}</p>
    <template v-if="sample">
      <div class="example">
        <canvas ref="canvas" :data-job="sample.info.id" :width="task==='B1'?320:16" :height="task==='B1'?320:16" :class="{pixels:task==='B2'}" role="img" :aria-label="task==='B1'?'所有采样点与八个有效圆':'所选样本的原始灰度显示'"></canvas>
        <div>
          <label>样本槽位 {{ index }}<input type="range" aria-label="样本槽位" v-model.number="index" min="0" step="1" :max="sample.info.slots-1"></label>
          <template v-if="task==='B1'">
            <p class="detail" v-if="point">坐标 ({{ printable(point.x) }}, {{ printable(point.y) }})，最近中心 ({{ point.center.join(', ') }})，距离 {{ printable(point.distance) }}。</p>
            <p class="detail" v-else>此槽没有有限坐标。</p>
            <p>两轴均显示 −1.65 到 1.65，本组有 {{ sample.info.outside_display }} 个槽在图外或无有限值。半径为 0.35。</p>
          </template>
          <template v-else-if="stripe">
            <p class="detail">最佳模板 {{ stripe.best_template < 0 ? '未知' : (stripe.best_template < 15 ? '横条' : '竖条') + '，起始位置 ' + (stripe.best_template % 15) }}。拟合亮度 {{ printable(stripe.amplitude) }}，均方根误差 {{ printable(stripe.rmse) }}，与次优模板的误差差 {{ printable(stripe.margin) }}。</p>
            <p>本槽{{ stripe.assignment===30?'未通过':'通过' }}判据。滑块依次显示前 64 个原始槽，统计使用全部 {{ row.total }} 张。</p>
          </template>
        </div>
      </div>
      <details v-if="task==='B2'" class="gallery"><summary>并排查看前 64 张</summary><img :src="path(row.id+'.png')" alt="同一条件下按原始槽位排列的前六十四张条纹样本" width="432" height="432"></details>
    </template>
    <details v-if="trained" class="scores">
      <summary>对照八个时间的噪声预测误差</summary>
      <label>评价划分<select v-model="split"><option value="test">测试集</option><option value="dev">开发集</option></select></label>
      <table><thead><tr><th>数学时间</th><th>预测零</th><th>末步权重</th><th>EMA</th><th v-if="task==='B1'">解析预测</th><th v-if="task==='B1'">EMA 到解析值</th></tr></thead>
        <tbody><tr v-for="r in trained.grid[split]" :key="r.time"><td>{{ r.time }}</td><td>{{ r.zero.toFixed(4) }}</td><td>{{ r.raw.toFixed(4) }}</td><td>{{ r.EMA.toFixed(4) }}</td><td v-if="task==='B1'">{{ r.oracle.toFixed(4) }}</td><td v-if="task==='B1'">{{ r.EMA_to_oracle.toFixed(4) }}</td></tr></tbody></table>
      <p>八个时间等权平均，EMA 的每坐标均方误差为 {{ trained.mean[split].EMA.toFixed(4) }}。</p>
    </details>
  </template>
</section>
</template>

<style scoped>
.denoise-lab{padding:1rem;margin:1rem 0;border:1px solid var(--vp-c-divider);border-radius:.5rem}
.settings{display:flex;align-items:end;gap:.65rem 1rem;flex-wrap:wrap}
label{display:grid;gap:.25rem;font-weight:600}
select{border:1px solid var(--vp-c-divider);border-radius:.25rem;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);padding:.25rem .5rem;width:fit-content;max-width:100%}
.example{display:grid;grid-template-columns:minmax(100px,38%) minmax(0,1fr);gap:1rem;align-items:start}
.example canvas{width:100%;height:auto;background:#fcfbf8;border:1px solid var(--vp-c-divider)}
.example canvas.pixels{image-rendering:pixelated;max-width:160px}
.example p{margin:.5rem 0;font-size:.95rem}
.gallery img{max-width:100%;height:auto;image-rendering:pixelated}
details{margin-top:.8rem}.scores label{margin-top:.6rem}
.scores table{max-width:100%;display:block;overflow-x:auto}
@media (max-width:640px){.example{grid-template-columns:1fr}.example canvas{max-width:220px}}
</style>
