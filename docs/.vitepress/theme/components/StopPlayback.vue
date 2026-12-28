<script setup>
import {computed, reactive} from 'vue'
import {stopPlayback} from '../utils/stop-playback.mjs'

const defaults = {decision:180, queued:320, flush:false, rejectOld:false}
const cfg = reactive({...defaults})
const timeline = computed(()=>stopPlayback(cfg))
const labels = {decision:'确认打断前', device:'设备已接收', buffer:'软件队列', gap:'中间静音', late:'迟到的旧包'}
const active = computed(()=>timeline.value.segments.filter(s=>s.duration))
</script>

<template>
  <section class="stop-playback" aria-label="模拟一次打断后的播放时间">
    <div class="head">
      <b>用户在 0 毫秒开口</b>
      <button type="button" @click="Object.assign(cfg,defaults)">恢复示例</button>
    </div>
    <div class="settings">
      <label>确认打断用时 <strong>{{ cfg.decision }} 毫秒</strong>
        <input v-model.number="cfg.decision" aria-label="确认打断用时" min="60" max="400" step="20"
          type="range" :aria-valuetext="cfg.decision+' 毫秒'">
      </label>
      <label>软件队列余量 <strong>{{ cfg.queued }} 毫秒</strong>
        <input v-model.number="cfg.queued" aria-label="软件队列余量" min="0" max="480" step="20"
          type="range" :aria-valuetext="cfg.queued+' 毫秒'">
      </label>
    </div>
    <div class="policies">
      <label><input v-model="cfg.flush" type="checkbox">确认时清空软件队列</label>
      <label><input v-model="cfg.rejectOld" type="checkbox">丢弃迟到的旧包</label>
    </div>
    <div class="scale" aria-hidden="true">
      <div class="track">
        <span v-for="s in active" :key="s.key" :class="s.key" :style="{width:s.duration/10+'%'}"></span>
      </div>
      <div class="ticks"><span>0</span><span>500</span><span>1000 毫秒</span></div>
    </div>
    <ol class="segments" aria-label="从左到右的时间段，单位为毫秒">
      <li v-for="s in active" :key="s.key">
        <span><i :class="s.key" aria-hidden="true"></i>{{ labels[s.key] }}</span>
        <b>{{ s.start }}–{{ s.end }}</b>
      </li>
    </ol>
    <div role="status" aria-atomic="true" class="result">
      <strong>旧回答到 {{ timeline.last }} 毫秒才彻底停止。</strong>
      <p v-if="timeline.gap">中间静了 {{ timeline.gap }} 毫秒，又响了 60 毫秒。从用户开口算起，旧回答实际响了 {{ timeline.audible }} 毫秒。</p>
      <p v-else-if="cfg.rejectOld">第 {{ timeline.arrival }} 毫秒到达的旧包已被丢弃。设备已经接收的 40 毫秒仍会播完。</p>
      <p v-else>旧包在第 {{ timeline.arrival }} 毫秒到达，排到第 {{ timeline.lateStart }} 毫秒开始播放。</p>
    </div>
  </section>
</template>

<style scoped>
.stop-playback { margin:1.25rem 0; padding:clamp(.75rem,2.5vw,1.25rem); background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:.8rem; font-variant-numeric:tabular-nums; }
.head,.segments li,.ticks { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.3rem .6rem; }
.head button { min-height:44px; padding:.3em .75em; color:var(--vp-c-brand-1); font:inherit; border:1px solid var(--vp-c-divider); border-radius:.5rem; }
.head button:hover { background:var(--vp-c-brand-soft); }
.stop-playback :is(button,input):focus-visible { outline-offset:3px; outline:2px solid var(--vp-c-brand-1); }
.settings { display:grid; gap:.35rem 1.25rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr)); margin-top:1em; }
.settings label { display:block; min-width:0; text-wrap:balance; }
.settings strong,.segments b { white-space:nowrap; }
.stop-playback input { accent-color:var(--vp-c-brand-1); cursor:pointer; }
.settings input { display:block; min-height:44px; width:100%; margin:0; }
.policies label { min-height:44px; padding:.3em 0; display:flex; align-items:center; gap:.55em; cursor:pointer; line-height:1.5; }
.policies input { appearance:auto; flex:none; width:20px; height:20px; margin:0; }
.scale { margin:1.05rem 0 .5rem; }
.track { display:flex; position:relative; background:var(--vp-c-bg-soft); border:1px solid var(--vp-c-divider); border-radius:.35rem; overflow:hidden; height:1.55rem; }
.track span { flex:none; }
.ticks { position:relative; color:var(--vp-c-text-2); margin-top:.3em; font-size:.8em; }
.ticks span:nth-child(2) { position:absolute; left:50%; transform:translateX(-50%); }
.stop-playback .segments { padding:0; margin:.6em 0 1em; list-style:none; }
.stop-playback .segments li { margin:0; padding:.35em 0; border-bottom:1px solid var(--vp-c-divider); }
.segments i { width:.8em; height:.8em; display:inline-block; border-radius:.2em; margin-right:.55em; }
.decision { background:#5681c1; }
.device { background:#8f65ba; }
.buffer { background:#108578; }
.gap { background:repeating-linear-gradient(135deg,var(--vp-c-bg) 0 3px,var(--vp-c-text-2) 3px 4px); }
.late { background:#d07b2f; }
.result { padding:.85em; background:var(--vp-c-bg-soft); border-radius:.55rem; text-wrap:pretty; }
.stop-playback .result p { margin:.4em 0 0; font-size:.93em; }
</style>
