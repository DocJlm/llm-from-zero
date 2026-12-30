<script setup>
import { computed, ref } from 'vue'
import { batchPerplexity, capacities } from '../utils/batch-perplexity.mjs'

const capacity = ref(16)
const position = ref(65)
const data = computed(() => batchPerplexity(capacity.value, position.value))
const scores = computed(() => [
  { label: '各批等权', value: data.value.byBatch, weight: data.value.batchDenominator },
  { label: '各目标等权', value: data.value.byTarget, weight: 65 }
])
</script>

<template>
  <section class="ppl-order" aria-label="只移动一条难样本">
    <div class="controls">
      <div class="caption">每批最多几条？</div>
      <div class="sizes" role="group" aria-label="每批最多几条">
        <button v-for="n in capacities" :key="n" type="button"
          :aria-pressed="capacity === n" @click="capacity = n">{{ n }}</button>
      </div>
      <div class="where">
        <span class="caption">难样本的位置</span>
        <span class="number">{{ position }} / 65</span>
      </div>
      <div class="strip" aria-hidden="true">
        <span v-for="g in data.groups" :key="g.first" class="block"
          :class="{ active: g.hot }" :style="{ flexGrow: g.size }">
          <i v-for="j in g.size" :key="j" :class="{ hard: g.first+j-1 === position }"></i>
        </span>
      </div>
      <div class="move">
        <button type="button" :disabled="position === 1" @click="position=1">最前</button>
        <input type="range" min="1" max="65" step="1" v-model.number="position"
          aria-label="难样本的位置" :aria-valuetext="'第'+position+'条，共 65 条'" />
        <button type="button" :disabled="position === 65" @click="position=65">最后</button>
      </div>
    </div>
    <div role="status" aria-atomic="true" class="result">
      <div class="location">共 {{ data.groups.length }} 批。难样本在第 {{ data.active.number }} 批，
        这批有 <strong>{{ data.active.size }}</strong> 条。</div>
      <div class="key">甲的 PPL 越低越好，虚线标出乙的 PPL <b>3.000</b>。</div>
      <div v-for="row in scores" :key="row.label" class="method">
        <div class="line">
          <strong>{{ row.label }}</strong>
          <strong class="number">{{ row.value.toFixed(3) }}</strong>
        </div>
        <div class="ruler" aria-hidden="true">
          <div class="bar" :class="{ over: row.value > data.reference }"
            :style="{width: Math.min(100, row.value / 8 * 100) + '%'}"></div>
          <i></i>
        </div>
        <div class="line detail">
          <span>难样本权重 <b>1/{{ row.weight }}</b></span>
          <b>{{ row.value > data.reference ? '乙' : '甲' }}更好</b>
        </div>
      </div>
      <div class="explain">
        <template v-if="data.flipped">名次换了。单独成批的那一条拿到了整批的分量。</template>
        <template v-else-if="data.batchDenominator === 65">每批一样大。两种算法给每条样本的权重相同。</template>
        <template v-else>名次相同，分数仍有差别。按批平均时，换个位置就可能改变权重。</template>
      </div>
    </div>
  </section>
</template>

<style scoped>
.ppl-order {
  --ink: var(--vp-c-text-1);
  --accent: #00695f;
  --hot: #b6480e;
  --track: #e5ebea;
  --idle: #a4b5b4;
  container-type: inline-size;
  margin: 1.5rem 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  font-variant-numeric: tabular-nums;
  line-height: 1.6;
  color: var(--ink);
}
.dark .ppl-order {
  --accent: #72dfc5;
  --hot: #ffab6f;
  --track: #363e40;
  --idle: #687b7b;
}
.controls, .result { padding: clamp(12px,4cqi,22px); }
.controls { border-bottom: 1px solid var(--vp-c-divider); }
.caption, .number { font-weight: 650; }
.sizes { display: grid; grid-template-columns: repeat(6, minmax(0,1fr)); gap: 6px; margin: 8px 0 18px; }
button {
  min-height: 44px;
  padding: 4px;
  color: var(--ink);
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 7px;
  font: inherit;
  line-height: 1.35;
}
button:enabled:hover, button[aria-pressed="true"] { border-color: var(--accent); }
button[aria-pressed="true"] {
  font-weight: 700;
  color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent);
  background-color: color-mix(in srgb, var(--accent) 9%, transparent);
}
button:disabled { color: var(--vp-c-text-2); cursor: default; background: var(--vp-c-bg-soft); }
button:focus-visible, input:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.move { display: grid; grid-template-columns: auto minmax(0,1fr) auto; gap: 10px; align-items: center; }
.move button { padding-inline: 12px; }
input[type="range"] { width: 100%; min-width: 0; height: 44px; accent-color: var(--hot); cursor: pointer; }
.where, .line { display: flex; gap: 4px 12px; align-items: baseline; justify-content: space-between; flex-wrap: wrap; }
.where .number { color: var(--hot); }
.strip, .block { display: flex; align-items: flex-end; }
.strip { height: 42px; gap: 5px; margin: 7px 0 9px; }
.block { flex-basis: 0; min-width: 0; gap: 1px; height: 100%; }
.block i { flex: 1 1 0; min-width: 0; background: var(--idle); height: 46%; }
.block.active i { background: var(--accent); height: 62%; }
.block.active .hard { background: var(--hot); height: 100%; box-shadow: 0 0 0 1px var(--hot); }
.location strong { color: var(--accent); }
.key, .detail { color: var(--vp-c-text-2); font-size: .91em; }
.key { margin-top: 7px; }
.key b, .detail b, .number { white-space: nowrap; color: var(--ink); }
.method { margin-top: 15px; }
.line .number { font-size: 1.16em; }
.ruler { position: relative; height: 13px; background: var(--track); margin: 6px 0 8px; }
.ruler i { position: absolute; left: 37.5%; top: -4px; bottom: -4px; border-left: 2px dashed var(--ink); }
.bar { height: 100%; background: var(--accent); }
.bar.over { background: repeating-linear-gradient(120deg,var(--hot) 0 6px,transparent 6px 9px); }
.explain { margin-top: 16px; border-top: 1px solid var(--vp-c-divider); padding-top: 12px; }
@media (prefers-reduced-motion: no-preference) {
  .bar { transition: width .16s ease-out; }
}
@container (max-width: 22em) {
  .sizes { grid-template-columns: repeat(3,minmax(0,1fr)); }
  .move { gap: 8px; }
  .move button { padding-inline: 6px; }
  .strip { gap: 3px; }
}
</style>
