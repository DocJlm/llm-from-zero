<script setup>
import {computed, ref} from 'vue'
import {solveCoordinate, showValue as fmt, trials} from '../utils/acoustic-step.mjs'

const choice = ref(0)
const step = ref(1)
const state = computed(() => solveCoordinate(choice.value, step.value))
const height = x => (.8-x)/1.2*100
const pointList = n => state.value.points.slice(0,n+1).map(p => [p.t*100,height(p.x)].join(',')).join(' ')
const label = computed(() => `第 ${step.value} 步，时间 ${step.value}/8，坐标值 ${fmt(state.value.current)}`)
const note = computed(() => {
  if (step.value===0) return '先从同一个初值出发。选好速度，试着估算第一步。'
  if (state.value.v===0) return '两项恰好抵消。求解时间照常增加，坐标停在原处。'
  if (step.value===8) return '求解时间走到了 1。八次更新只描述同一帧里的这个坐标。'
  return state.value.v < 0 ? '时间向右走，负速度让坐标变小。' : '时间向右走，正速度让坐标变大。'
})
function reset(){choice.value=0;step.value=1}
</script>

<template>
  <section class="study evolution" aria-label="一帧内的八次更新">
    <div class="kv title"><strong>一帧里的八步</strong><button type="button" @click="reset">还原</button></div>
    <div class="modes" role="group" aria-label="选择一组固定速度">
      <button v-for="(trial,i) in trials" :key="trial.label" type="button"
        :aria-pressed="choice===i" @click="choice=i">{{ trial.label }}</button>
    </div>
    <div class="speeds">
      <span>有条件 <b>{{ fmt(state.c) }}</b></span>
      <span>清空条件 <b>{{ fmt(state.u) }}</b></span>
      <span>合成速度 <b>{{ fmt(state.v) }}</b></span>
    </div>
    <div class="kv readout">
      <span>第 {{ step }} 步 · t = {{ step }}/8</span>
      <strong>x = {{ fmt(state.current) }}</strong>
    </div>
    <div class="chart" role="img" :aria-label="label+'。横轴是求解时间，纵轴是坐标值。'">
      <div class="plane">
        <div v-for="value in [.8,.2,0,-.4]" :key="value" class="grid-line" :class="{zero:!value}"
          :style="{top:height(value)+'%'}"><span>{{ fmt(value) }}</span></div>
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" width="100%" height="100%" aria-hidden="true">
          <line v-for="i in 7" :key="i" class="upright" :x1="12.5*i" :x2="12.5*i" y1="0" y2="100"/>
          <polyline :points="pointList(8)" class="future"/>
          <polyline v-if="step" :points="pointList(step)" class="travel"/>
        </svg>
        <span v-for="(p,i) in state.points" :key="i" class="point"
          :class="{done:i<step,here:i===step}" :style="{left:(100*p.t)+'%',top:height(p.x)+'%'}"></span>
        <span v-for="i in [0,2,4,6,8]" :key="i" class="tick" :style="{left:i*12.5+'%'}">{{ i===0?0:i===8?1:i+'/8' }}</span>
      </div>
    </div>
    <div class="controls">
      <button type="button" :disabled="!step" @click="step--">上一步</button>
      <input type="range" min="0" max="8" step="1" v-model.number="step" aria-label="求解步数" :aria-valuetext="label">
      <button type="button" :disabled="step===8" @click="step++">下一步</button>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <strong v-if="step">{{ fmt(state.from) }} {{ state.dx<0?'−':'+' }} {{ fmt(Math.abs(state.dx)) }} = {{ fmt(state.current) }}</strong>
      <strong v-else>初值 x = 0.2</strong>
      <div>{{ note }}</div>
    </div>
    <div class="quiet">实线是已经走过的步子，虚线按同一速度续画。换一组速度会从初值重算到所选步数。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.evolution{--mark:#006658;--tint:#e7f6f1;--focus:#bf4d1c;--rule:var(--vp-c-divider)}
.dark .evolution{--mark:#83e4c6;--tint:#123630;--focus:#ffc375}
.title{align-items:center;gap:.6em;margin-bottom:.9em}
.study button{min-height:44px}
.modes{display:grid;grid-template-columns:1fr 1fr 1.25fr;gap:.45em}
.modes button{padding-inline:.25em}
.modes [aria-pressed=true]{background:var(--tint);border-color:var(--mark);box-shadow:inset 0 -3px var(--mark)}
.speeds{display:flex;justify-content:space-between;gap:.4em .9em;flex-wrap:wrap;margin:1em 0;color:var(--vp-c-text-2);font-size:.9em}
.speeds b{color:var(--vp-c-text-1);white-space:nowrap}
.speeds span:last-child b{color:var(--mark)}
.readout{font-size:.97em;gap:.15em .5em}
.readout strong{color:var(--focus);font-size:1.22em}
.chart{padding:1.2em 1em 2.55em 3.35em;background:var(--vp-c-bg-soft);margin:.65em 0}
.plane{position:relative;height:clamp(156px,34cqi,212px)}
.grid-line{position:absolute;width:100%;border-top:1px solid var(--rule)}
.grid-line span,.tick{position:absolute;font-size:.77em;line-height:1.25;white-space:nowrap;color:var(--vp-c-text-2)}
.grid-line span{right:calc(100% + .65em);transform:translateY(-50%)}
.zero{border-color:var(--vp-c-text-3)}
.tick{top:calc(100% + .65em);transform:translateX(-50%)}
.plane svg{position:absolute;inset:0;overflow:visible}
.plane :is(polyline,line){vector-effect:non-scaling-stroke;fill:none}
.upright{stroke:var(--rule)}
.future{stroke:var(--mark);stroke-dasharray:4 5;stroke-width:1.7}
.travel{stroke:var(--mark);stroke-width:3}
.point{position:absolute;width:9px;height:9px;background:var(--vp-c-bg);border:2px solid var(--mark);border-radius:50%;transform:translate(-50%,-50%)}
.done{background:var(--mark)}
.here{border:3px solid var(--vp-c-bg);background:var(--focus);outline:2px solid var(--focus);width:15px;height:15px}
.controls{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:.75em}
.controls input{margin:0;width:100%;min-width:0;height:44px;accent-color:var(--mark);cursor:pointer}
.controls input:focus-visible{outline:2px solid var(--mark);outline-offset:2px}
.study button:disabled{cursor:default;color:var(--vp-c-text-3);text-decoration:none}
.result strong{color:var(--mark);overflow-wrap:anywhere}
.quiet{margin-top:.7em}
@container(max-width:22em){
  .controls{grid-template-columns:1fr 1fr;gap:.35em}
  .controls input{grid-area:1/1/2/3}
  .speeds span{display:flex;justify-content:space-between;width:100%}
  .modes{grid-template-columns:1fr 1fr}
  .modes button:last-child{grid-column:1/-1}
  .title strong{max-width:9em}
}
</style>
