<script setup>
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { withBase } from 'vitepress'

const routes = {
  'M8/linear/full': '八峰 · 线性全程', 'M8/cosine/full': '八峰 · 余弦全程', 'M8/linear/bridge': '八峰 · 线性内部',
  'G/linear/full': '单高斯 · 线性全程', 'G/cosine/full': '单高斯 · 余弦全程', 'G/linear/bridge': '单高斯 · 线性内部'
}
const names = { euler:'Euler', midpoint:'中点法', rk4_3_8:'RK4' }
const route = ref('M8/linear/full'), split = ref('test'), budget = ref(16), method = ref('midpoint')
const record = shallowRef(null), error = ref(false)
const current = computed(() => record.value?.rows.find(x => x.nfe === budget.value && x.method === method.value))
const panels = computed(() => current.value ? [
  { title:names[method.value]+' · '+current.value.steps+' 步', dots:current.value.dots, pin:current.value.actual },
  { title:'RK4 · 256 步参照', dots:record.value.baseline, pin:current.value.fine }
] : [])
const cache = new Map()
let serial = 0

async function fetchPoints () {
  const id = ++serial, selected = route.value, part = split.value
  const key = selected.replaceAll('/', '--')+'--'+part
  error.value = false
  record.value = null
  try {
    if (!cache.has(key)) {
      const response = await fetch(withBase('/labs/flow-points/'+key+'.json'))
      if (!response.ok) throw Error('Missing data')
      const data = await response.json()
      if (data.route !== selected || data.split !== part || data.rows.length !== 10 ||
          data.baseline.length !== 256 || data.rows.some(r => r.dots.length !== 256)) throw Error('Wrong input')
      cache.set(key,data)
    }
    if (serial === id) record.value = cache.get(key)
  } catch { if (serial === id) error.value = true }
}
watch([route,split],fetchPoints)
onMounted(fetchPoints)
function reset () {
  route.value = 'M8/linear/full'
  split.value = 'test'
  method.value = 'midpoint'
  budget.value = 16
}
function changeBudget (n) {
  if (n === 1) method.value = 'euler'
  budget.value = n
}
const x = v => 100 + v * 87 / record.value.extent
const y = v => 100 - v * 87 / record.value.extent
const pair = p => '(' + p.map(t => t.toFixed(3)).join(', ') + ')'
const path = pts => pts.map(p => 'M'+x(p[0]).toFixed(3)+' '+y(p[1]).toFixed(3)+'h0.01').join('')
</script>

<template>
  <section class="flow-points" aria-label="两种终点误差的对照">
    <header><strong>同样的预算，点落在哪里？</strong><button type="button" @click="reset">复位</button></header>
    <div class="pick">
      <label>分布与路径<select v-model="route">
        <option v-for="(label,id) in routes" :key="id" :value="id">{{ label }}</option>
      </select></label>
      <label>集合<select v-model="split"><option value="test">测试集</option><option value="dev">开发集</option></select></label>
    </div>
    <div class="budget" role="group" aria-label="每点速度计算次数">
      <span>每点调用</span>
      <button v-for="n in [1,4,16,64]" :key="n" type="button" :aria-pressed="budget===n" @click="changeBudget(n)">{{ n }}</button>
    </div>
    <div class="methods" role="group" aria-label="求解器">
      <button v-for="(label,id) in names" :key="id" type="button" :aria-pressed="method===id"
        :disabled="budget===1 && id!=='euler'" @click="method=id">{{ label }}</button>
    </div>
    <div v-if="error" role="alert">记录读取失败。<button type="button" @click="fetchPoints">重试</button></div>
    <template v-else-if="current">
      <div class="plots" :data-key="[route,split,budget,method].join('|')">
        <div v-for="(panel,i) in panels" :key="i">
          <div class="name">{{ panel.title }}</div>
          <svg role="img" :aria-label="panel.title+'，最大偏差点坐标 '+pair(panel.pin)" viewBox="0 0 200 200">
            <path d="M13 100H187 M100 13V187" class="axis"/>
            <path d="M56.5 13V187 M143.5 13V187 M13 56.5H187 M13 143.5H187" class="grid"/>
            <path class="dots" :d="path(panel.dots)"/>
            <circle :cx="x(panel.pin[0])" :cy="y(panel.pin[1])" r="6.5" class="ring"/>
          </svg>
          <div class="coords">{{ pair(panel.pin) }}</div>
        </div>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div class="worst">橙圈标出偏差最大的 <b>{{ current.worst }}</b> 号点</div>
        <div class="scores">
          <span>平均距离<b>{{ current.mean.toFixed(6) }}</b></span>
          <span>最大距离<b>{{ current.maximum.toFixed(6) }}</b></span>
          <span>切片 W₂²<b>{{ current.sliced.toFixed(6) }}</b></span>
        </div>
      </div>
      <p class="note">两图画前 256 个编号，另标最大偏差点。中心为零，横纵轴均从 −{{ record.extent }} 到 {{ record.extent }}。数字按全部 {{ record.count }} 个点计算。前两项对照同编号，最后一项对照独立样本。</p>
    </template>
    <p v-else role="status">正在读取坐标…</p>
  </section>
</template>

<style scoped>
.flow-points {
  --ink:#164d80; --dot:#146598; --ref:#15775c; --mark:#b53c08;
  background:var(--vp-c-bg-soft); border:1px solid var(--vp-c-divider); border-top:3px solid var(--ink);
  border-radius:6px; padding:1.2rem; margin:1.7rem 0; font-size:.9rem; line-height:1.6;
}
.dark .flow-points { --ink:#9dd5ff; --dot:#7acaff; --ref:#65d9b9; --mark:#ff9664; }
header,.budget,.methods { display:flex; justify-content:space-between; align-items:center; gap:.5rem; }
header { font-size:1.04rem; }
button,select { min-height:44px; min-width:44px; font:inherit; cursor:pointer; border-radius:4px; }
button { color:var(--ink); }
header button { font-size:.85rem; }
:is(select,button):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.pick,.plots,.scores { display:grid; gap:.75rem; grid-template-columns:minmax(0,1.65fr) minmax(0,1fr); }
.pick { margin:.4rem 0 .8rem; }
select { display:block; width:100%; padding:.3rem .45rem; color:inherit; appearance:auto; margin-top:.2rem; }
.budget button,.methods button,select { background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); }
.methods { margin:.55rem 0 1.1rem; }
.budget span { margin-right:.5rem; }
.budget button,.methods button { flex:1; font-weight:600; }
button[aria-pressed=true] { background:var(--ink); color:var(--vp-c-bg); }
button:disabled { cursor:default; opacity:.4; }
.plots { grid-template-columns:repeat(2,minmax(0,1fr)); text-align:center; color:var(--dot); }
.plots>div+div { color:var(--ref); }
.name { font-weight:650; }
svg { display:block; width:100%; margin:.35rem auto; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); }
.axis,.grid { stroke:var(--vp-c-text-2); stroke-width:.7; opacity:.55; }
.grid { stroke-dasharray:2 3; opacity:.26; }
.dots { stroke:currentColor; stroke-width:3; stroke-linecap:round; fill:none; opacity:.84; }
.ring { stroke:var(--mark); fill:none; stroke-width:2.4; }
.coords,b { font-family:var(--vp-font-family-mono); font-variant-numeric:tabular-nums; }
.coords { font-size:.82rem; }
.worst { text-align:center; color:var(--mark); margin:.6rem 0 1rem; }
.scores { grid-template-columns:repeat(3,1fr); border-top:1px solid var(--vp-c-divider); padding-top:.75rem; }
.scores b { display:block; font-size:1.02rem; }
.flow-points .note { font-size:.82rem; margin:.75rem 0 0; color:var(--vp-c-text-2); }
@media(max-width:580px) {
  .flow-points { padding:.7rem; font-size:.8rem; }
  header { font-size:.93rem; }
  .pick,.scores,.plots,.budget,.methods { gap:.32rem; }
  .budget span { margin-right:.15rem; }
  .scores b { font-size:.8rem; }
  .coords { font-size:.69rem; }
  .flow-points .note { margin-inline-end:3rem; }
}
</style>
