<script setup>
import { ref, computed } from 'vue'
import values from '../data/preference-weights.json'
import { inspectPair } from '../utils/preference-weights.mjs'

const props = defineProps({ dpo: Boolean })
const mode = ref(props.dpo ? 0 : 1)
const which = ref(props.dpo ? 1 : 3)
const key = computed(() => props.dpo ? 'dpo' : 'rm')
const state = computed(() => inspectPair(values[key.value], mode.value, which.value))
const pairs = computed(() => props.dpo
  ? ['第 0 对', '第 1 对', '第 2 对', '第 3 对'] : ['A / C', 'A / B', 'C / B', 'D / E'])
const format = n => n.toFixed(6)
</script>

<template>
  <section class="study preference-weights" aria-label="四对回答的权重与更新">
    <div class="modes" role="group" aria-label="平均方法">
      <button v-for="(name,i) in ['每对同权','每题同权']" :key="name" type="button"
        :aria-pressed="mode === i" @click="mode = i">{{ name }}</button>
    </div>
    <div class="pairs" role="group" aria-label="选一对查看">
      <button v-for="(name,i) in pairs" :key="name" type="button" :aria-pressed="i === which" @click="which = i">
        <strong>{{ name }}</strong>
        <span>{{ !mode ? '1/4' : i === 3 ? '1/2' : '1/6' }}</span>
        <i aria-hidden="true"><i :style="{width: 200 * state.row.weights[i] + '%'}"></i></i>
      </button>
    </div>
    <div class="quiet">前三对来自同一个问题，最后一对来自另一个问题。条越长，权重越大。</div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <b>{{ pairs[which] }} · 更新前</b>
      <div class="kv"><span>单对损失</span><b class="term">{{ format(state.term) }}</b></div>
      <div class="kv"><span>计入总损失</span><b class="partial">{{ format(state.partial) }}</b></div>
      <div class="line">四对加权后的总损失</div>
      <div class="overall">{{ format(state.row.loss) }} → {{ format(state.row.after) }}</div>
      <template v-if="dpo">
        <div class="line">所选这一对的分差</div>
        <strong class="focus">{{ format(state.initial) }} → {{ format(state.final) }}</strong>
        <div>单对损失{{ state.row.pairs[which] > state.term ? '升到' : '降到' }} {{ format(state.row.pairs[which]) }}</div>
      </template>
      <template v-else>
        <div class="line">句号数的权重</div>
        <strong class="focus">0.100000 → {{ format(state.row.updated[1]) }}</strong>
      </template>
    </div>
    <div class="quiet">箭头表示从同一起点更新一步。切换回答只查看数值，四对都参加了更新。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.modes, .pairs { display:grid; gap:.45em; margin-bottom:.6em; grid-template-columns:repeat(2,minmax(0,1fr)); }
.pairs { grid-template-columns:repeat(4,minmax(0,1fr)); }
.preference-weights button { min-height:44px; padding:.38em; }
.modes button[aria-pressed=true] { background:var(--vp-c-brand-3); color:white; }
.pairs button { display:grid; gap:.2em; color:var(--vp-c-text-1); }
.pairs button[aria-pressed=true] { border-color:var(--mark); box-shadow:inset 0 0 0 1px var(--mark); }
.pairs i { display:block; height:.32em; border-radius:.2em; background:var(--vp-c-default-soft); }
.pairs i i { background:var(--mark); }
.pairs span { color:var(--vp-c-text-2); font-weight:400; }
.result { border-radius:.6em; margin-bottom:.5em; }
.line { margin-top:.55em; border-top:1px solid var(--vp-c-divider); padding-top:.45em; }
.focus { color:var(--mark); }
@container (max-width: 24em) { .pairs { grid-template-columns:repeat(2,minmax(0,1fr)); } }
</style>
