<script setup>
import { computed, ref } from 'vue'

defineProps({ mode: { type: String, required: true } })

// The four fictional sessions in labs/04-practice-audit/data/practice.jsonl.
const sessions = [[8, 10], [10, 10], [1, 5], [9, 15]]
const chosen = ref(0)
const cut = ref(5)
const left = ref(4)
const selected = computed(() => sessions[chosen.value])
const low = computed(() => Math.max(0, cut.value - (selected.value[1] - selected.value[0])))
const high = computed(() => Math.min(cut.value, selected.value[0]))
const halves = computed(() => [[left.value, cut.value],
  [selected.value[0] - left.value, selected.value[1] - cut.value]])
const passed = ([c, n]) => 5 * c >= 4 * n
const combined = computed(() => [...sessions.filter((_, i) => i !== chosen.value), ...halves.value])
const met = computed(() => combined.value.filter(passed).length)
const decimals = v => Number(v.toFixed(3))
const perRecord = computed(() => decimals(100 * combined.value.reduce((s, [c, n]) => s + c / n, 0) / combined.value.length))
function moveCut(n) {
  cut.value = n
  left.value = Math.min(high.value, Math.max(low.value, left.value))
}
function choose(i) {
  chosen.value = i
  left.value = Math.floor(selected.value[0] / 2)
  moveCut(Math.floor(selected.value[1] / 2))
}

// Bit positions follow the six scores in Lab125, from the first prompt to the last.
const points = [9, 3, 6]
const keep = ref(63)
const bit = (i, j) => 1 << (5 - 2*i - j)
const present = (i, j) => Boolean(keep.value & bit(i, j))
const seen = computed(() => points.map((_, i) => Number(present(i, 0)) + Number(present(i, 1))))
const visible = computed(() => seen.value.reduce((sum, n) => sum + n, 0))
const available = computed(() => seen.value.filter(n => n > 0).length)
const sumAll = computed(() => points.reduce((s, v, i) => s + v * seen.value[i], 0))
const sumRows = computed(() => points.reduce((s, v, i) => s + (seen.value[i] ? v : 0), 0))
const mean = (s, n) => n ? s + ' ÷ ' + n + ' = ' + decimals(s / n) : '无定义'
</script>

<template>
  <section v-if="mode === 'split'" class="weights" data-ledger="split" aria-label="把一条练习记录分成两条">
    <b class="intro">选一条记录来拆，另外三条保持原样</b>
    <div class="choices records">
      <button v-for="([c, n], i) in sessions" :key="i" type="button" :aria-pressed="chosen===i" @click="choose(i)">
        r00{{ i + 1 }}<span>{{ c }} / {{ n }}</span>
      </button>
    </div>
    <label>前一条分到 <b>{{ cut }}</b> 题
      <input type="range" min="1" :max="selected[1]-1" :value="cut"
        @input="moveCut(Number($event.target.value))" aria-label="前一条分到的题数">
    </label>
    <label>前一条答对 <b>{{ left }}</b> 题<span v-if="low===high">，只有这一种分法</span>
      <input type="range" :min="low" :max="high" :value="left" :disabled="low===high"
        @input="left=Number($event.target.value)" aria-label="前一条答对的题数">
    </label>
    <div aria-live="polite">
      <div v-for="([c,n],i) in halves" :key="i" class="piece">
        <span>{{ i===0?'前':'后' }}一条</span>
        <div class="marks" aria-hidden="true">
          <i v-for="j in n" :key="j" :class="{right:j<=c}"></i>
        </div>
        <strong>{{ c }} / {{ n }}</strong>
        <span class="status" :class="{miss:!passed([c,n])}">{{ passed([c,n])?'达标':'未达标' }}</span>
      </div>
      <div class="caption">一格一题，实心格数是答对的题数。格子只表示数量。</div>
      <div class="sum">
        <div>全部题目<strong>28 / 40</strong></div>
        <div>达标记录<strong>{{ met }} / 5</strong></div>
        <div>五条比例的平均<strong>{{ perRecord }}%</strong></div>
      </div>
    </div>
    <button class="reset" type="button" @click="choose(0)">回到两次各答对四题</button>
  </section>
  <section v-else class="weights" data-ledger="missing" aria-label="按评分和按提示求平均">
    <b class="intro">点一次遮住一个分数，再点一次恢复</b>
    <div class="choices">
      <button v-for="[mask,label] in [[63,'全部显示'],[59,'少一次 3 分'],[51,'少一整组'],[0,'全部遮住']]"
        :key="mask" type="button" :aria-pressed="keep===mask" @click="keep=mask">{{ label }}</button>
    </div>
    <div v-for="(score,i) in points" :key="i" class="grading">
      <span>提示 {{ i+1 }}</span>
      <button v-for="j in [0,1]" type="button" :key="j" :class="{hiddenScore:!present(i,j)}"
        :aria-label="'提示 '+(i+1)+' 的第 '+(j+1)+' 次评分可见'" :aria-pressed="present(i,j)"
        @click="keep ^= bit(i,j)">{{ present(i,j) ? score+' 分' : '缺失' }}</button>
      <span class="group-mean">{{ seen[i] ? '均值 '+score : '无均值' }}</span>
    </div>
    <div aria-live="polite">
      <div class="caption">可见 {{ visible }} / 6 次评分，覆盖 {{ available }} / 3 个提示。</div>
      <div class="sum">
        <div>每次可见评分占一份<strong>{{ mean(sumAll,visible) }}</strong></div>
        <div>每个可见提示占一份<strong>{{ mean(sumRows,available) }}</strong></div>
      </div>
      <div class="meaning">{{ !visible ? '没有可用的评分。' : available<3 ? '至少一个提示已经完全没分可用。' :
        visible===6 ? '每个提示各有两次评分。' : '三个提示都在，但有的提示只剩一次评分。' }}</div>
    </div>
  </section>
</template>

<style scoped>
.weights {
  --ink:#00675d;
  --warn:#963b13;
  --tint:#e1f2ed;
  color:var(--vp-c-text-1);
  border-block:2px solid var(--vp-c-divider);
  container-type:inline-size;
  line-height:1.6;
  margin:1.4em 0;
  padding:1em 0;
  font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere;
}
.dark .weights { --ink:#70e2ca; --warn:#ffb78e; --tint:#133b36; }
.weights b,.weights strong,.status { color:var(--ink); font-weight:650; }
.weights .miss { color:var(--warn); }
.weights button {
  min-width:0;
  min-height:44px;
  border:1px solid var(--vp-c-divider);
  font:inherit;
  padding:.35em .4em;
  border-radius:5px;
  background:var(--vp-c-bg-soft);
  cursor:pointer;
}
.weights button:hover { border-color:var(--ink); }
.weights :focus-visible { outline:3px solid var(--ink); outline-offset:2px; }
.choices,.sum { display:flex; flex-wrap:wrap; gap:.5em; margin:.8em 0; }
.choices button { flex:1 0 auto; }
.records button { flex:1 0 5.2em; }
.records span { display:block; font-weight:600; }
.choices button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--ink); }
.weights label { display:block; margin:.35em 0; }
.weights input { display:block; margin:0; height:44px; width:100%; accent-color:var(--ink); cursor:pointer; }
.weights input:disabled { cursor:default; }
.piece,.grading {
  display:grid;
  grid-template-columns:3.1em 1fr 3.9em 3.2em;
  align-items:center;
  gap:.3em;
  padding:.45em 0;
  border-bottom:1px solid var(--vp-c-divider);
}
.piece strong,.status,.group-mean { text-align:right; }
.marks { display:flex; gap:2px; }
.marks i { flex:1; max-width:1.3em; height:.85em; border:1px solid var(--vp-c-text-2); }
.marks .right { background:var(--ink); border-color:var(--ink); }
.caption { margin-top:.6em; color:var(--vp-c-text-2); font-size:.93em; }
.sum>div { flex:1 1 8.5em; padding:.55em; background:var(--vp-c-bg-soft); border-top:2px solid var(--ink); }
.sum strong { display:block; font-size:1.18em; }
.grading { grid-template-columns:3.6em 1fr 1fr 4em; }
.grading button { color:var(--ink); background:var(--tint); }
.grading .hiddenScore { border-style:dashed; background:transparent; color:var(--vp-c-text-2); }
@container (max-width: 31em) {
  .choices { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); }
  .sum>div { flex-basis:100%; display:flex; align-items:baseline; gap:.25em; flex-wrap:wrap; justify-content:space-between; }
  .piece { grid-template-columns:3.2em 1fr 3.4em; }
  .marks { grid-row:2; grid-column:1/-1; }
}
@container (max-width: 18em) {
  .grading { grid-template-columns:1fr 1fr; }
  .group-mean { grid-row:1; grid-column:2; }
}
</style>
