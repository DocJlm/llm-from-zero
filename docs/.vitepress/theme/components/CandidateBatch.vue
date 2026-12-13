<script setup>
import { computed, ref } from 'vue'
import { candidateBatch } from '../utils/candidate-batch.mjs'

const size = ref(4)
const both = ref(false)
const temperature = ref(1)
const view = computed(() => candidateBatch(size.value, both.value, temperature.value))
const direction = value => value > 0 ? '压低' : value < 0 ? '推高' : '不变'
const signed = value => (value > 0 ? '+' : '') + value.toFixed(4)
const pct = value => (100 * value).toFixed(1) + '%'
</script>

<template>
  <section class="study batch" aria-label="比较一次更新中的批内候选">
    <div class="switches">
      <div class="choice" role="group" aria-label="每个微批的大小">
        <span>每批几对</span>
        <button v-for="n in [1, 2, 4]" :key="n" type="button"
                :aria-pressed="n === size" @click="size = n">{{ n }} 对</button>
      </div>
      <div class="choice" role="group" aria-label="标为正例的资料">
        <span>正例</span>
        <button type="button" :aria-pressed="!both" @click="both = false">只认 T01</button>
        <button type="button" :aria-pressed="both" @click="both = true">也认 T05</button>
      </div>
      <div class="choice" role="group" aria-label="温度">
        <span>温度</span>
        <button v-for="t in [1, 0.5]" :key="t" type="button"
                :aria-pressed="temperature === t" @click="temperature = t">{{ t }}</button>
      </div>
    </div>
    <div class="question">甲组这次实际更新了几次？</div>
    <div class="quiet">分成 {{ view.microbatches }} 批，合计更新一次。第一问能比较 {{ size }} 份资料。</div>
    <div class="strips">
      <div v-for="row in view.rows" :key="row.id" class="row"
           :class="{ off: !row.active, yes: row.correct, no: row.active && !row.correct }">
        <div class="meta"><b>{{ row.id }}</b><span>{{ row.text }}</span>
          <span class="raw">内积 {{ row.score }}</span>
        </div>
        <div v-if="row.active" class="measure">
          <div class="track" aria-hidden="true"><i :style="{width: (row.share*100)+'%'}"></i></div>
          <div class="values">
            <span>{{ row.correct ? '正例' : '负例' }} · {{ pct(row.share) }}</span>
            <span>梯度 {{ signed(row.gradient) }} · {{ direction(row.gradient) }}</span>
          </div>
        </div>
        <div v-else class="away">在第 {{ row.group + 1 }} 批，未参与这次比较</div>
      </div>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="totals">
        <span>正例合计 <b>{{ pct(view.mass) }}</b></span>
        <span>第一问损失 <b>{{ view.loss.toFixed(4) }}</b></span>
      </div>
      <div v-if="size === 1">只有 T01 可选。分数再低也独占 100%，这一项给不出区分资料的信号。</div>
      <div v-else-if="size === 2">T05 在下一批。即使也认它，第一问仍只在 T01 和 T03 之间分配份额。</div>
      <div v-else-if="both">T05 也能回答问题。它的份额没变，梯度转为负，更新方向变成推高。</div>
      <div v-else>T05 分数最高，却被当作负例。点「也认 T05」，观察它的梯度符号。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.batch {
  --mark:#14604f;
  --warn:#994420;
  --wash:#e9f5ee;
  --bed:#e4e7e9;
}
.dark .batch { --mark:#8ddfc5; --warn:#ffb189; --wash:#14362f; --bed:#3e434a; }
.switches, .strips { display:grid; gap:.5em; }
.choice, .meta, .values, .totals { display:flex; flex-wrap:wrap; align-items:baseline; gap:.3em .5em; }
.choice { align-items:center; }
.choice span { flex:0 0 5em; color:var(--vp-c-text-2); }
.choice button { min-height:2.65em; min-width:3.8em; }
.choice button[aria-pressed=true] {
  color:var(--vp-c-bg);
  background:var(--mark);
  border-color:var(--mark);
}
.question { font-size:1.12em; font-weight:650; margin-top:1.1em; }
.strips { margin-block:.75em; gap:0; }
.row { padding:.62em 0; border-top:1px solid var(--vp-c-divider); }
.yes { --ink:var(--mark); }
.no { --ink:var(--warn); }
.off, .raw, .away { color:var(--vp-c-text-2); }
.meta b { color:var(--ink,inherit); font-family:var(--vp-font-family-mono); }
.raw { margin-left:auto; }
.raw, .values, .away { font-size:.9em; }
.track { height:.48em; background:var(--bed); margin:.34em 0; }
.track i { display:block; background:var(--ink); height:100%; }
.values, .totals { justify-content:space-between; }
.values span { color:var(--ink); }
.result { border-left:.22em solid var(--mark); background:var(--wash); margin-top:.25em; }
.totals { margin-bottom:.36em; color:var(--mark); }
@container (max-width:24rem) {
  .choice { gap:.3em; }
  .choice span { flex-basis:100%; font-size:.9em; }
  .choice button { font-size:.91em; padding:.32em .48em; min-width:3.3em; }
  .meta { gap:.12em .4em; }
  .values { gap:.08em .45em; }
}
</style>
