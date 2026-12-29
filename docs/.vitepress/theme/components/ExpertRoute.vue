<script setup>
import { computed, ref } from 'vue'
import { expertRoute } from '../utils/expert-route.mjs'
const id = ref(2)
const row = computed(()=>expertRoute(id.value))
const names = ['源端打包','目的端接收','按专家排列','还原来源块','源端收回']
const vector = a => '['+a.join(', ')+']'
</script>

<template>
  <section class="study expert-route" aria-label="追踪八条专家路径">
    <strong>选择 route_id</strong>
    <div class="ids" role="group" aria-label="派工单编号">
      <button type="button" v-for="n of 8" :key="n" :aria-pressed="id===n-1" @click="id=n-1">{{ n-1 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv"><b>token {{ row.token }} → expert {{ row.expert }}</b><b>门权 {{ row.gate }}</b></div>
      <p class="quiet">每格写的是路径编号，按当前缓冲区的行号从左到右排。着色的一格是所选路径。</p>
      <div v-for="(ids,i) of row.stages" :key="i" class="step">
        <span>{{ names[i] }} · owner {{ i===0 || i===4 ? row.src : row.dst }}</span>
        <div><b v-for="n of ids" :key="n" :class="{active:n===id}">{{ n }}</b></div>
      </div>
      <div class="details">
        <div class="kv"><span>专家输出</span><b>{{ vector(row.z) }}</b></div>
        <div class="kv"><span>带权返回值</span><b>{{ vector(row.weighted) }}</b></div>
        <div class="kv"><span>这条路径的 dX</span><b>{{ vector(row.dx) }}</b></div>
      </div>
      <div class="result">
        <strong>与路径 {{ row.other }} 合并</strong>
        <div class="kv">原 token 输出 <b>{{ vector(row.y) }}</b></div>
        <div class="kv">原 token 的 dX <b>{{ vector(row.totalDx) }}</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.ids { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:.4em; margin:.55em 0 1em; }
.study button { min-height:44px; padding:.25em .1em; }
.study button[aria-pressed=true],.step .active { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.step { display:grid; grid-template-columns:1fr 1.05fr; align-items:center; gap:.35em; padding:.45em 0; border-top:1px solid var(--vp-c-divider); }
.step div { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.3em; }
.step b { text-align:center; padding:.15em; border-radius:.24em; background:var(--tint); }
.details { margin-top:1em; }
@container (max-width:29em) {
  .ids { grid-template-columns:repeat(4,minmax(0,1fr)); }
  .step { grid-template-columns:1fr; }
}
</style>
