<script setup>
import { computed, ref } from 'vue'

const middle=ref(20)
const rows=computed(()=>[
  {label:'甲',name:'正确',count:24},
  {label:'乙',name:'错误',count:middle.value},
  {label:'丙',name:'错误',count:40-middle.value}
])
const leaders=computed(()=>{
  const high=Math.max(...rows.value.map(r=>r.count))
  return rows.value.filter(r=>r.count===high).map(r=>r.label)
})
</script>

<template>
  <section class="study" aria-label="六十四份回答的共识">
    <div class="kv"><strong>正确答案固定为甲</strong><span>24 / 64 = 37.5%</span></div>
    <div class="ballots">
      <div v-for="r in rows" :key="r.label" class="choice" :data-label="r.label">
        <span>{{r.label}} · {{r.name}}</span>
        <div class="rail" aria-hidden="true"><i :style="{width:r.count*100/64+'%'}"></i></div>
        <b>{{r.count}} 票</b>
      </div>
    </div>
    <label>把 40 张错票中的几张给乙？
      <input type="range" min="0" max="40" step="1" v-model.number="middle" :aria-valuetext="middle+' 张给乙，'+(40-middle)+' 张给丙'">
    </label>
    <div class="tools">
      <button type="button" @click="middle=20">各分一半</button>
      <button type="button" @click="middle=24">乙得 24 票</button>
      <button type="button" @click="middle=40">全给乙</button>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <b>乙 {{middle}} 票，丙 {{40-middle}} 票。</b>
      <span v-if="leaders.length>1">{{leaders.join('和')}}并列第一，怎样交卷还要看平票规则。</span>
      <span v-else>提交{{leaders[0]}}，这道题{{leaders[0]==='甲'?'答对':'答错'}}。</span>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.ballots { margin:.9em 0; }
.choice { display:grid; grid-template-columns:5em 1fr 3.4em; align-items:center; gap:.5em; margin:.45em 0; }
.choice b { text-align:right;white-space:nowrap; }
.rail {height:.8em;background:var(--tint);position:relative;}
.rail i {display:block;background:var(--alt);height:100%;}
.choice:first-child i {background:var(--mark);}
.rail::after {content:'';position:absolute;left:37.5%;top:-.15em;bottom:-.15em;border-left:1px dashed var(--vp-c-text-1);}
label { display:block; }
input { display:block; appearance:auto; accent-color:var(--mark); width:100%; min-width:0; height:2rem; margin:.25em 0 .75em; cursor:pointer; }
input:focus-visible {outline:2px solid var(--mark);outline-offset:2px;}
@container(max-width:18em){
  .choice { grid-template-columns:1fr auto; gap:.25em; }
  .rail { grid-area:2/1/3/3; }
}
</style>
