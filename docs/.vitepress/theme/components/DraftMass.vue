<script setup>
import { computed, ref } from 'vue'
import { draftMass, scenarios, tokens } from '../utils/draft-mass.mjs'
const scenario=ref(0)
const wrong=ref(false)
const focus=ref(2)
const r=computed(()=>draftMass(scenario.value,wrong.value,focus.value))
</script>

<template>
  <section class="study draft-mass" aria-label="追踪返回词符的概率来源">
    <strong>草稿用哪份分布？</strong>
    <div class="scenarios" role="group" aria-label="选择草稿分布">
      <button v-for="(name,i) in scenarios" :key="name" type="button"
              :aria-pressed="scenario===i" @click="scenario=i">{{ name }}</button>
    </div>
    <strong>拒绝后怎样选？</strong>
    <div class="rules" role="group" aria-label="拒绝后的规则">
      <button v-for="(name,i) in ['按缺口补','重抽目标']" :key="name" type="button"
              :aria-pressed="wrong===Boolean(i)" @click="wrong=Boolean(i)">{{ name }}</button>
    </div>
    <div class="kv rate"><span>共接受 {{ r.accepted }}</span><span>共拒绝 {{ r.rejected }}</span></div>
    <div class="quiet">点一行，查这枚词符最终的概率。</div>
    <div class="heading"><span>词符</span><span>草稿</span><span>目标</span><span>最终</span></div>
    <div class="choices" role="group" aria-label="选择返回的词符">
      <button v-for="(line,i) in r.rows" :key="i" type="button" :aria-pressed="i===focus"
              :aria-label="line[0]+'，草稿 '+line[1]+'，目标 '+line[2]+'，最终 '+line[3]" @click="focus=i">
        <b v-for="(v,j) in line" :key="j">{{ v }}</b>
      </button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <strong>最终返回 {{ tokens[focus] }}</strong>
      <div class="kv">直接接受 <b>{{ r.kept }}</b></div>
      <div v-if="r.conditional===null" class="none">没有拒绝，不用重抽。</div>
      <template v-else>
        <div class="kv">拒绝后选它的概率 <b>{{ r.conditional }}</b></div>
        <div class="quiet">各个草稿被拒后，转到 {{ tokens[focus] }} 的总概率贡献</div>
        <div class="parts"><span v-for="(t,i) in tokens" :key="t">{{ t }}<b>{{ r.from[i] }}</b></span></div>
      </template>
      <div class="kv total">合计 <b>{{ r.rows[focus][3] }}</b></div>
      <div class="verdict" :class="{mismatch:!r.matches}">{{ r.matches?'四项都与目标相符。':'合计仍为 1，有些词符的概率变了。' }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.scenarios,.rules,.parts { display:grid; gap:.4em; margin:.45em 0 .8em; }
.scenarios { grid-template-columns:1fr 1.35fr 1fr; }
.rules { grid-template-columns:repeat(2,minmax(0,1fr)); }
.study button { padding:.22em .05em; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.heading,.choices button,.parts { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); text-align:center; }
.choices button { align-items:center; width:100%; margin:.25em 0; }
.heading { margin:.5em 0 .3em; font-size:.94em; }
.parts b { display:block; }
.quiet { margin-top:.5em; }
.total { padding-top:.35em; border-top:1px solid var(--vp-c-divider); }
.verdict { font-weight:600; color:var(--mark); }
.mismatch { color:var(--alt); }
</style>
