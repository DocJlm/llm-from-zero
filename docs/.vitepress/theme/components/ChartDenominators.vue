<script setup>
import { ref, computed } from 'vue'
import results from '../data/answer-units.json'

const {totals,by_size:groups}=results.charts
const selected=ref([1])
function choose(count,checked){
  const rest=selected.value.filter(n=>n!==count)
  selected.value=checked?[...rest,count]:rest
}
const names={questions:'原始行等权',images:'每幅图等权',distinct:'合并相同行'}
const scores=computed(()=>Object.entries(names).map(([key,label])=>{
  const hits=groups.reduce((s,g)=>s+(selected.value.includes(g.count)?g[key]:0),0)
  return {key,label,hits,total:totals[key],rate:hits*100/totals[key]}
}))
const number=n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,',')
</script>

<template>
  <section class="study" aria-label="同一份答卷的三种平均">
    <strong>勾选哪些图上的记录全部答对</strong>
    <div class="quiet">分组按原始行数固定。没有勾选的组全部答错。</div>
    <div class="choices">
      <label v-for="g in groups" :key="g.count">
        <input type="checkbox" :value="g.count" :checked="selected.includes(g.count)"
               @change="choose(g.count,$event.target.checked)">
        <b>每图 {{g.count}} 行</b>
        <span>{{g.images}} 幅图</span>
      </label>
    </div>
    <div class="tools">
      <button type="button" @click="selected=[1]">仅一行</button>
      <button type="button" @click="selected=[5]">仅五行</button>
      <button type="button" @click="selected=groups.map(g=>g.count).filter(n=>!selected.includes(n))">反选</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div v-for="s in scores" :key="s.key" class="score" :data-unit="s.key">
        <div class="kv"><strong>{{s.label}}</strong><div class="figures">
          <span>{{number(s.hits)}} / {{number(s.total)}}</span><b>{{s.rate.toFixed(2)}}%</b>
        </div></div>
        <div aria-hidden="true" class="track"><div :style="{width:s.rate+'%'}"></div></div>
      </div>
      <div class="result">按图比按原始行{{scores[1].rate>scores[0].rate?'高':scores[1].rate<scores[0].rate?'低':'相差'}}
        <b>{{Math.abs(scores[1].rate-scores[0].rate).toFixed(2)}}</b> 个百分点。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices { display:grid; grid-template-columns:repeat(5,1fr); margin:.6em 0 .8em; gap:.35em; }
.choices label { display:flex;flex-direction:column;align-items:center;gap:.16em;cursor:pointer;
  background:var(--tint);border-radius:.4em;padding:.55em .25em; }
.choices label:has(input:checked) {background:var(--vp-c-brand-soft);}
.choices input {appearance:auto;width:1.16em;height:1.16em;accent-color:var(--mark);font:inherit;}
.choices input:focus-visible {outline:2px solid var(--mark);outline-offset:3px;}
.choices span {color:var(--vp-c-text-2);font-size:.9em;}
.figures {display:flex;gap:.1em .8em;flex-wrap:wrap;justify-content:space-between;}
.figures b {min-width:4.7em;text-align:right;}
.score {margin:.85em 0;}
.track {height:.58em;background:var(--vp-c-divider);border-radius:.15em;overflow:hidden;margin-top:.23em;}
.track div {height:100%; background:var(--mark);}
[data-unit="images"] .track div {background:var(--alt);}
[data-unit="distinct"] .track div {background:repeating-linear-gradient(-45deg,var(--mark) 0 4px,var(--vp-c-brand-soft) 4px 6px);}
@container(max-width:29em) {
  .choices {grid-template-columns:1fr;}
  .choices label {flex-direction:row;justify-content:space-between;flex-wrap:wrap;gap:.1em .45em;padding:.36em .55em;}
  .figures {width:100%;}
}
</style>
