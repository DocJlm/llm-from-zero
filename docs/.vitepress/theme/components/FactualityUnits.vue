<script setup>
import { computed, ref } from 'vue'

defineProps({ mode: { type: String, required: true } })
const titles = { widths: '每份写几条才放得下', judges: '两个评分者选中的回答有几份重合', spread: '四张行程卡的错处' }
const widths = ref([6, 6])
const groups = computed(() => widths.value.map((width, i) => {
  const hit = [54, 63][i]
  const errors = width * [19, 12][i]
  const base = Math.floor(errors / hit)
  const extra = errors % hit
  return { id: 'AB'[i], width, hit, errors, base, extra }
}))
const overlap = ref(1)
const second = computed(() => ['DE', 'AD', 'AB'][overlap.value])
const presets = [[0,1,2,3], [0,4,8,12], [0,4,8], []]
const wrong = ref([...presets[0]])
const affected = computed(() => new Set(wrong.value.map(j => Math.floor(j / 4))).size)
const slot = (r,c) => 4 * (r - 1) + c - 1
function flip(id) {
  wrong.value = wrong.value.includes(id) ? wrong.value.filter(x => x !== id) : [...wrong.value, id]
}
</script>

<template>
  <section class="units" :data-units="mode" :aria-label="titles[mode]">
    <div class="label">手算练习 · 虚构回答</div>
    <template v-if="mode==='widths'">
      <div class="choices">
        <label v-for="(g,i) in groups" :key="g.id">{{ g.id }} 组每份 <b>{{ g.width }} 条</b>
          <input v-model.number="widths[i]" type="range" min="1" max="20" step="1" :aria-label="g.id+' 组每份断言数'">
        </label>
      </div>
      <div aria-live="polite">
        <div class="group" v-for="g in groups" :key="g.id">
          <div><b>{{ g.id }}</b>　{{ g.errors }} 条错，分给 {{ g.hit }} 份</div>
          <div class="track" aria-hidden="true">
            <i v-for="n in g.hit" :key="n" :class="{ given: n <= g.errors }"></i>
          </div>
          <div class="problem" v-if="g.errors<g.hit">还差 {{ g.hit-g.errors }} 条，不能让每份都分到错。</div>
          <div v-else>{{ g.hit-g.extra }} 份各错 {{ g.base }} 条<span v-if="g.extra">，{{ g.extra }} 份各错 {{ g.base+1 }} 条</span>。其余 {{ 1000-g.hit }} 份全对。</div>
        </div>
      </div>
      <div class="hint">每格代表一份需要出错的回答。实心格表示至少分到一条错。</div>
      <button type="button" @click="widths=[6,6]">两组都写六条</button>
    </template>

    <template v-else-if="mode==='judges'">
      <div>甲选 A、B、C。乙选两份回答，和甲重合几份？</div>
      <div class="choices">
        <button v-for="i in [0,1,2]" :key="i" type="button" :aria-pressed="i===overlap" @click="overlap=i">{{ i }} 份</button>
      </div>
      <div class="notebook" aria-live="polite">
        <div class="names">
          <div v-for="id in 'ABCDEFGH'" :key="id" :class="{ both: 'ABC'.includes(id) && second.includes(id) }">
            <b>{{ id }}</b><span>{{ 'ABC'.includes(id) ? '甲' : '·' }}{{ second.includes(id) ? '乙' : '·' }}</span>
          </div>
        </div>
        <div>乙选 {{ second[0] }}、{{ second[1] }}。只有甲选了 {{ 3-overlap }} 份，只有乙选了 {{ 2-overlap }} 份。</div>
        <strong>至少一人选了 {{ 5-overlap }} 份</strong>
      </div>
    </template>

    <template v-else>
      <div>点任一格，切换这条断言的对错。</div>
      <div class="choices">
        <button v-for="(label,i) in ['集中四错','分散四错','分散三错','全部改对']" type="button" :key="label"
          @click="wrong=[...presets[i]]">{{ label }}</button>
      </div>
      <div v-for="r in 4" :key="r" class="sheet">
        <b>{{ 'ABCD'[r-1] }}</b>
        <button v-for="c in 4" type="button" :key="c"
          :aria-label="'卡片 '+'ABCD'[r-1]+' 的第 '+c+' 条有错'" :aria-pressed="wrong.includes(slot(r,c))"
          @click="flip(slot(r,c))">{{ wrong.includes(slot(r,c)) ? '错' : '对' }}</button>
      </div>
      <div class="results" aria-live="polite">
        <div>受影响的卡片<strong>{{ affected }} / 4 · {{ affected*25 }}%</strong></div>
        <div>错误断言<strong>{{ wrong.length }} / 16 · {{ wrong.length*6.25 }}%</strong></div>
      </div>
    </template>
  </section>
</template>

<style scoped>
.units {
  --ink:#00665e;
  --bad:#963b13;
  --wash:#f9e9e2;
  margin:1.5em 0;
  padding:1em 0;
  border-block:2px solid var(--vp-c-divider);
  container-type:inline-size;
  line-height:1.65;
  font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere;
}
.dark .units { --ink:#79e2c9; --bad:#ffbd8e; --wash:#462a23; }
.label,.units strong,.units b { color:var(--ink); font-weight:650; }
.label { margin-bottom:.45em; letter-spacing:.04em; }
.choices,.results { display:flex; gap:.5em; flex-wrap:wrap; margin:.75em 0; }
.choices>* { flex:1 0 auto; }
.choices label { flex:1 1 12em; min-width:0; }
input { display:block; margin:0; width:100%; height:44px; cursor:pointer; accent-color:var(--ink); }
.units button {
  min-height:44px; padding:.32em .55em;
  border-radius:5px; border:1px solid var(--vp-c-divider);
  color:var(--vp-c-text-1); background:var(--vp-c-bg-soft);
  font:inherit; cursor:pointer;
}
.units button:hover { border-color:var(--ink); }
.units :focus-visible { outline:3px solid var(--ink); outline-offset:2px; }
.choices button[aria-pressed=true],.names .both { color:var(--vp-c-bg); background:var(--ink); }
.names .both b { color:inherit; }
.names { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:4px; margin:.85em 0; }
.names>div { text-align:center; padding:.35em 0; background:var(--vp-c-bg-soft); }
.names span,.units strong { display:block; }
.group { margin-bottom:.8em; }
.track { display:flex; gap:1px; margin:.3em 0; height:.85em; }
.track i { flex:1; border:1px solid var(--vp-c-text-2); }
.track i.given { background:var(--ink); border-color:var(--ink); }
.hint { font-size:.92em; color:var(--vp-c-text-2); margin:.6em 0; }
.problem,.sheet button[aria-pressed=true] { color:var(--bad); font-weight:650; }
.sheet { display:grid; align-items:center; grid-template-columns:1.2em repeat(4,minmax(0,1fr)); gap:6px; margin:.4em 0; }
.sheet button { padding:.25em 0; }
.sheet button[aria-pressed=true] { background:var(--wash); border-color:currentColor; }
.results>div { flex:1 1 11em; border-top:2px solid var(--ink); padding:.55em; background:var(--vp-c-bg-soft); }
.units strong { font-size:1.18em; }
@container(max-width:30em) {
  .names { grid-template-columns:repeat(4,minmax(0,1fr)); }
}
</style>
