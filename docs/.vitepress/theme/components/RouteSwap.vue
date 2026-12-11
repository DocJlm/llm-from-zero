<script setup>
import { computed, ref } from 'vue'

const ids = Array.from('ABCDEFGHIJ')
const correct = id => 'ABCDEFG'.includes(id)
const long = ref(['A','B','C'])
const short = computed(()=>ids.filter(id=>!long.value.includes(id)))
const sendShort = ref('C')
const sendLong = ref('J')
const tallies = computed(()=>[
  { label:'短路', hits:short.value.filter(correct).length, seen:7 },
  { label:'长路', hits:long.value.filter(correct).length, seen:3 }
])
function swap(){
  const a=sendShort.value, b=sendLong.value
  long.value=long.value.map(v=>v===a?b:v).sort()
  sendShort.value=b
  sendLong.value=a
}
function reset(){
  long.value=['A','B','C']
  sendShort.value='C'
  sendLong.value='J'
}
</script>

<template>
  <section class="study" aria-label="换两题的路线">
    <div class="kv"><strong>10 道题，长路接 3 题</strong><span>总共答对 7 题</span></div>
    <div class="board">
      <div v-for="id in ids" :key="id" :class="{long:long.includes(id)}" class="card">
        <b>{{id}}</b><span>{{long.includes(id)?'长':'短'}}</span><span>{{correct(id)?'对':'错'}}</span>
      </div>
    </div>
    <div class="tools">
      <label>长路交出
        <select v-model="sendShort"><option v-for="i in long" :key="i" :value="i">{{i}}</option></select>
      </label>
      <label>短路交出
        <select v-model="sendLong"><option v-for="i in short" :key="i" :value="i">{{i}}</option></select>
      </label>
      <button type="button" class="main" @click="swap">交换两题</button>
      <button type="button" @click="reset">重置</button>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="quiet">长路现在接 {{ long.join('、') }}，只保留每道题走过的那一路</div>
      <div v-for="r in tallies" :key="r.label" class="tally">
        <strong>{{r.label}}</strong>
        <div class="counts"><span>已见结果</span><b>{{r.hits}} / {{r.seen}}</b></div>
        <div class="counts"><span>接全部题可能答对</span><b>{{r.hits}} 至 {{r.hits+10-r.seen}} 题</b></div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.board { display:grid; grid-template-columns:repeat(10,1fr); gap:.32em; margin:.7em 0 1em; }
.card { display:grid; text-align:center; font-size:.92em; padding:.24em 0; border:1px solid var(--vp-c-divider);
  border-top:.2em solid var(--vp-c-text-2); border-radius:.25em; }
.card b { font-size:1.12em; }
.long { border-top-color:var(--mark); color:var(--mark); background:var(--vp-c-brand-soft); }
.tally { display:grid; grid-template-columns:3em 1fr 1.4fr; align-items:center; margin-top:.45em; padding-top:.45em;
  border-top:1px solid var(--vp-c-divider); gap:.3em 1.1em; }
.counts { display:flex; flex-wrap:wrap; align-items:baseline; gap:0 .5em; justify-content:space-between; }
.counts span { color:var(--vp-c-text-2); font-size:.92em; }
.counts b { white-space:nowrap; }
@container (max-width:30em) { .board {grid-template-columns:repeat(5,1fr);} .tally {grid-template-columns:1fr;} }
</style>
