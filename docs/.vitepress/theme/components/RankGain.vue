<script setup>
import { computed, ref } from 'vue'
import { mappings, pairs, rankGain } from '../utils/rank-gain.mjs'

const rule = ref('linear')
const depth = ref(3)
const names = ['甲', '乙']
const setting = computed(() => mappings.find(m => m.id === rule.value))
const boards = computed(() => pairs.map(order => rankGain(order, rule.value, depth.value)))
const margin = computed(() => boards.value[0].ndcg - boards.value[1].ndcg)
const show = n => n.toFixed(4)
function reset() {
  rule.value = 'linear'
  depth.value = 3
}
</script>

<template>
  <section class="study compare-gains" aria-label="同样四份资料，两张榜单">
    <div class="kv">
      <strong>哪张榜单得分高？</strong>
      <button type="button" class="reset" @click="reset">重来</button>
    </div>
    <div class="selectors">
      <div role="group" aria-label="增益规则">
        <button type="button" v-for="m in mappings" :key="m.id"
          :aria-pressed="rule === m.id" @click="rule = m.id">{{ m.name }}</button>
      </div>
      <div role="group" aria-label="取前几名">
        <button type="button" v-for="n in 4" :key="n"
          :aria-pressed="depth === n" @click="depth = n">前 {{ n }}</button>
      </div>
    </div>
    <div class="scale">
      <span>每份的增益</span>
      <b v-for="(value,j) in setting.values" :key="j">{{ 'ABCD'[j] }} {{ value }}</b>
    </div>
    <div class="board">
      <div class="line labels"><b>甲的贡献</b><span>名次</span><b>乙的贡献</b></div>
      <div v-for="i in 4" :key="i" class="line" :class="{outside: i > depth, limit: i === depth && i < 4}">
        <span class="rank">{{ i }}</span>
        <div v-for="(b,j) in boards" :key="j" :class="['entry', j ? 'right' : 'left']">
          <div class="numbers">
            <strong>{{ b.rows[i-1].doc }}</strong>
            <span>{{ i > depth ? '线外' : show(b.rows[i-1].value) }}</span>
          </div>
          <div aria-hidden="true" class="track"><i :style="{width: (b.rows[i-1].fraction*100)+'%'}" /></div>
        </div>
      </div>
    </div>
    <div class="explain">横条用同一把尺，满格是 {{ setting.values[0] }}。把各自的总分除以理想榜的 {{ show(boards[0].idcg) }}。</div>
    <div class="results" role="status" aria-atomic="true">
      <div v-for="(b,j) in boards" :key="j" class="total">
        {{ names[j] }} · {{ show(b.dcg) }}
        <b>{{ show(b.ndcg) }}</b>
      </div>
      <div class="lead">nDCG@{{ depth }}，{{ margin > 0 ? '甲' : '乙' }}领先 {{ show(Math.abs(margin)) }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.compare-gains {
  --mark:#0d6259; --second:#954310; --fill:#e5f4ef; --second-fill:#fff0e5;
}
.dark .compare-gains {
  --mark:#9ee7d9; --second:#ffc496; --fill:#163b36; --second-fill:#472b1c;
}
.compare-gains button { min-height:44px; padding:.28em .55em; }
.selectors { display:flex; flex-wrap:wrap; gap:.65em 1.2em; margin:.9em 0; }
[role="group"] { display:flex; flex:1 1 auto; gap:.3em; }
[role="group"] button { flex:1 0 auto; }
.compare-gains button[aria-pressed="true"] { background:var(--mark); border-color:var(--mark); color:var(--vp-c-bg); }
.scale { display:flex; justify-content:space-between; flex-wrap:wrap; gap:.2em .6em; padding-bottom:.75em; }
.board { border-block:1px solid var(--vp-c-divider); }
.line { display:grid; grid-template-columns:minmax(0,1fr) 3.5em minmax(0,1fr); align-items:center; padding:.36em 0; }
.labels { font-size:.94em; text-align:center; }
.labels b:first-child,.left { color:var(--mark); }
.labels b:last-child,.right { color:var(--second); }
.rank { grid-row:1; grid-column:2; text-align:center; font-weight:bold; }
.entry { min-width:0; padding:0 .2em; }
.numbers { display:flex; align-items:baseline; justify-content:space-between; gap:.2em; }
.left .numbers { flex-direction:row-reverse; }
.track { height:.36em; margin-top:.12em; display:flex; background:var(--vp-c-bg-soft); }
.left .track { justify-content:flex-end; }
.track i { display:block; background:currentColor; }
.limit { border-bottom:2px dashed var(--vp-c-text-2); padding-bottom:.6em; }
.outside, .outside .entry { color:var(--vp-c-text-2); }
.outside .track { visibility:hidden; }
.explain { font-size:.9em; color:var(--vp-c-text-2); margin:.7em 0; }
.results { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); text-align:center; }
.total { padding:.45em .1em; font-size:.9em; color:var(--mark); background:var(--fill); }
.total + .total { color:var(--second); background:var(--second-fill); }
.total b { display:block; font-size:1.55em; }
.lead { grid-column:1/-1; font-weight:bold; margin-top:.5em; }
@container (max-width: 24em) {
  .line { grid-template-columns:minmax(0,1fr) 2.45em minmax(0,1fr); }
  .compare-gains button { padding:.32em .2em; font-size:.86em; }
  .numbers { font-size:.9em; }
  .scale span { width:100%; }
  .total { font-size:.84em; }
  .total b { font-size:1.36em; }
}
@container (max-width: 15em) {
  .numbers, .left .numbers { justify-content:center; gap:.45em; flex-wrap:wrap; }
  .line { grid-template-columns:minmax(0,1fr) 2em minmax(0,1fr); }
  .lead { font-size:.9em; }
}
</style>
