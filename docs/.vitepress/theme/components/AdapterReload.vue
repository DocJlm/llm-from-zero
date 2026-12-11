<script setup>
import { computed, ref } from 'vue'
import saved from '../data/adapter-reload.json'

const props = defineProps({ mode: { type: String, required: true } })
const titles = { probe: '挑一个能看出差异的输入', trace: '在保存前后核对权重', load: '比较新对象读回的结果' }
const paths = { full: '整层交给新 LoRA 层', adapter: '增量配原基座', wrong: '增量配错误基座', dense: '交给普通线性层' }
const inputs = [[2,-1],[1,0],[0,1],[3,1]]
const point = ref(0)
const zero = ref(false)
const timing = ref(3)
const path = ref('full')
const snapshot = computed(() => saved.aliases[timing.value])
const run = computed(() => saved.runs.find(r => r.fixture === (zero.value ? 'zero' : 'simple')
  && (props.mode === 'probe' ? r.enabled && r.mode === 'eval' : r.id === timing.value)
  && r.path === path.value))
const current = computed(() => inputs[point.value])
const base = computed(() => current.value[0] * 2 - current.value[1])
const addition = computed(() => zero.value ? 0 : current.value[0] + 2 * current.value[1])
const expected = computed(() => run.value.target[point.value][0])
const output = computed(() => run.value.output[point.value][0])
const density = computed(() => {
  const target = run.value.target
  return run.value.output.filter(([v],i) => target[i][0] === v).length
})
</script>

<template>
  <section class="reload" :aria-label="titles[mode]" :data-reload="mode">
    <template v-if="mode==='probe'">
      <div class="prompt">选择一个输入，预测多算一次增量会怎样</div>
      <div class="pick" role="group" aria-label="选取两个输入坐标">
        <button v-for="(x,i) in inputs" type="button" :key="i" :aria-pressed="i===point" @click="point=i">({{ x.join(', ') }})</button>
      </div>
      <label class="toggle"><input v-model="zero" type="checkbox">把 B 置零</label>
      <div aria-live="polite">
        <div class="row"><span>基座</span><b>{{ base }}</b></div>
        <div class="row"><span>一份增量</span><b>{{ addition }}</b></div>
        <div class="duo">
          <div><span>只加一份的目标</span><strong>{{ expected }}</strong></div>
          <div :class="{ issue: expected!==output }"><span>整层读回的实测</span><strong>{{ output }}</strong></div>
        </div>
        <p v-if="zero">这组对照的增量处处是零。四个输入都分不清加了几份。</p>
        <p v-else-if="expected===output">这一次恰好相同。试试 (3, 1)，再决定能否把结果推广到另外三行。</p>
        <p v-else>差了 {{ output - expected }}，恰好是一份增量。其余条件没有改变。</p>
      </div>
    </template>
    <template v-else>
      <div class="controls" :class="{ single: mode==='trace' }">
        <label>取出权重的时点
          <select v-model.number="timing">
            <option :value="3">允许合并 · 评估</option>
            <option :value="2">允许合并 · 训练</option>
            <option :value="1">禁用合并 · 评估</option>
            <option :value="0">禁用合并 · 训练</option>
          </select>
        </label>
        <label v-if="mode==='load'">交给什么对象
          <select v-model="path">
            <option v-for="(label,k) in paths" :key="k" :value="k">{{ label }}</option>
          </select>
        </label>
      </div>
      <div v-if="mode==='trace'" aria-live="polite">
        <div class="trail">
          <div><span>最初的基座</span><b>({{ snapshot.before[0].join(', ') }})</b></div>
          <div><span>切换前克隆的副本</span><b>({{ snapshot.before[0].join(', ') }})</b></div>
          <div :class="{ issue: snapshot.changed }"><span>先取的字典，现在读</span><b>({{ snapshot.file[0].join(', ') }})</b></div>
          <div :class="{ issue: snapshot.changed }"><span>此时写入文件的权重</span><b>({{ snapshot.file[0].join(', ') }})</b></div>
        </div>
        <div class="row"><span>整层保存的字段</span><b class="keys">{{ run.saved.join(' · ') }}</b></div>
        <p>{{ snapshot.changed ? '原地加过增量，共享存储的字典也跟着变了。' : '权重没有被改写，先取的字典仍和副本相同。' }}字段清单里没有 merged。</p>
      </div>
      <div v-else aria-live="polite">
        <div class="row"><span>这次保存</span><b class="keys">{{ run.saved.join(' · ') }}</b></div>
        <div class="row"><span>加载检查</span><b>{{ run.strict ? '严格匹配' : '另备权重和偏置' }}</b></div>
        <div class="matrix heading"><b>输入</b><b>目标</b><b>读回</b><b>相差</b></div>
        <div v-for="(x,i) in inputs" :key="i" class="matrix example">
          <span>({{ x.join(', ') }})</span><span>{{ run.target[i][0] }}</span>
          <b>{{ run.output[i][0] }}</b>
          <strong :class="{ issue: run.output[i][0]!==run.target[i][0] }">{{ run.output[i][0]-run.target[i][0] }}</strong>
        </div>
        <div class="row verdict">
          <b>第一次相符 {{ density }}/4</b>
          <strong :class="{ issue: !run.ok }">{{ run.ok ? '五次均符合' : '五次中有失配' }}</strong>
        </div>
        <p v-if="path==='full'">{{ snapshot.changed ? '文件已带一份增量，新层又通过单独的分支加了一份。' : '文件中的基座尚未合并，读入后由分支补上一份。' }}</p>
        <p v-else-if="path==='adapter'">两项参数装到原来的基座上。低秩分支恰好算一次。</p>
        <p v-else-if="path==='wrong'">接收方基座的第一个数多了 1。每行的输出差就是输入的第一个坐标。</p>
        <p v-else>{{ snapshot.changed ? '增量已写入权重，普通层直接使用这份结果。' : '普通层没有低秩分支。文件只带走基座，输出少了一份增量。' }}</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.reload {
  --ink:#06665e;
  --rust:#93420c;
  container-type:inline-size;
  border-block:2px solid var(--vp-c-divider);
  margin:1.4em 0;
  padding:1.1em 0;
  line-height:1.6;
  font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere;
}
.dark .reload { --ink:#71e2c8; --rust:#ffbb86; }
.prompt,label { font-weight:600; }
.controls,.pick,.duo,.matrix,.trail { display:grid; gap:.6em; }
.controls,.duo,.trail { grid-template-columns:repeat(2,minmax(0,1fr)); }
.controls.single { grid-template-columns:minmax(0,1fr); }
.controls { margin-bottom:1em; }
.controls label { display:grid; gap:.3em; min-width:0; }
.pick { grid-template-columns:repeat(4,minmax(0,1fr)); margin:.75em 0 .4em; }
button,select {
  border:1px solid var(--vp-c-divider); border-radius:5px; background:var(--vp-c-bg);
  padding:.45em; min-width:0; width:100%; min-height:44px; color:inherit; cursor:pointer;
  font:inherit;
}
select { appearance:auto; font-weight:500; }
button:hover,button[aria-pressed="true"] { color:var(--ink); border-color:currentColor; }
button[aria-pressed="true"] {
  background:color-mix(in srgb,currentColor 7%,var(--vp-c-bg));
  box-shadow:inset 0 -3px currentColor; font-weight:650;
}
:is(button,select,input):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.toggle { display:flex; align-items:center; gap:.6em; padding:.5em 0; min-height:44px; width:fit-content; cursor:pointer; }
.toggle input { appearance:auto; width:1.15em; height:1.15em; accent-color:var(--ink); cursor:pointer; }
.row { display:flex; justify-content:space-between; align-items:baseline; flex-wrap:wrap; gap:.2em .6em; padding:.45em 0; }
.duo,.trail { margin:.6em 0; }
.duo div,.trail div {
  display:grid; padding:.65em; background:var(--vp-c-bg-soft); color:var(--ink); border-top:2px solid;
}
.trail b,.duo strong { font-size:1.32em; }
.duo strong { font-size:1.8em; }
.trail span,.duo span { font-size:.94em; color:var(--vp-c-text-2); }
.keys { font: .94em/1.5 var(--vp-font-family-mono); }
.matrix { grid-template-columns:1.35fr repeat(3,minmax(0,1fr)); text-align:right; padding:.44em .22em; border-bottom:1px solid var(--vp-c-divider); }
.matrix :first-child { text-align:left; }
.heading { margin-top:.6em; background:var(--vp-c-bg-soft); }
.verdict { margin-top:.5em; }
.matrix strong,.verdict strong { color:var(--ink); }
.reload .issue { color:var(--rust); }
.reload p { margin:.8em 0 0; padding:.1em 0 .1em .8em; border-left:3px solid var(--ink); line-height:1.65; }
@container (max-width: 32em) {
  .controls,.trail { grid-template-columns:minmax(0,1fr); }
  .trail div { display:flex; flex-wrap:wrap; gap:.15em .45em; justify-content:space-between; align-items:baseline; }
  .pick { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .matrix { font-size:.92em; gap:.25em; }
}
</style>
