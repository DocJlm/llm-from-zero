<script setup>
import { computed, ref } from 'vue'
import { maskSuffixes } from '../utils/suffix-mask.mjs'
const prefix=ref('')
const topOne=ref(false)
const example=computed(()=>maskSuffixes(prefix.value, topOne.value))
</script>

<template>
  <section class="study suffix-mask" aria-label="逐个拼接候选片段">
    <strong>值的开头已经写了什么？</strong>
    <div class="tools" role="group" aria-label="已写的值">
      <button v-for="p in ['','un','k']" :key="p" type="button" :aria-pressed="prefix===p" @click="prefix=p">{{ p||'还没写' }}</button>
    </div>
    <label><input type="checkbox" v-model="topOne">先只留原概率最高的一项</label>
    <div role="status" aria-atomic="true">
      <div>已有前缀</div>
      <samp class="prefix">{{ example.partial }}</samp>
      <div class="entry" v-for="r in example.rows" :key="r.fragment">
        <samp>{{ example.partial }}<b>{{ r.fragment }}</b></samp>
        <div class="quiet">{{ r.grammatical?'符合格式':'格式不符' }}{{ !r.kept?'，已被预筛掉':'' }}</div>
        <div class="prob">原概率 {{ r.prior }} → {{ r.probability===null?'无法归一化':r.probability }}</div>
      </div>
      <div class="result">
        <strong>剩余质量 Z = {{ example.mass }}</strong>
        <div v-if="topOne">最初只留下概率为 0.5 的片段。它又不符合格式，没有可分配的概率。</div>
        <div v-else-if="prefix==='k'">缺少能接在 k 之后的片段。例如还可以写 <samp>nown"}</samp>，但这张候选表里没有它。</div>
        <div v-else-if="prefix==='un'">此时接上第二个片段，拼成的完整值是 unknown。</div>
        <div v-else>两种写法都能收尾。判断哪一种符合 C01，还得回头看卡片。</div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { margin:.5em 0; }
.tools button { flex:auto; min-height:44px; }
.tools button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
label { display:flex; gap:.4em; align-items:center; min-height:44px; cursor:pointer; margin-bottom:.6em; }
input { flex:none; width:1.1em; height:1.1em; accent-color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
samp { font:.88em/1.7 var(--vp-font-family-mono); overflow-wrap:anywhere; }
.entry { border-top:1px solid var(--vp-c-divider); margin-top:.55em; padding-top:.45em; }
.entry b,.prob { color:var(--mark); }
.prob { font-variant-numeric:tabular-nums; }
</style>
