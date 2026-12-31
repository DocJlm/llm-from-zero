<script setup>
import { computed, ref } from 'vue'
import runs from '../data/position-rows.json'

const capacity = ref(8)
const length = ref(4)
const selected = ref(6)
const decay = ref(false)
const sample = computed(() => runs.samples.find(row => row.length === length.value))
const row = computed(() => sample.value.rows[selected.value])
const count = computed(() => runs.parameters[runs.capacities.indexOf(capacity.value)])
const display = n => Number(n.toFixed(6)).toString()

function changeCapacity(event) {
  capacity.value = Number(event.target.value)
  selected.value = Math.min(selected.value, capacity.value - 1)
}

function reset() {
  capacity.value = 8
  length.value = 4
  selected.value = 6
  decay.value = false
}
</script>

<template>
  <section class="position-rows" aria-label="查看位置表的一次更新">
    <div class="controls">
      <label>表有几行
        <select :value="capacity" @change="changeCapacity">
          <option v-for="p in runs.capacities" :key="p" :value="p">{{ p }} 行</option>
        </select>
      </label>
      <label>输入长度
        <select v-model.number="length">
          <option v-for="s in runs.samples" :key="s.length" :value="s.length">{{ s.length }} 项</option>
        </select>
      </label>
    </div>
    <div class="budget">
      位置表 {{ capacity }} × {{ runs.width }}，模型共 <strong>{{ count.toLocaleString('en-US') }}</strong> 个参数。
      分数形状 <code>[{{ sample.shape.join(', ') }}]</code>。
    </div>
    <div class="hint">选一行，看第一个数。</div>
    <div class="slots" :class="{ eight: capacity === 8 }" role="group" aria-label="位置编号">
      <button v-for="j in capacity" :key="j" type="button" :class="{ used: j <= length }"
              :aria-pressed="selected === j-1" @click="selected = j-1">
        <b>{{ j-1 }}</b>
        <span>{{ j <= length ? '已查' : '未查' }}</span>
      </button>
    </div>
    <label class="switch">
      <input v-model="decay" type="checkbox" />
      启用权重衰减
    </label>
    <div aria-live="polite" aria-atomic="true" class="row-report">
      <div>第 <strong>{{ selected }}</strong> 号行，{{ selected < length ? '两条输入都查了它' : '两条输入都没查它' }}。</div>
      <dl>
        <div><dt>更新前</dt><dd>{{ display(row[0]) }}</dd></div>
        <div><dt>损失梯度</dt><dd>{{ display(row[1]) }}</dd></div>
        <div><dt>衰减系数</dt><dd>{{ decay ? '1/4' : '0' }}</dd></div>
        <div class="answer"><dt>更新后</dt><dd>{{ display(row[decay ? 3 : 2]) }}</dd></div>
      </dl>
    </div>
    <button class="again" type="button" @click="reset">重置到第 6 号行</button>
    <div class="caption">每次都从相同起点做第一步。这里切换的是 CPU 实验记录，数值最多显示六位小数。</div>
  </section>
</template>

<style scoped>
.position-rows {
  container-type: inline-size;
  --strong: #1d5b55;
  --pale: #dcf0e9;
  --line: var(--vp-c-divider);
  margin: 1.25em 0;
  border: 1px solid var(--line);
  background: var(--vp-c-bg-soft);
  border-radius: 12px;
  padding: clamp(12px, 3vw, 20px);
  line-height: 1.55;
}
:global(.dark .position-rows) { --strong: #a7ead7; --pale: #173e36; }
.controls { display: flex; flex-wrap: wrap; gap: .7em; }
.controls label { display: grid; gap: .2em; flex: 1 1 4.6em; min-width: 0; }
select, .slots button { background-color: var(--vp-c-bg); color: var(--vp-c-text-1); border: 1px solid var(--line); border-radius: 7px; }
select { appearance: auto; padding: .25em .5em; font: inherit; min-height: 44px; width: 100%; }
button, .switch, input, select { cursor: pointer; }
button, .switch input { font: inherit; }
button:focus-visible, input:focus-visible, select:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
.budget { margin: 1em 0; }
.hint, .caption { font-size: .9em; color: var(--vp-c-text-2); }
.slots { display: grid; gap: 7px; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: .6em; }
.slots button { display: grid; min-height: 44px; justify-items: center; padding: .35em 0; line-height: 1.4; }
.slots span { font-size: .85em; }
@container (min-width: 540px) {
  .slots.eight { grid-template-columns: repeat(8, minmax(0, 1fr)); }
  .row-report dl { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 1.5em; }
  .row-report dl > div { border-top: 1px solid var(--line); }
}
.slots .used { background: var(--pale); color: var(--strong); }
.slots [aria-pressed="true"] { border-color: var(--strong); box-shadow: inset 0 0 0 2px var(--strong); }
.switch { display: flex; align-items: center; gap: .45em; min-height: 44px; margin: .65em 0; }
.switch input { width: 1.1em; height: 1.1em; flex: none; accent-color: var(--strong); }
.row-report { background-color: var(--vp-c-bg); padding: .8em; border-radius: 8px; }
.row-report dl { margin: .4em 0 0; }
.row-report dl > div { display: flex; flex-wrap: wrap; column-gap: .3em; align-items: baseline; justify-content: space-between; padding: .35em 0; }
.row-report dt, .row-report dd { margin: 0; padding: 0; }
.row-report dd { font-family: var(--vp-font-family-mono); font-variant-numeric: tabular-nums; }
.answer { color: var(--strong); border-top: 1px solid var(--line); font-weight: 700; }
.again { color: var(--vp-c-brand-1); text-decoration: underline; min-height: 44px; text-align: left; margin: .35em 0; }
</style>
