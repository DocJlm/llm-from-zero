<script setup>
import { computed, ref } from 'vue'
import data from '../../../../labs/178-label-channel-pruning/labels.json'

const calibration = ref('horizontal')
const choice = ref('auto')
const sample = ref(0)
const recovered = ref(false)
const pairs = [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]]
const project = (matrix, x) => matrix.map(row => row.reduce((sum, w, j) => sum + w*x[j], 0))
const hidden = (up, x) => project(up,x).map(v => Math.max(0,v)**2)
function predict(down, h) {
  const scores = project(down,h)
  const weights = scores.map(v => Math.exp(v-Math.max(...scores)))
  const total = weights.reduce((a,b) => a+b)
  return weights.map(v => v/total)
}
const teacher = x => predict(data.down,hidden(data.up,x))
const means = computed(() => {
  const batch = data.calibration[calibration.value]
  return data.up.map((_,j) => batch.reduce((sum,x) => sum+hidden(data.up,x)[j],0)/batch.length)
})
const suggested = computed(() => [0,1,2,3].sort((a,b) => means.value[b]-means.value[a] || a-b).slice(0,2).sort())
const keep = computed(() => choice.value === 'auto' ? suggested.value : choice.value.split('/').map(Number))
const up = computed(() => keep.value.map(j => data.up[j]))
const initial = computed(() => data.down.map(row => keep.value.map(j => row[j])))
const updated = computed(() => {
  const gradient = initial.value.map(row => row.map(() => 0))
  for (const x of data.recovery) {
    const h = hidden(up.value,x), p = teacher(x), q = predict(initial.value,h)
    gradient.forEach((row,i) => row.forEach((_,j) => { row[j] += (q[i]-p[i])*h[j]/data.recovery.length }))
  }
  return initial.value.map((row,i) => row.map((v,j) => v-data.learning_rate*gradient[i][j]))
})
const down = computed(() => recovered.value ? updated.value : initial.value)
const input = computed(() => data.validation[sample.value])
const teacherProb = computed(() => teacher(input.value))
const studentProb = computed(() => predict(down.value,hidden(up.value,input.value)))
function averageLoss(cases) {
  return cases.reduce((sum,x) => {
    const q = predict(down.value,hidden(up.value,x))
    return sum + teacher(x).reduce((d,p,i) => d+p*Math.log(p/q[i]),0)
  },0)/cases.length
}
const losses = computed(() => [averageLoss(data.recovery),averageLoss(data.validation)])
const show = v => v.toFixed(6)
</script>

<template>
  <section class="prune-lab" aria-label="标签通道实验">
    <div class="prune-inputs">
      <label>用哪批标签校准
        <select v-model="calibration"><option value="horizontal">横向变化为主</option><option value="vertical">纵向变化为主</option></select>
      </label>
      <label>保留哪些通道
        <select v-model="choice"><option value="auto">按校准结果选</option><option v-for="pair in pairs" :key="pair.join('/')" :value="pair.join('/')">{{ pair.join('、') }}</option></select>
      </label>
      <label>查看哪张验证标签
        <select v-model.number="sample"><option v-for="(_,i) in data.validation" :key="i" :value="i">第 {{ i+1 }} 张</option></select>
      </label>
      <label class="prune-check"><input type="checkbox" v-model="recovered">用六张训练标签更新一步</label>
    </div>
    <p class="prune-selection" aria-live="polite">校准建议 {{ suggested.join('、') }}，当前保留 {{ keep.join('、') }}。</p>
    <p class="prune-sample">横、纵、明暗依次为 {{ input.join('，') }}。</p>
    <table class="prune-prob"><caption>这张验证标签的分拣概率</caption>
      <thead><tr><th scope="col">去向</th><th scope="col">教师</th><th scope="col">学生</th></tr></thead>
      <tbody><tr v-for="(label,i) in data.output_labels" :key="label"><th scope="row">{{ label }}</th><td>{{ show(teacherProb[i]) }}</td><td>{{ show(studentProb[i]) }}</td></tr></tbody>
    </table>
    <dl class="prune-loss"><div v-for="(name,i) in ['六张训练标签平均 KL','五张验证标签平均 KL']" :key="name"><dt>{{ name }}</dt><dd>{{ show(losses[i]) }}</dd></div></dl>
    <details><summary>核对通道均值与保留下来的权重</summary>
      <p class="prune-means">通道 0 至 3 的平均激活依次为 {{ means.map(show).join('，') }}。</p>
      <p>上投影的两行按保留编号排列，每行读取三个特征。</p>
      <ol class="prune-up"><li v-for="(row,i) in up" :key="i">{{ row.map(show).join('，') }}</li></ol>
      <p>下投影每行对应一个去向，两列依次读取保留的两个通道。</p>
      <ol class="prune-down"><li v-for="(row,i) in down" :key="i">{{ row.map(show).join('，') }}</li></ol>
    </details>
  </section>
</template>

<style scoped>
.prune-lab { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; font-variant-numeric: tabular-nums; }
.prune-inputs { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12rem),1fr)); gap: .75rem; }
.prune-inputs label { display: grid; align-content: start; gap: .2rem; }
.prune-inputs select { font: inherit; color: inherit; background: var(--vp-c-bg); width: 100%; padding: .2em; border: 1px solid var(--vp-c-divider); border-radius: .3rem; }
.prune-inputs .prune-check { display: flex; gap: .4rem; align-items: center; }
.prune-selection { font-weight: 600; }
.prune-lab .prune-prob { display: table; width: 100%; }
.prune-prob caption, .prune-prob th { text-align: start; }
.prune-prob :is(td,th) { padding: .25em; }
.prune-loss div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25em; }
.prune-loss dd { margin: 0; }
.prune-lab details { overflow-wrap: anywhere; }
@media (max-width: 540px) {
  .prune-lab .prune-prob, .prune-prob tbody, .prune-prob tbody tr, .prune-prob caption, .prune-prob tbody th { display: block; }
  .prune-prob thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .prune-prob td { display: flex; justify-content: space-between; gap: .3em; white-space: nowrap; }
  .prune-prob td:nth-child(2)::before { content: '教师'; }
  .prune-prob td:nth-child(3)::before { content: '学生'; }
}
</style>
