<script setup>
import { computed, ref, watch } from 'vue'
import data from '../data/mod7-pairs.json'
import { pairedView } from '../utils/mod7-reader.mjs'

const index = ref(0)
const reverse = ref(false)
const guess = ref(null)
const row = computed(() => data.groups[index.value])
const result = computed(() => pairedView(row.value, reverse.value))
const quick = [1, 5, 13]
const description = pairs => pairs.map(([x,y]) => x+' 对应 '+y).join('，')
watch(index, () => { guess.value = null; reverse.value = false })
</script>

<template>
  <section class="mod7-pairs" aria-label="同样两个答案的配对实验">
    <div class="controls">
      <label>选一组
        <select v-model.number="index" aria-label="选择配对组">
          <option v-for="(g,i) in data.groups" :key="i" :value="i">第 {{ i+1 }} 组 · 问 {{ g.q }}</option>
        </select>
      </label>
      <div class="quick">
        <button v-for="id in quick" :key="id" type="button" :aria-pressed="index===id-1" @click="index=id-1">第 {{ id }} 组</button>
      </div>
    </div>
    <div class="wires">
      <div v-for="({pairs},s) in result.sides" :key="s" class="side">
        <div class="caption">演示 {{ s===0?'A':'B' }}</div>
        <div class="map" role="img" :aria-label="description(pairs)">
          <div class="digits" aria-hidden="true"><span v-for="[x] in pairs" :key="x">{{ x }}</span></div>
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            <path :d="s?'M0 25L100 75 M0 75L100 25':'M0 25H100 M0 75H100'" />
            <path :d="s?'M87 76L100 75L93 65 M87 24L100 25L93 35':'M90 19L100 25L90 31 M90 69L100 75L90 81'" />
          </svg>
          <div class="digits" aria-hidden="true"><span v-for="[,y] in result.sides[0].pairs" :key="y">{{ y }}</span></div>
        </div>
        <div class="mapping">{{ pairs[0].join(' → ') }}，{{ pairs[1].join(' → ') }}</div>
      </div>
    </div>
    <div class="direction">
      <label><input v-model="reverse" type="checkbox"> 两边都整对倒序</label>
      <span>{{ reverse ? '较大的输入在前' : '较小的输入在前' }}</span>
    </div>
    <div class="challenge">
      <strong>两边都问 {{ row.q }}，正确答案应该相同吗？</strong>
      <div class="guess">
        <button type="button" :aria-pressed="guess===true" @click="guess=true">应该相同</button>
        <button type="button" :aria-pressed="guess===false" @click="guess=false">应该不同</button>
      </div>
    </div>
    <div v-if="guess!==null" class="solution" aria-live="polite">
      <strong>{{ guess===result.same?'判断正确。':'再看两个余数。' }}</strong>
      {{ result.same?'乘数不同，这次却算出同一个答案。':'要两边都对，预测就得跟着改。' }}
      <div class="arithmetic">
        <div v-for="(side,s) in result.sides" :key="s"><b>{{ s===0?'A':'B' }}</b>
          （{{ side.a }} × {{ row.q }} + {{ side.b }}）除以 7 余 <strong>{{ side.target }}</strong>
        </div>
      </div>
      <table>
        <thead><tr><th scope="col">种子</th><th scope="col">预测 A</th><th scope="col">预测 B</th><th scope="col">核对结果</th></tr></thead>
        <tbody>
          <tr v-for="(r,i) in result.comparisons" :key="i">
            <th scope="row">{{ data.seeds[i] }}</th>
            <td :class="{hit:r.hitA}">{{ r.left }}</td>
            <td :class="{hit:r.hitB}">{{ r.right }}</td>
            <td>{{ r.outcome }}</td>
          </tr>
        </tbody>
      </table>
      <div class="paired-total">五次配对中，{{ result.changes }} 次改选，{{ result.both }} 次两边都对。</div>
    </div>
  </section>
</template>

<style scoped>
.mod7-pairs {
  --first: #135698;
  --second: #9b461b;
  --correct: #08604b;
  --correct-bg: #dcf3ec;
  border: 1px solid var(--vp-c-divider);
  border-top: 3px solid var(--first);
  margin: 1.5em 0;
  padding: clamp(12px,4%,22px);
  font-size: clamp(15px,.94em,19px);
  font-variant-numeric: tabular-nums;
  line-height: 1.6;
  container-type: inline-size;
  color: var(--vp-c-text-1);
}
.dark .mod7-pairs {
  --first: #9ccaff;
  --second: #ffb888;
  --correct: #a5f3d8;
  --correct-bg: #193c33;
}
.controls, .quick, .direction, .guess, label { display:flex; align-items:center; gap: .45em; flex-wrap:wrap; }
.controls, .direction { justify-content:space-between; }
label { min-height:44px; cursor:pointer; }
select,button { background:var(--vp-c-bg); color:inherit; font:inherit; min-height:44px; border:1px solid var(--vp-c-divider); border-radius:6px; padding:0 .6em; }
select { appearance:auto; max-width:100%; }
button[aria-pressed=true] { background:#0758a5; color:#fff; border-color:#0758a5; }
button:hover,select:hover { border-color:var(--first); }
:is(button,select,input):focus-visible { outline:2px solid var(--first); outline-offset:2px; }
input { accent-color:var(--first); width:1.15em; height:1.15em; }
.wires { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); margin-top:1em; background:var(--vp-c-bg-soft); text-align:center; }
.side { color:var(--first); padding:.7em .5em; }
.side + .side { color:var(--second); border-left:1px dashed var(--vp-c-divider); }
.caption { font-weight:650; }
.map { display:grid; grid-template-columns:auto 1fr auto; align-items:center; max-width:10em; margin:.25em auto; gap:.25em; }
.digits { display:grid; height:5.6em; grid-template-rows:1fr 1fr; align-items:center; }
.digits span { display:grid; place-items:center; width:1.75em; height:1.75em; font-weight:650; border:1px solid; border-radius:50%; background:var(--vp-c-bg); }
.map svg { width:100%; height:5.6em; overflow:visible; }
.map path { fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; vector-effect:non-scaling-stroke; }
.mapping { font-size:.95em; }
.direction { margin:.3em 0 .8em; }
.direction span { color:var(--vp-c-text-2); font-size:.9em; }
.challenge { text-align:center; border-top:1px solid var(--vp-c-divider); padding-top:.85em; }
.guess { justify-content:center; margin-top:.6em; }
.solution { margin-top:1em; }
.arithmetic { padding:.5em 0; }
.arithmetic b { color:var(--first); }
.arithmetic div+div b { color:var(--second); }
.mod7-pairs table { display:table; width:100%; table-layout:fixed; margin:.35em 0 .7em; font-size:.96em; }
.mod7-pairs :is(td,th) { padding:.35em .1em; text-align:center; }
.mod7-pairs tbody th { background:transparent; font-weight:500; }
.mod7-pairs th:last-child { width:32%; }
.mod7-pairs td.hit { color:var(--correct); background:var(--correct-bg); font-weight:700; }
@container (max-width:385px) {
  .controls > *, .quick button, .controls select { flex:1; }
  .controls { display:grid; grid-template-columns:minmax(0,1fr); }
  .quick button { padding:0 .25em; }
  .side { padding-inline:.3em; }
  .mapping { font-size:.87em; }
  .direction { gap:0 .5em; }
  .mod7-pairs table { font-size:.89em; }
}
</style>
