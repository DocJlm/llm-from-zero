<script setup>
import { computed, ref, useId } from 'vue'
import { withBase } from 'vitepress'
import { CLOCK_METHODS, CLOCK_REFERENCE, clockState, formatClock } from '../utils/audio-evidence.mjs'
const uid = useId(), template = ref(CLOCK_REFERENCE.defaultTemplate), frame = ref(CLOCK_REFERENCE.defaultFrame), method = ref('physical')
const s = computed(() => clockState(template.value, frame.value, method.value))
const x = seconds => 20 + seconds / 4 * 600
function changeTemplate() { frame.value = CLOCK_REFERENCE.templates[template.value][0] }
function reset() { template.value = CLOCK_REFERENCE.defaultTemplate; frame.value = CLOCK_REFERENCE.defaultFrame; method.value = 'physical' }
</script>
<template>
 <section class="branch-lab audio-clock" data-audio-clock :aria-labelledby="uid+'-title'">
  <header><span>01 / 对齐两把时间尺</span><small>原创规则画面 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">第19帧，声音也该放在第19格吗？</h3>
  <p>这段小画面每秒12帧，声音控制每秒50格。拖动画面，或点击一次触线；再换一种对齐方法，看声音被放到哪里。</p>
  <div class="branch-controls">
   <label :for="uid+'-template'">三次触线的安排<select :id="uid+'-template'" v-model.number="template" data-control="template" @change="changeTemplate"><option v-for="(events,i) in CLOCK_REFERENCE.templates" :key="i" :value="i">第{{i+1}}组：{{events.join('、')}}帧</option></select></label>
   <label :for="uid+'-method'">画面怎样对应声音<select :id="uid+'-method'" v-model="method" data-control="method"><option v-for="(m,key) in CLOCK_METHODS" :key="key" :value="key">{{m.label}}</option></select></label>
  </div>
  <div class="clock-view">
   <figure><img class="no-viewer" :src="withBase(s.image)" :alt="`原创规则画面第${frame}帧，${s.touching?'圆点触线':'圆点尚未触线或已离开'}`" width="96" height="96"><figcaption>第 <b data-value="frame">{{frame}}</b> 帧<br>{{formatClock(s.current.videoTime)}} 秒<br><span>{{s.touching?'此刻触线':'此刻没有触线'}}</span></figcaption></figure>
   <label :for="uid+'-frame'" class="clock-slider">查看画面帧号：{{frame}} / 47<input :id="uid+'-frame'" v-model.number="frame" type="range" min="0" max="47" step="1" data-control="frame"><span>48帧覆盖4秒；编号从0开始。</span></label>
  </div>
  <div class="clock-tracks" role="img" :aria-label="`三次触线在${s.events.map(e=>formatClock(e.videoTime)).join('、')}秒；声音起点在${s.events.map(e=>formatClock(e.audioTime)).join('、')}秒。下表给出数值。`">
   <div class="lane-label"><b>画面触线</b><span>12帧 / 秒</span></div>
   <svg viewBox="0 0 640 52" aria-hidden="true"><line x1="20" y1="26" x2="620" y2="26" class="axis"/><line v-for="n in 5" :key="n" :x1="x(n-1)" y1="18" :x2="x(n-1)" y2="34" class="tick"/><circle v-for="(e,i) in s.events" :key="i" :cx="x(e.videoTime)" cy="26" r="9" class="video-event"/><path :d="`M${x(s.current.videoTime)-6},2 L${x(s.current.videoTime)+6},2 L${x(s.current.videoTime)},12 Z`" class="cursor"/></svg>
   <div class="lane-label"><b>声音起点</b><span>50格 / 秒</span></div>
   <svg viewBox="0 0 640 52" aria-hidden="true"><line x1="20" y1="26" x2="620" y2="26" class="axis"/><line v-for="n in 5" :key="n" :x1="x(n-1)" y1="18" :x2="x(n-1)" y2="34" class="tick"/><circle v-for="(e,i) in s.events" :key="i" :cx="x(e.audioTime)" cy="26" r="9" class="audio-event"/><path :d="`M${x(s.current.audioTime)-6},2 L${x(s.current.audioTime)+6},2 L${x(s.current.audioTime)},12 Z`" class="cursor"/></svg>
   <div class="clock-ticks" aria-hidden="true"><span v-for="n in 5" :key="n">{{n-1}}秒</span></div>
  </div>
  <div class="branch-metrics" aria-live="polite"><div><span>本帧的声音位置</span><strong data-value="audio-index">第{{s.current.index}}格</strong></div><div><span>声音位置的起始时刻</span><strong data-value="audio-time">{{formatClock(s.current.audioTime)}} 秒</strong></div><div><span>相对画面：晚为正、早为负</span><strong data-value="delta">{{s.current.deltaMs>0?'+':''}}{{formatClock(s.current.deltaMs)}} 毫秒</strong></div></div>
  <p class="branch-condition" data-value="method-note">{{CLOCK_METHODS[method].explanation}}</p>
  <ol class="clock-events" aria-label="三次事件的精确位置"><li v-for="(event,i) in s.events" :key="i"><button :aria-pressed="frame===event.frame" :data-event="i" @click="frame=event.frame">跳到第{{i+1}}次触线</button><span>画面：第{{event.frame}}帧<br>{{formatClock(event.videoTime)}}秒</span><span>声音：第{{event.index}}格<br>偏差 {{event.deltaMs>0?'+':''}}{{formatClock(event.deltaMs)}}毫秒</span></li></ol>
  <p class="branch-note">对全部32组、96次事件计算，当前方法的最大绝对误差为 <b data-value="max-error">{{formatClock(s.stats.max_absolute_error_ms)}}毫秒</b>。这是坐标算例，不是模型同步成绩。最后画面帧从47/12秒开始，最后声音格从199/50秒开始；两者虽然都在4秒内，却不是同一时刻。</p>
  <div class="branch-actions"><button @click="reset">恢复这页的起点</button></div>
 </section>
</template>
<style scoped>
.audio-clock{--ink:#236879;--sound:#9a4b16;border-top:3px solid var(--ink)}.dark .audio-clock{--ink:#8ed1dc;--sound:#f0ba87}.clock-view{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:1rem;align-items:center}.clock-view figure{display:flex;align-items:center;gap:.8rem;margin:.6rem 0;min-width:0}.clock-view img{image-rendering:pixelated;width:96px;height:96px;flex:none;border:1px solid var(--vp-c-divider)}.clock-view figcaption{font-size:.84rem;line-height:1.7;overflow-wrap:anywhere}.clock-view figcaption span{color:var(--vp-c-text-2)}.clock-slider{display:flex;flex-direction:column;gap:.6rem;font-size:.85rem;min-width:0}.clock-slider input{width:100%;accent-color:var(--ink)}.clock-slider span{font-size:.78rem;color:var(--vp-c-text-2)}.clock-tracks{margin:1.3rem 0;padding:.8rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:8px}.lane-label{display:flex;justify-content:space-between;gap:.5rem;font-size:.83rem;flex-wrap:wrap}.lane-label span{color:var(--vp-c-text-2)}.clock-tracks svg{width:100%;display:block;overflow:visible}.axis,.tick{stroke:var(--vp-c-divider);stroke-width:2}.video-event{fill:var(--ink)}.audio-event{fill:var(--sound)}.cursor{fill:var(--vp-c-text-1)}.clock-ticks{display:flex;justify-content:space-between;font-size:.73rem;color:var(--vp-c-text-2)}.clock-events{padding:0!important;list-style:none!important}.clock-events li{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr) minmax(0,1fr);gap:.7rem;align-items:center;border-bottom:1px solid var(--vp-c-divider);padding:.7rem 0;margin:0!important;font-size:.83rem}.clock-events span{overflow-wrap:anywhere}.clock-events button{min-height:44px}@media(max-width:600px){.clock-view{grid-template-columns:1fr}.clock-events li{grid-template-columns:1fr 1fr}.clock-events button{grid-column:1/-1;text-align:left}.clock-view img{width:80px;height:80px}.clock-tracks{padding:.65rem}.clock-ticks{font-size:.68rem}}
</style>
