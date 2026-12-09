<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const data = shallowRef(null)
const seed = ref(101)
const head = ref(false)
const mod = ref(false)
const round = ref(1)
const failure = ref(false)
const base = 'D64-L4-P2'
const model = computed(() => base + (mod.value && head.value ? '-random-both' : mod.value ? '-random-mod' : head.value ? '-random-head' : ''))
const series = computed(() => data.value?.records.find(r => r.seed === seed.value && r.model === model.value))
const step = computed(() => series.value?.steps[round.value-1])
const fields = [
  ['head','输出头'], ['patch','切块投影'], ['attn_gate','注意力门'], ['qkv','QKV 投影'],
  ['mlp_gate','前馈门'], ['mlp','前馈第一层']
]
const ordered = computed(() => {
  const names = series.value.steps[2].nonzero_names
  const rank = name => name.startsWith('final.head.') ? 0 : name.startsWith('patch.') ? 1 :
    name.startsWith('final.modulation.') ? 2 : name.includes('.modulation.') ? 3 : 4
  return [...names].sort((a,b) => rank(a)-rank(b))
})
const explain = computed(() => {
  const g = step.value.gradients
  if (g.attn_gate === 0) return '输出头的权重仍为零，传回第一块的梯度为零。'
  if (g.qkv === 0) return '门控权重已经收到梯度。此时门值仍为零，QKV 投影还没有收到非零梯度。'
  return '注意力门和 QKV 投影都收到了非零梯度。可以切换初始化，比较它们最早在哪一轮出现。'
})
function reset () {
  seed.value = 101
  head.value = mod.value = false
  round.value = 1
}
onMounted(async () => {
  try {
    const r = await fetch(withBase('/labs/dit-gradients/gradients.json'))
    if (!r.ok) throw new Error(String(r.status))
    const rows = await r.json()
    if (rows.records.length !== 12) throw new Error('Incomplete data')
    data.value = rows
  } catch {
    failure.value = true
  }
})
</script>

<template>
  <section class="dit-probe" aria-label="四种初始化下的真实梯度">
    <header>
      <strong>哪些参数先收到梯度？</strong>
      <button type="button" class="reset" @click="reset">复位</button>
    </header>
    <template v-if="series">
      <div class="controls">
        <label>初始化种子
          <select v-model.number="seed"><option v-for="s in [101,202,303]" :key="s" :value="s">{{ s }}</option></select>
        </label>
        <label><input v-model="head" type="checkbox">随机输出头</label>
        <label><input v-model="mod" type="checkbox">随机块调制</label>
      </div>
      <p class="note">每格代表一个参数张量。实心格表示至少一个元素的梯度非零。选一行查看裁剪前的读数。</p>
      <div class="rows" role="group" aria-label="选择反向传播轮次">
        <button v-for="s in series.steps" :key="s.backward" type="button" :aria-pressed="round === s.backward"
          :aria-label="'第' + s.backward + '轮，' + s.nonzero + '个张量非零'" @click="round=s.backward">
          <span>第 {{ s.backward }} 轮</span>
          <span class="strip" aria-hidden="true">
            <i v-for="name in ordered" :key="name" :class="{ live: s.nonzero_names.includes(name) }" :title="name"></i>
          </span>
          <span class="count">{{ s.nonzero }} / 54</span>
        </button>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <p class="reading">第 {{ round }} 轮 · 已更新 {{ step.updates_before }} 次</p>
        <dl>
          <div v-for="[key,title] in fields" :key="key">
            <dt>{{ title }}</dt>
            <dd :data-name="key" :class="{ zero: !step.gradients[key] }">{{ step.gradients[key] === 0 ? '0' : step.gradients[key].toExponential(4) }}</dd>
          </div>
        </dl>
        <p class="why">{{ explain }}</p>
      </div>
      <details>
        <summary>查看这 {{ step.nonzero }} 个张量的名称</summary>
        <ol><li v-for="name in step.nonzero_names" :key="name">{{ name }}</li></ol>
      </details>
    </template>
    <p v-else role="status">{{ failure ? '记录读取失败，请重新加载或下载下方实验包。' : '正在读取实验记录…' }}</p>
  </section>
</template>

<style scoped>
.dit-probe { --ink: #105c9b; --wash: #e5f2fd; --line: var(--vp-c-divider); margin: 1.75rem 0; padding: 1.25rem; border: 1px solid var(--line); border-top: 3px solid var(--ink); border-radius: 6px; background: var(--vp-c-bg-soft); font-size: .9rem; }
.dark .dit-probe { --ink: #8acaff; --wash: #17334b; }
header, .controls, label { display:flex; align-items:center; gap:.5rem; }
header { justify-content:space-between; font-size:1.1rem; }
button, select, label, summary { min-height:44px; cursor:pointer; }
button, select { color:inherit; border-radius:4px; }
select { border:1px solid var(--line); background:var(--vp-c-bg); padding:.35rem .7rem; }
input { width:17px; height:17px; accent-color:var(--ink); }
:is(button,select,input,summary):focus-visible { outline:2px solid var(--ink); outline-offset:3px; }
.reset { font-size:.85rem; padding:0 .5rem; color:var(--ink); }
.controls { flex-wrap:wrap; column-gap:1.4rem; padding:.7rem 0; border-bottom:1px solid var(--line); }
.note, dt, summary { font-size:.83rem; color:var(--vp-c-text-2); }
.rows { display:grid; gap:.3rem; }
.rows button { display:grid; grid-template-columns:3.5rem minmax(0,1fr) 4rem; align-items:center; gap:.5rem; text-align:left; padding:.65rem; background:var(--vp-c-bg); border:1px solid var(--line); }
.rows button[aria-pressed=true], .rows button:hover { border-color:var(--ink); }
.rows button[aria-pressed=true] { background:var(--wash); font-weight:650; }
.strip { display:grid; grid-template-columns:repeat(27,1fr); gap:2px; }
.strip i { height:10px; border:1px solid var(--vp-c-text-3); background:var(--vp-c-bg); }
.strip .live { background:var(--ink); border-color:var(--ink); }
.count, dd, li { font-family:var(--vp-font-family-mono); }
.count { text-align:right; font-size:.82rem; }
.reading { font-weight:650; }
dl { margin:0; display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.85rem .5rem; }
dd { margin:0; font-size:.95rem; font-weight:600; color:var(--ink); font-variant-numeric:tabular-nums; }
.zero { color:var(--vp-c-text-2); }
.why { padding:.7rem .9rem; border-left:3px solid var(--ink); background:var(--wash); }
summary { padding:.55rem 0; }
ol { font-size:.78rem; overflow-wrap:anywhere; max-height:16rem; overflow:auto; }
@media(max-width:620px) {
  .dit-probe { padding:.85rem; }
  .controls { column-gap:1rem; row-gap:.1rem; }
  label:first-child { width:100%; }
  .rows button { padding:.55rem .4rem; gap:.35rem; grid-template-columns:3rem minmax(0,1fr) 3.7rem; font-size:.8rem; }
  .strip { grid-template-columns:repeat(18,1fr); }
  dl { grid-template-columns:repeat(2,minmax(0,1fr)); }
  dd { font-size:.86rem; }
}
</style>
