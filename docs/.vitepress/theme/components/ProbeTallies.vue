<script setup>
import {computed,ref} from 'vue'
import table from '../data/probe-types.json'

const split = ref('dev')
const subset = ref('all')
const seed = ref(1)
const group = computed(() => table[split.value][subset.value])
const scores = computed(() => {
  const {positions,types,hits,by_type} = group.value
  return [
    {label:'每个位置一票',base:positions,unit:'个位置',a:hits[0]/positions,b:hits[seed.value]/positions},
    {label:'每个词形一票',base:types,unit:'种词形',a:by_type[0],b:by_type[seed.value]}
  ]
})
const integer = n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',')
const percent = v=>(v*100).toFixed(2)+'%'
const diff = v=>(v<0?'−':v>0?'+':'')+(100*Math.abs(v)).toFixed(2)
</script>

<template>
  <section class="tallies" aria-label="给位置和词形分别计分">
    <div class="filters">
      <label>数据划分
        <select v-model="split"><option value="dev">开发集</option><option value="test">测试集</option></select>
      </label>
      <label>词形在训练中的情况
        <select v-model="subset">
          <option value="all">全部词形</option>
          <option value="seen">出现过</option>
          <option value="unseen">没出现过</option>
          <option value="single_train_tag">只有一种真实词性</option>
          <option value="several_train_tags">有多种真实词性</option>
        </select>
      </label>
      <label>控制种子
        <select v-model.number="seed"><option :value="1">17</option><option :value="2">29</option></select>
      </label>
    </div>
    <div aria-live="polite">
      <div class="scale" aria-hidden="true"><span>0%</span><span>50%</span><span>100%</span></div>
      <div v-for="s in scores" :key="s.label" class="result">
        <div class="heading"><b>{{ s.label }}</b><span class="count">{{ integer(s.base) }} {{ s.unit }}</span></div>
        <div class="ruler" v-for="(v,i) in [s.a,s.b]" :key="i" :class="{control:i}">
          <span>{{ i?'控制':'真实' }}</span>
          <div aria-hidden="true"><i :style="{width:v*100+'%'}"></i></div>
          <strong>{{ percent(v) }}</strong>
        </div>
        <div class="gap">真实减控制 <b>{{ diff(s.a-s.b) }}</b> 个百分点</div>
      </div>
      <p>按位置数，真实词性答对 <strong>{{ integer(group.hits[0]) }}</strong> 个，控制标签答对 <strong>{{ integer(group.hits[seed]) }}</strong> 个。差值用未舍入的比例相减，最后保留两位小数。</p>
    </div>
  </section>
</template>

<style scoped>
.tallies {
  border-block:2px solid var(--vp-c-divider); margin:1.4em 0; padding:1em 0;
  --observed:#086196; --control:#995016;
  line-height:1.6; font-variant-numeric:tabular-nums; container-type:inline-size;
}
.dark .tallies { --observed:#7dceff; --control:#f5b572; }
.filters { display:grid; grid-template-columns:1fr 1.8fr .9fr; gap:.65em; }
.filters label { display:grid; gap:.28em; align-content:end; font-size:.92em; font-weight:600; min-width:0; }
.filters select { appearance:auto; width:100%; min-width:0; border:1px solid var(--vp-c-divider); padding:.35em;
  border-radius:4px; font:inherit; color:inherit; background:var(--vp-c-bg); }
.filters select:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.result { border-top:1px solid var(--vp-c-divider); padding:.8em 0; }
.heading { display:flex; flex-wrap:wrap; gap:.35em; justify-content:space-between; }
.scale { display:grid; grid-template-columns:1fr auto 1fr; margin:1em 4.9em .1em 3.05em; color:var(--vp-c-text-2); }
.scale span { font-size:.82em; }
.scale span:last-child { text-align:right; }
.count { color:var(--vp-c-text-2); }
.ruler { display:grid; grid-template-columns:2.5em 1fr 4.35em; gap:.55em; align-items:center; margin:.45em 0; color:var(--observed); }
.ruler.control { color:var(--control); }
.ruler div { position:relative; background:var(--vp-c-bg-soft); height:.75em; }
.ruler div::after { position:absolute; content:''; left:50%; top:-.15em; bottom:-.15em; width:1px; background:var(--vp-c-text-2); opacity:.56; }
.ruler i { display:block; height:100%; background:currentColor; }
.ruler strong { text-align:right; white-space:nowrap; }
.gap { font-size:.94em; }
.tallies p { margin:.15em 0 0; color:var(--vp-c-text-2); }
@container (max-width: 30em) {
  .filters { grid-template-columns:1fr 1fr; }
  .filters label:nth-child(2) { grid-column:1/-1; grid-row:2; }
}
@container (max-width: 17.5em) {
  .scale { display:none; }
  .filters { margin-bottom:1em; }
  .ruler { grid-template-columns:auto 1fr; gap:.18em .4em; }
  .ruler div { grid-column:1/-1; grid-row:2; }
}
</style>
