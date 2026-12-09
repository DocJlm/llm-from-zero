<script setup>
import { computed, onMounted, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'

const rows = shallowRef(null)
const error = ref(false)
const mode = ref('fresh_adam')
const step = ref(8)
const options = {
  fresh_adam: '清空 Adam 状态',
  fresh_noise: '加噪随机流回到起点',
  reset_ema: '用原始权重覆盖 EMA',
  restore: '完整恢复'
}
const fields = [
  ['target', '目标噪声'], ['loss_hex', '损失'], ['gradient', '梯度'],
  ['weights', '原始权重'], ['adam', 'Adam 状态'], ['ema', 'EMA']
]
const trial = computed(() => rows.value?.[mode.value])
const first = computed(() => rows.value?.restore[step.value-8])
const current = computed(() => trial.value?.[step.value-8])
const changed = computed(() => fields.filter(([id]) => first.value[id] !== current.value[id]).map(pair => pair[1]))
const numbers = Array.from({length:13},(_,i) => i+8)
function differs (id,index) {
  return trial.value[index][id] !== rows.value.restore[index][id]
}
function reset () { mode.value = 'fresh_adam'; step.value = 8 }

onMounted(async () => {
  try {
    const response = await fetch(withBase('/labs/dit-resume/traces.json'))
    if (!response.ok) throw new Error(String(response.status))
    const { records } = await response.json()
    if (Object.keys(options).some(id => records[id]?.length !== 13)) throw new Error('Missing steps')
    rows.value = records
  } catch { error.value = true }
})
</script>

<template>
  <section class="dit-resume" aria-label="从第七步恢复训练的对照实验">
    <header><strong>从哪一步开始不一样？</strong><button class="reset" type="button" @click="reset">复位</button></header>
    <template v-if="rows">
      <label class="mode">恢复方式
        <select v-model="mode">
          <option v-for="(label,id) in options" :key="id" :value="id">{{ label }}</option>
        </select>
      </label>
      <p class="legend">与完整恢复逐步对照。圆点表示相同，斜线表示不同。</p>
      <div class="matrix" role="table" aria-label="第 8 至 20 步的逐项比较">
        <div role="row">
          <span role="columnheader">步号</span>
          <b v-for="n in numbers" :key="n" role="columnheader" :class="{ selected: step===n }">{{ n }}</b>
        </div>
        <div v-for="([key,label],j) in fields" :key="key" role="row" :class="{ after: j===3 }">
          <span role="rowheader">{{ label }}</span>
          <i v-for="(n,i) in numbers" :key="n" role="cell"
            :aria-label="'第'+n+'步'+label+(differs(key,i)?'不同':'相同')"
            :class="{ different: differs(key,i), selected: step===n }">{{ differs(key,i)?'╱':'·' }}</i>
        </div>
      </div>
      <div class="picker">
        <button type="button" :disabled="step===8" aria-label="上一步" @click="step--">−</button>
        <input v-model.number="step" type="range" aria-label="查看更新步号" min="8" max="20" step="1">
        <button type="button" :disabled="step===20" aria-label="下一步" @click="step++">+</button>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div class="numbers">
          <span>完整恢复的损失<strong>{{ first.loss.toFixed(9) }}</strong></span>
          <span>所选方式的损失<strong>{{ current.loss.toFixed(9) }}</strong></span>
        </div>
        <p class="verdict">第 {{ step }} 步，{{ changed.length ? changed.join('、')+'与完整恢复不同。' : '六项都与完整恢复相同。' }}</p>
      </div>
      <p class="note">上三行在更新前比较，下三行在更新后比较。显示的损失取九位小数，判断使用原始数值和完整数组摘要。</p>
    </template>
    <p v-else role="status">{{ error ? '读取失败，请下载下方实验包查看记录。' : '正在读取第 8 到 20 步的记录…' }}</p>
  </section>
</template>

<style scoped>
.dit-resume { --ink:#115b99; --diff:#934317; --paper:#fce6d7; --wash:#e0effc; margin:1.75rem 0; padding:1.25rem; border:1px solid var(--vp-c-divider); border-top:3px solid var(--ink); border-radius:6px; background:var(--vp-c-bg-soft); font-size:.9rem; }
.dark .dit-resume { --ink:#8ccaff; --diff:#ffc59e; --paper:#462c21; --wash:#18334b; }
header,.mode,.picker,.numbers { display:flex; align-items:center; gap:.75rem; }
header { justify-content:space-between; font-size:1.08rem; }
button,select,input { min-height:44px; cursor:pointer; }
button { min-width:44px; color:var(--ink); }
button:disabled { opacity:.42; cursor:default; }
select,.picker button { background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:4px; padding:.4rem; }
.mode { flex-wrap:wrap; margin:.6rem 0; }
select { min-width:0; flex:1; padding-inline:.75rem 1.5rem; font:inherit; color:inherit; }
.reset,.legend,.note,.numbers { font-size:.82rem; }
.legend,.note,.numbers { color:var(--vp-c-text-2); }
.matrix { display:grid; gap:3px; font-size:.8rem; font-variant-numeric:tabular-nums; }
.matrix [role="row"] { display:grid; grid-template-columns:5rem repeat(13,minmax(0,1fr)); gap:2px; align-items:center; }
.matrix span { line-height:1.2; }
.matrix .after { margin-top:4px; padding-top:7px; border-top:1px solid var(--vp-c-divider); }
.matrix i,.matrix b { text-align:center; line-height:1.65rem; border-radius:2px; }
.matrix b { font-family:var(--vp-font-family-mono); font-weight:500; }
.matrix i { font-size:1.2rem; background:var(--vp-c-bg); font-style:normal; color:var(--vp-c-text-2); }
.matrix .different { background:var(--paper); color:var(--diff); font-size:.8rem; font-weight:650; }
.matrix .selected { box-shadow:inset 0 0 0 2px var(--ink); }
.matrix b.selected { background:var(--ink); color:var(--vp-c-bg); }
.picker { margin:1rem 0; }
.picker input { flex:1; min-width:0; accent-color:var(--ink); }
.picker button { font-size:1.25rem; }
:is(input,button,select):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.numbers { flex-wrap:wrap; }
.numbers span { flex:1 1 110px; }
.numbers strong { display:block; color:var(--vp-c-text-1); font:600 1rem/1.75 var(--vp-font-family-mono); }
.verdict { padding:.75rem; border-left:3px solid var(--ink); background:var(--wash); }
.dit-resume .note { margin-bottom:0; }
@media(max-width:580px){
  .dit-resume { padding:.75rem; }
  .dit-resume .note { margin-inline-end:3rem; }
  .matrix [role="row"] { grid-template-columns:4rem repeat(13,minmax(0,1fr)); gap:1px; }
  .matrix span { font-size:.72rem; }
  .matrix b { font-size:.68rem; }
  .matrix .different { font-size:.65rem; }
  .matrix .selected { box-shadow:inset 0 0 0 1.5px var(--ink); }
  .numbers strong { font-size:.86rem; }
  .mode { font-size:.83rem; }
}
</style>
