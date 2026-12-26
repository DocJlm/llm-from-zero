<script setup>
import { computed, ref, useId } from 'vue'
import samples from '../data/animal-prefixes.json'
import { pairScore } from '../utils/animal-prefixes.mjs'

const group = useId()
const mode = ref(0)
const choices = ['单字', '都加“小”', '加不同的字']
const first = ref(50)
const second = ref(50)
const pair = computed(() => samples[mode.value])
const score = computed(() => pairScore(pair.value, first.value, second.value))
const loss = computed(() => Number.isFinite(score.value.loss) ? score.value.loss.toFixed(3) : '正无穷')
function setMode(i) {
  if (mode.value === i) return
  mode.value = i
  first.value = second.value = 50
}
</script>

<template>
  <section class="animal-lab" aria-label="用编号猜类别">
    <fieldset>
      <legend>给模型看哪些字？</legend>
      <div class="choices">
        <label v-for="(choice, i) in choices" :key="choice" :class="{ active: mode === i }">
          <input type="radio" :name="group" :value="i" :checked="mode === i" @change="setMode(i)">
          {{ choice }}
        </label>
      </div>
    </fieldset>
    <div class="pair">
      <div v-for="(row, i) in pair" :key="row.label" class="sample">
        <strong>{{ row.word }}</strong>
        <div class="ids" :aria-label="row.word + '的输入编号'">
          <span v-for="(id, j) in row.ids" :key="j"
                :class="{ clue: id !== pair[1-i].ids[j], unknown: id === 1 }">{{ id }}</span>
        </div>
        <span class="target">正确答案 {{ row.label }}</span>
      </div>
    </div>
    <p class="hint">{{ score.shared ? '两行编号完全一样，只能共用一个概率。' : '前面的编号不同了，可以分开给概率。' }}</p>
    <div class="knobs">
      <label>
        <span>{{ score.shared ? '两题都给 A' : pair[0].word + '给 A' }} <b>{{ first }}%</b></span>
        <input v-model.number="first" type="range" min="0" max="100" step="1"
               :aria-label="score.shared ? '两题选 A 的概率' : pair[0].word + '选 A 的概率'" :aria-valuetext="first+'%'">
      </label>
      <label v-if="!score.shared">
        <span>{{ pair[1].word }}给 A <b>{{ second }}%</b></span>
        <input v-model.number="second" type="range" min="0" max="100" step="1"
               :aria-label="pair[1].word + '选 A 的概率'" :aria-valuetext="second+'%'">
      </label>
    </div>
    <div class="result" role="status" aria-live="polite" aria-atomic="true">
      <div class="chance">答对第一题的概率 {{ score.correct[0] }}%<br>答对第二题的概率 {{ score.correct[1] }}%</div>
      <div class="metrics">
        <div><span>平均答对概率</span><strong>{{ score.mean }}%</strong></div>
        <div><span>平均对数损失</span><strong>{{ loss }}</strong></div>
      </div>
    </div>
    <div class="presets">
      <button type="button" @click="first = second = 50">各给一半</button>
      <button type="button" @click="first = 100; second = 0">{{ score.shared ? '两题都只选 A' : '第一题选 A，第二题选 B' }}</button>
    </div>
  </section>
</template>

<style scoped>
.animal-lab { margin:1.5rem 0; border:1px solid var(--vp-c-divider); border-radius:.9rem; padding:clamp(.8rem,3vw,1.35rem); font-variant-numeric:tabular-nums; }
.animal-lab fieldset { padding:0; margin:0; border:none; min-width:0; }
.animal-lab legend { padding:0; font-weight:650; margin-bottom:.6rem; }
.choices,.presets { display:flex; gap:.45rem; flex-wrap:wrap; }
.choices label,.presets button { min-height:2.4rem; padding:.38rem .75rem; border:1px solid var(--vp-c-divider); border-radius:.52rem; font:inherit; font-size:.91em; line-height:1.5; cursor:pointer; }
.choices label { position:relative; flex:1 1 auto; text-align:center; }
.choices input { position:absolute; width:1px; height:1px; opacity:0; }
.choices label:focus-within,.presets button:focus-visible,.knobs input:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.choices .active { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); border-color:var(--vp-c-brand-1); font-weight:650; }
.pair { margin-top:1rem; }
.sample { display:grid; grid-template-columns:3em 1fr auto; gap:.55rem; align-items:center; padding:.7rem 0; border-top:1px solid var(--vp-c-divider); }
.ids { display:flex; flex-wrap:wrap; gap:.26rem; }
.ids span { font:600 .88em/1.9 var(--vp-font-family-mono); padding:0 .34em; min-width:2.4em; text-align:center; border-radius:.27em; background:var(--vp-c-bg-soft); }
.ids .clue { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); }
.ids .unknown { background:var(--vp-c-warning-soft); color:var(--vp-c-warning-1); }
.target { color:var(--vp-c-text-2); font-size:.88em; }
.animal-lab .hint { margin:.15rem 0 .85rem; font-size:.93em; }
.knobs { display:grid; gap:.85rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr)); }
.knobs label,.knobs label span { display:flex; justify-content:space-between; gap:.25rem; }
.knobs label { flex-direction:column; }
.knobs input { width:100%; accent-color:var(--vp-c-brand-1); min-height:1.8rem; margin:0; }
.result { background:var(--vp-c-bg-soft); border-radius:.65rem; padding:.85rem; display:flex; flex-wrap:wrap; align-items:center; gap:.8rem 1.35rem; margin:.8rem 0; }
.chance { font-size:.9em; line-height:1.75; }
.metrics { flex:1 1 min(100%,16em); display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,6em),1fr)); gap:.65rem; }
.metrics strong,.metrics span { white-space:nowrap; }
.metrics div { display:grid; gap:.18rem; }
.metrics span { font-size:.84em; color:var(--vp-c-text-2); }
.metrics strong { font-size:1.3em; line-height:1.32; color:var(--vp-c-brand-1); }
.presets button:hover { color:var(--vp-c-brand-1); border-color:currentColor; }
@media(max-width:760px){
  .sample { grid-template-columns:auto 1fr; gap:.42rem; }
  .target { grid-row:1; grid-column:2; justify-self:end; }
  .ids { grid-column:1/-1; display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); max-width:14em; }
  .ids span { min-width:0; }
  .metrics { flex-basis:100%; }
}
</style>
