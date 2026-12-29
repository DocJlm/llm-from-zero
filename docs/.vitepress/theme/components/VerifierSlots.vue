<script setup>
import { computed, ref } from 'vue'
import { selectionCounts } from '../utils/verifier-slots.mjs'
const n = ref(2)
const score = ref(3)
const counts = computed(() => selectionCounts(n.value, score.value))
</script>

<template>
  <section class="study verifier-slots" aria-label="从四个生成槽位抽样再排序">
    <div class="cards">
      <span>甲 · 答对<b>2 分</b></span>
      <span>乙 · 答错<b>{{ score }} 分</b></span>
      <span>丙 · 未完成<b>空位</b></span>
      <span>丁 · 未完成<b>空位</b></span>
    </div>
    <div class="tools">
      <label>抽几张
        <select v-model.number="n">
          <option v-for="k in 4" :key="k" :value="k">{{ k }} 张</option>
        </select>
      </label>
      <label>乙得几分
        <select v-model.number="score">
          <option v-for="k in [3,2,1]" :key="k" :value="k">{{ k }} 分</option>
        </select>
      </label>
    </div>
    <div role="status" aria-atomic="true">
      <div v-for="[key, name] in [['seen','抽到甲'],['won','选中甲'],['lost','有甲却选了乙'],['empty','没有可选答案']]" :key="key" class="stat">
        <span>{{ name }}</span><b>{{ counts[key] }} / {{ counts.total }}</b>
        <div class="bar" aria-hidden="true">
          <i v-for="i in counts.total" :key="i" :class="{filled: i <= counts[key]}" />
        </div>
      </div>
      <p class="quiet">每格代表一种排列。每行单独计数，行与行不能相加。</p>
      <p class="example" v-if="counts.lost">例如抽到 {{ counts.example }}。{{ score === 2 ? '两份同分，乙先出现。' : '乙分数更高。' }}最后选了乙。</p>
      <p class="example" v-else>这一档只要抽到甲，就能选中甲。</p>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.cards { display:grid; gap:.5em; grid-template-columns:repeat(4,1fr); margin-bottom:1em; }
.cards span { background:var(--tint); padding:.45em; border-radius:.4em; font-size:.9em; }
.cards b { display:block; }
.tools select { min-height:44px; }
.stat { display:grid; grid-template-columns:1fr auto; gap:.2em .5em; margin:.85em 0; }
.bar { display:grid; grid-template-columns:repeat(24,minmax(0,1fr)); gap:2px; grid-column:1/-1; }
.bar i { height:.8em; background:var(--vp-c-divider); }
.bar .filled { background:var(--mark); }
.stat:nth-child(3) .filled { background:var(--alt); }
@container (max-width:32em) {
  .cards { grid-template-columns:repeat(2,minmax(0,1fr)); }
}
@container (max-width:16em) {
  .stat { font-size:.9em; }
  .cards { grid-template-columns:1fr; }
  .cards span { display:flex; justify-content:space-between; flex-wrap:wrap; }
}
</style>
