<script setup>
import { computed, ref, watch } from 'vue'
import clips from '../../../../labs/184-audio-frame-ledger/clips.json'

const selected = ref('a')
const clip = computed(() => clips.find(c => c.id === selected.value))
const preset = ref('before')
const rate = ref(16000)
const group = ref(12)
const samples = computed(() => {
  if (clip.value) return clip.value.samples
  const window = rate.value / 40, hop = rate.value / 100
  return {first:window, before:window+8*hop-1, after:window+8*hop, second:rate.value}[preset.value]
})
const hz = computed(() => clip.value?.rate ?? rate.value)
const hop = computed(() => hz.value / 100)
const windowSize = computed(() => hz.value / 40)
const frames = computed(() => 1 + Math.floor((samples.value - windowSize.value) / hop.value))
const positions = computed(() => Math.ceil(frames.value / 8))
const tail = computed(() => samples.value - ((frames.value-1)*hop.value + windowSize.value))
const first = computed(() => 8 * (group.value - 1) + 1)
const last = computed(() => Math.min(8 * group.value, frames.value))
const start = computed(() => (first.value - 1) * hop.value)
const end = computed(() => (last.value - 1) * hop.value + windowSize.value)
const peak = computed(() => clip.value && Math.max(...clip.value.peaks))
watch([selected, rate, preset], () => {
  group.value = clip.value ? positions.value : 1
}, { flush: 'sync' })
</script>

<template>
  <section class="frame-ledger" aria-label="声学帧实验">
    <label>输入材料<select v-model="selected"><option v-for="c in clips" :key="c.id" :value="c.id">{{ c.label }}</option><option value="length">指定采样点数</option></select></label>
    <template v-if="clip">
      <div class="frame-wave" aria-hidden="true">
        <i v-for="(v,i) in clip.peaks" :key="i" :class="{selected: Math.floor(i*15760/96) < end && Math.floor((i+1)*15760/96) > start}" :style="{height: Math.max(2,100*v/peak)+'%'}"></i>
      </div>
      <div class="frame-compare">
        <span>第 97 帧需要 400 点，从编号 15360 的点开始。</span>
        <strong>{{ samples - 15360 }} / 400 点{{ selected === 'a' ? '，还差一点' : '，刚好够一帧' }}</strong>
        <button type="button" @click="selected = selected === 'a' ? 'b' : 'a'">{{ selected === 'a' ? '补一个零，切到 B' : '去掉末尾的零，回到 A' }}</button>
      </div>
    </template>
    <div v-else class="frame-inputs">
      <label>采样率<select v-model.number="rate"><option :value="8000">8000 Hz</option><option :value="16000">16000 Hz</option></select></label>
      <label>输入长度<select v-model="preset"><option value="first">恰好一帧</option><option value="before">距第九帧还差一点</option><option value="after">恰好九帧</option><option value="second">一秒</option></select></label>
    </div>
    <p class="frame-samples">{{ samples }} 个采样点，每秒 {{ hz }} 个。每窗 {{ windowSize }} 点，每步 {{ hop }} 点。</p>
    <p class="frame-totals" aria-live="polite">完整声学帧 {{ frames }} 个，尾部剩 {{ tail }} 点，预留输入位置 {{ positions }} 个。</p>
    <label>查看第 {{ group }} 个输入位置<input :key="positions" v-model.number="group" type="range" min="1" :max="positions" :disabled="positions===1"></label>
    <div class="frame-buttons">
      <button type="button" @click="group=positions">查看最后一组</button>
    </div>
    <div class="frame-group" aria-hidden="true"><span v-for="n in 8" :key="n" :class="{filled: first+n-1 <= last}">{{ first+n-1 <= last ? first+n-1 : '·' }}</span></div>
    <p class="frame-range" aria-live="polite">第 {{ group }} 组{{ first === last ? '只有第 ' + first + ' 帧' : '含声学帧 ' + first + ' 至 ' + last }}，覆盖采样点区间 [{{ start }}, {{ end }})。</p>
  </section>
</template>

<style scoped>
.frame-ledger { padding:clamp(.8rem,2vw,1.3rem); border:1px solid var(--vp-c-divider); border-radius:.5rem; }
.frame-ledger label { display:grid; gap:.25em; min-width:0; font-weight:600; }
.frame-inputs { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap:.6em; margin-block:.6em; }
.frame-ledger select { appearance:auto; width:100%; min-width:0; font:inherit; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:.25rem; padding:.2em; }
.frame-ledger input { width:100%; min-width:0; accent-color:var(--vp-c-brand-1); }
.frame-compare { display:grid; gap:.25em; padding:.75em; border-radius:.45rem; background:var(--vp-c-bg-soft); }
.frame-compare strong { color:var(--vp-c-brand-1); font-variant-numeric:tabular-nums; }
.frame-compare button { justify-self:start; margin-block-start:.25rem; padding:.45em .8em; border-radius:.4rem; color:var(--vp-button-brand-text); background:var(--vp-button-brand-bg); font-weight:600; }
.frame-compare button:hover { background:var(--vp-button-brand-hover-bg); }
.frame-group { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:3px; margin-block-start:1em; }
.frame-group span { text-align:center; font-size:.86rem; line-height:2; border-radius:.3em; background:var(--vp-c-bg-soft); font-variant-numeric:tabular-nums; }
.frame-group .filled { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); font-weight:600; }
.frame-ledger button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:3px; }
.frame-wave { display:flex; height:3.7em; align-items:center; gap:1px; margin:1em 0 .5em; background:var(--vp-c-bg-soft); }
.frame-wave i { flex:1 1 0; background:var(--vp-c-text-2); }
.frame-wave i.selected { background:var(--vp-c-brand-1); outline:1px solid var(--vp-c-brand-1); }
.frame-buttons { display:flex; flex-wrap:wrap; gap:.5em; margin:.6em 0; }
.frame-buttons button { padding:.25em .55em; border-radius:.3rem; border:1px solid var(--vp-c-divider); }
.frame-range { padding-inline-start:.65em; border-inline-start:3px solid var(--vp-c-brand-1); }
</style>
