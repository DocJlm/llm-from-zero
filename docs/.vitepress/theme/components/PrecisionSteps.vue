<script setup>
import { computed, ref } from 'vue'
import { precisionSteps } from '../utils/precision-steps.mjs'

const position = ref(1)
const depth = ref(3)
const score = computed(() => precisionSteps(position.value, depth.value))
function reset() {
  position.value = 1
  depth.value = 3
}
</script>

<template>
  <section class="study precision" aria-label="移动无关材料，计算平均精度">
    <div class="kv top">
      <strong>把 D 放到第几名？</strong>
      <button type="button" class="reset" @click="reset">恢复 H01</button>
    </div>
    <div class="quiet">B、A、C 都相关，三者的先后顺序固定。</div>
    <div class="switches">
      <div v-for="item in ['position', 'depth']" :key="item">
        <div class="caption">{{ item === 'position' ? 'D 的名次' : '只看前几名' }}</div>
        <div role="group" :aria-label="item === 'position' ? 'D 的名次' : '只看前几名'">
          <button type="button" v-for="n in 4" :key="n"
                  :aria-pressed="(item === 'position' ? position : depth) === n"
                  @click="item === 'position' ? position = n : depth = n">{{ n }}</button>
        </div>
      </div>
    </div>
    <div class="ledger">
      <div class="entry quiet">
        <span>名次</span><span>材料</span><span>本行加多少</span>
      </div>
      <div class="entry" v-for="r in score.rows" :key="r.rank" :class="{ excluded: !r.included }">
        <span>{{ r.rank }}</span>
        <strong :class="r.id === 'D' ? 'miss' : 'hit'">{{ r.id }}</strong>
        <div class="amount" v-if="r.earns">
          <span>{{ r.contribution }}</span>
          <span class="track" aria-hidden="true"><span :style="{width: (100*r.fill) + '%'}"></span></span>
        </div>
        <span v-else>{{ r.included ? '0 · 不相关' : '截断线外' }}</span>
      </div>
    </div>
    <div class="totals" aria-live="polite" aria-atomic="true">
      <div class="sum">
        <span>AP@{{ depth }}</span>
        <span>({{ score.terms.join(' + ') || '0' }}) ÷ 3</span>
        <strong>= {{ score.ap }}</strong>
      </div>
      <div class="compare">
        <span>P@{{ depth }} <b>{{ score.precision }}</b></span>
        <span>RR@{{ depth }} <b>{{ score.rr }}</b></span>
      </div>
      <div>与 H02 一起算，MAP@{{ depth }} = ({{ score.ap }} + 1) ÷ 2 = <strong>{{ score.mapWithH02 }}</strong>。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.precision { --ink:#13604f; --paper:#e5f3ec; --mark:var(--ink); }
.dark .precision { --ink:#9ae5c8; --paper:#183d34; }
.top { align-items:center; margin-bottom:.25em; }
.precision .reset { font-size:.9em; min-height:2.75em; }
.switches { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.7em 1.5em; margin:1em 0; }
.switches [role=group] { display:grid; grid-template-columns:repeat(4,1fr); gap:.32em; }
.caption { font-weight:600; margin-bottom:.3em; }
.switches button { min-width:0; padding:.2em; min-height:2.75em; }
.switches button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--ink); }
.ledger { border-block:1px solid var(--vp-c-divider); margin:.6em 0; }
.entry { display:grid; grid-template-columns:3em 3.5em 1fr; gap:.35em; padding:.38em 0; align-items:center; text-align:center; }
.entry.quiet { font-size:1em; }
.entry > :last-child { text-align:left; }
.entry + .entry { border-top:1px solid var(--vp-c-divider); }
.entry strong { justify-self:center; padding:.08em .6em; border-radius:.3em; }
.hit { color:var(--ink); background:var(--paper); }
.miss { color:var(--alt); outline:1px dashed currentColor; }
.amount { display:flex; align-items:center; gap:.5em; }
.amount > :first-child { flex:0 0 2.3em; }
.track { display:block; flex:1; height:.55em; background:var(--vp-c-divider); }
.track > span { display:block; background:var(--ink); height:100%; }
.entry:not(.excluded) + .excluded { border-top:2px dashed var(--vp-c-text-2); }
.entry.excluded, .excluded strong { color:var(--vp-c-text-2); background:none; }
.sum, .compare { display:flex; flex-wrap:wrap; align-items:baseline; column-gap:.7em; }
.sum { padding:.55em .7em; color:var(--ink); background:var(--paper); font-weight:600; }
.sum strong { font-size:1.25em; margin-left:auto; color:var(--ink); }
.compare { margin:.5em 0; column-gap:1.5em; }
@container (max-width:29rem) {
  .switches { grid-template-columns:1fr; }
  .entry { grid-template-columns:2.4em 2.5em 1fr; }
  .amount { gap:.15em; }
  .sum { padding:.4em; }
}
</style>
