<script setup>
import { computed, ref } from 'vue'
import { compareDraw } from '../utils/source-resample.mjs'
const picks = ref([2,2,1])
const scores = computed(()=>compareDraw(picks.value))
</script>

<template>
  <section class="study source-resample" aria-label="复制整组，再选平均差的分母">
    <strong>每次抽中哪一组？</strong>
    <div class="quiet">g1 有两题，g2 有一题，g3 有三题。题差按 B 减 A 计算。</div>
    <div class="picks">
      <div v-for="(pick,i) in picks" :key="i" role="group" :aria-label="'第 '+(i+1)+' 次选择'">
        <span>第 {{ i+1 }} 次</span>
        <button v-for="id in 3" :key="id" type="button" :aria-pressed="id===pick" @click="picks[i]=id">g{{ id }}</button>
      </div>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <div>展开每道题</div>
        <div class="values">{{ scores.differences }}</div>
        <div class="kv">总差与题数 <b>{{ scores.total }} ÷ {{ scores.count }}</b></div>
        <div class="kv">按题平均 <b>{{ scores.item }}</b></div>
      </div>
      <div class="result">
        <div>先求每组的均值</div>
        <div class="values">{{ scores.means }}</div>
        <div class="kv">按三组平均 <b>{{ scores.group }}</b></div>
      </div>
    </div>
    <button class="reset" type="button" @click="picks=[2,2,1]">回到课文的抽法</button>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.picks { margin:.9em 0; }
.picks>div { display:grid; grid-template-columns:3.7em repeat(3,minmax(0,1fr)); gap:.3em; align-items:center; margin:.35em 0; }
.study button { min-height:44px; padding:.2em .1em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.study .reset { margin-top:.7em; padding:.35em .8em; }
.quiet { margin-top:.35em; }
.values { overflow-wrap:anywhere; margin:.2em 0 .4em; }
.kv:last-child { color:var(--mark); font-weight:600; }
@container(max-width:12em) {
  .picks>div { grid-template-columns:repeat(3,1fr); }
  .picks span { grid-column:1/-1; }
}
</style>
