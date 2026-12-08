<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const data = shallowRef(null)
const error = ref('')
const route = ref('PIX')
const cid = ref('c0s0p0')
const samplingSeed = ref('11')
const routes = {PIX:'原图像素', AE:'普通 AE', KL:'KL', VQ:'VQ'}
const modes = computed(() => samplingSeed.value === '11'
  ? {untrained:'初始网络，64 步，强度 1', long:'训练后，64 步，强度 1',
      short:'训练后，16 步，强度 1', guided:'训练后，16 步，强度 3'}
  : {short22:'训练后，16 步，强度 1', guided22:'训练后，16 步，强度 3'})
const condition = computed(() => data.value?.conditions.find(c => c.id === cid.value))
const methods = computed(() => data.value?.routes[route.value])
const asset = file => withBase('/labs/conditional-ddim/' + file)
onMounted(async () => {
  try {
    const response = await fetch(asset('lesson.json'))
    if (!response.ok) throw new Error(String(response.status))
    data.value = await response.json()
  } catch (e) { error.value = '读取采样记录失败（' + e.message + '）' }
})
</script>

<template>
<section class="conditional-ddim" aria-label="同起点条件采样比较" :data-route="route" :data-condition="cid" :data-seed="samplingSeed">
  <div v-if="data">
    <div class="controls">
      <label>生成路线<select v-model="route"><option v-for="(label,id) in routes" :key="id" :value="id">{{ label }}</option></select></label>
      <label>采样种子<select v-model="samplingSeed"><option value="11">11</option><option value="22">22</option></select></label>
      <label>请求条件<select v-model="cid"><option v-for="c in data.conditions" :key="c.id" :value="c.id">{{ c.label }}（{{ c.source }}）</option></select></label>
    </div>
    <figure class="target">
      <figcaption>满足这个请求的四种模板</figcaption>
      <img :src="asset(cid+'-target.png')" width="128" height="32" :alt="condition.label+'的四种合法变体'">
    </figure>
    <div class="pictures">
      <figure v-for="(label,mode) in modes" :key="mode">
        <figcaption>{{ label }}</figcaption>
        <img :src="asset(methods[mode].job+'-'+cid+'.png')" width="128" height="32" :alt="routes[route]+'，'+condition.label+'，'+label+'，本条件前四个输出'">
      </figure>
    </div>
    <table>
      <caption>{{ condition.label }} · 每种设置共生成 128 张</caption>
      <thead><tr><th scope="col">设置</th><th scope="col">最近模板符合请求</th><th scope="col">模板接受</th><th scope="col">接受且符合请求</th><th scope="col">目标变体覆盖</th><th scope="col">总变差距离</th></tr></thead>
      <tbody><tr v-for="(label,mode) in modes" :key="mode">
        <th scope="row">{{ label }}</th><td>{{ methods[mode].cells[cid].nearest_match }}</td>
        <td>{{ methods[mode].cells[cid].accepted }}</td><td>{{ methods[mode].cells[cid].matched }}</td>
        <td>{{ methods[mode].cells[cid].coverage }} / {{ methods[mode].cells[cid].support }}</td>
        <td>{{ methods[mode].cells[cid].tv.toFixed(4) }}</td>
      </tr></tbody>
    </table>
    <details><summary>查看这条路线在全部 24 种请求上的计数</summary>
      <table><caption>每种设置共生成 3,072 张</caption><thead><tr><th scope="col">设置</th><th scope="col">最近模板符合请求</th><th scope="col">模板接受</th><th scope="col">接受且符合请求</th></tr></thead>
        <tbody><tr v-for="(label,mode) in modes" :key="mode"><th scope="row">{{ label }}</th>
          <td>{{ methods[mode].nearest_match }}</td><td>{{ methods[mode].accepted }}</td><td>{{ methods[mode].matched }}</td>
        </tr></tbody>
      </table>
    </details>
  </div>
  <p v-else role="status">{{ error || '正在读取条件与采样结果' }}</p>
</section>
</template>

<style scoped>
.conditional-ddim {margin:1rem 0}
.controls {display:flex;gap:.7rem 1.2rem;flex-wrap:wrap}
label {display:grid;gap:.25rem;font-weight:600}
select {padding:.3rem .5rem;border:1px solid var(--vp-c-divider);border-radius:.3rem;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
figure {margin:.8rem 0} figcaption,caption {font-size:.9rem;text-align:left}
figure img {width:100%;max-width:288px;height:auto;image-rendering:pixelated}
.target img {max-width:200px}
.pictures {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 1.1rem}
table {font-variant-numeric:tabular-nums} td {white-space:nowrap}
@media(max-width:600px){.pictures {grid-template-columns:minmax(0,1fr)}}
</style>
