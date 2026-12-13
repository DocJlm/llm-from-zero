<script setup>
import { ref, computed } from 'vue'
import { adapterPlan } from '../utils/expert-adapter.mjs'

const cases = [
  { count: 8, title: '一个词元', note: '每层选中 8 个路由专家，另有 1 个共享专家。' },
  { count: 16, title: '两个词元', note: '假设两次选择完全错开，就要用到 16 个路由专家。共享专家只数一次。' },
  { count: 64, title: '整个模型', note: '64 个路由专家加 1 个共享专家，都装有自己的适配器。' }
]
const scope = ref(0)
const rank = ref(8)
const view = computed(() => adapterPlan(rank.value, cases[scope.value].count))
const count = n => n.toLocaleString('en-US')
</script>

<template>
  <section class="study expert-budget" aria-label="混元 A13B 的 LoRA 参数账">
    <div class="options" role="group" aria-label="按什么范围计数">
      <button v-for="(option,i) in cases" :key="i" :aria-pressed="i === scope"
              @click="scope = i">{{ option.title }}</button>
    </div>
    <div class="picture">
      <div class="grid64" aria-hidden="true">
        <span v-for="i in 64" :key="i" :class="{ chosen: i <= view.routed }" />
      </div>
      <div>
        <b>每层计入 {{ view.routed }} / 64 个路由专家</b>
        <div class="quiet">{{ cases[scope].note }}</div>
      </div>
    </div>
    <div class="ranks" role="group" aria-label="适配器的秩">
      <b>秩</b>
      <button v-for="r in [4, 8, 16]" :key="r" :aria-pressed="rank === r" @click="rank = r">{{ r }}</button>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="kv"><span>32 层注意力</span><b>{{ count(view.attention) }}</b></div>
      <div class="kv"><span>每层 {{ view.routed + 1 }} 个前馈分支，共 32 层</span><b>{{ count(view.experts) }}</b></div>
      <div class="kv sum"><strong>计入的参数</strong><strong>{{ count(view.total) }}</strong></div>
      <div v-if="view.omitted" class="quiet">还有 {{ count(view.omitted) }} 个已安装的参数没算进来。切到「整个模型」核对。</div>
      <div v-else class="quiet">{{ rank === 8 ? '与笔记本打印的可训练参数量相符。' : '现在改了秩。这是按新尺寸算出的参数量。' }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.expert-budget { --mark:#12625e; }
.dark .expert-budget { --mark:#8fddd3; }
.options, .ranks { display:flex; align-items:center; flex-wrap:wrap; gap:.5em; }
.expert-budget button { min-block-size:44px; min-inline-size:44px; }
.expert-budget button[aria-pressed=true] { background:var(--mark); color:var(--vp-c-bg); border-color:transparent; }
.picture { display:grid; grid-template-columns:minmax(6em,10em) 1fr; gap:1em; align-items:center; margin:1em 0; }
.grid64 { display:grid; grid-template-columns:repeat(8,1fr); gap:4px; }
.grid64 span { aspect-ratio:1; border:1px solid var(--vp-c-text-3); border-radius:2px; }
.grid64 .chosen { background:var(--mark); border-color:var(--mark); }
.picture b, .sum strong { color:var(--mark); }
.picture .quiet { margin-top:.25em; }
.kv { padding:.22em 0; }
.sum { border-top:1px solid var(--vp-c-divider); margin-top:.25em; padding:.5em 0; }
@container (max-width:27rem) {
  .options, .picture { grid-template-columns:1fr; display:grid; gap:.4em; }
  .options button { padding-block:.25em; }
  .grid64 { max-width:9em; width:72%; margin:0 auto .45em; }
  .ranks { gap:.3em; }
  .ranks button { padding-inline:.46em; }
  .kv { align-items:stretch; flex-direction:column; gap:.05em; }
  .kv > :last-child { align-self:flex-end; }
}
</style>
