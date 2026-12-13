<script setup>
import { computed, ref } from 'vue'
import data from '../data/optimizer-objects.json'
import { inspectUpdate } from '../utils/optimizer-objects.mjs'

const steps = [
  ['保留原矩阵', '沿用第一步的矩阵和优化器。B 已经学过一步，A 现在也有梯度。'],
  ['换矩阵，留旧优化器', '模型在用新的 A 和 B，优化器仍握着原来的矩阵。看 B，梯度有值，更新量却是零。'],
  ['换矩阵，重建优化器', '新矩阵和上个选项完全相同。这次优化器拿到了它们，B 的数值变了。']
]
const names = ['q','k','v','o']
const which = ref(1)
const layer = ref(0)
const proj = ref('q')
const result = computed(() => inspectUpdate(data.trials[which.value], layer.value, proj.value))
</script>

<template>
  <section class="study opt-objects" aria-label="核对适配器矩阵和优化器登记">
    <div class="choices" role="group" aria-label="完成第一步以后">
      <button v-for="([name],i) in steps" :key="i" :aria-pressed="i === which"
              @click="which = i">{{ name }}</button>
    </div>
    <div class="all" aria-live="polite" aria-atomic="true">
      <div class="quiet">全部 16 个矩阵中</div>
      <div class="metrics">
        <div><span>优化器已登记</span><b>{{ result.tracked }}</b></div>
        <div><span>梯度非零</span><b>{{ result.nonzero }}</b></div>
        <div><span>数值有变化</span><b>{{ result.updated }}</b></div>
      </div>
    </div>
    <div class="controls">
      <div role="group" aria-label="选择层">
        <button v-for="n in [0,1]" :key="n" :aria-pressed="layer === n"
                @click="layer = n">第{{ n+1 }}层</button>
      </div>
      <div role="group" aria-label="选择注意力投影">
        <button v-for="name in names" :key="name" :aria-pressed="proj === name"
                @click="proj = name">{{ name.toUpperCase() }}</button>
      </div>
    </div>
    <div class="matrices" aria-live="polite" aria-atomic="true">
      <div v-for="item in result.pair" :key="item.label" class="matrix">
        <div class="kv"><b>{{ item.label }} 矩阵</b><span class="size">{{ item.size }}</span></div>
        <div class="kv"><span>优化器</span><strong class="owner">{{ item.tracked ? '已登记' : '未登记' }}</strong></div>
        <div class="kv"><span>最大梯度</span><span class="grad">{{ item.gradient }}</span></div>
        <div class="kv"><span>最大改动</span><b class="change">{{ item.change }}</b></div>
      </div>
    </div>
    <div class="result">{{ steps[which][1] }}</div>
    <div class="quiet foot">梯度和改动都取绝对值的最大值。尺寸按行数 × 列数写。切换选项只查看已记录的同一步。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.opt-objects { --mark:#175970; --wash:#eaf3f8; }
.dark .opt-objects { --mark:#99d9f4; --wash:#152f3b; }
.choices,.controls,.controls > div { display:flex; align-items:center; flex-wrap:wrap; gap:.4em; }
.opt-objects button { min-width:44px; min-height:44px; font-size:.9em; padding:.37em .55em; }
.opt-objects button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--mark); border-color:transparent; }
.all { margin:1em 0; }
.metrics,.matrices { display:grid; gap:.5em; }
.metrics { grid-template-columns:repeat(3,1fr); margin-top:.25em; }
.metrics > div { padding:.35em .5em; border-radius:.25em; background:var(--wash); }
.metrics span { font-size:.9em; }
.metrics b { display:block; font-size:1.38em; color:var(--mark); }
.controls { justify-content:space-between; }
.matrices { grid-template-columns:1fr 1fr; margin-top:.7em; }
.matrix { min-width:0; padding:.55em .65em; border:1px solid var(--vp-c-divider); border-radius:.32em; }
.matrix .kv { gap:.05em .4em; font-size:.9em; }
.kv:first-child { font-size:1em; border-bottom:1px solid var(--vp-c-divider); margin-bottom:.3em; padding-bottom:.2em; }
.owner,.change { color:var(--mark); }
.size { color:var(--vp-c-text-2); }
.result { border-left:.2em solid var(--mark); }
.foot { margin-top:.5em; font-size:.85em; }
@container (max-width:32rem) {
  .choices, .metrics, .matrices { display:grid; grid-template-columns:1fr; gap:.32em; }
  .metrics > div { display:flex; align-items:center; justify-content:space-between; padding:.15em .6em; }
  .metrics b { font-size:1.1em; }
  .controls > div { gap:.25em; }
}
</style>
