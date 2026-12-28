<script setup>
import { computed, ref } from 'vue'
import { pointAfterRounding, target } from '../utils/vision-scores.mjs'

const offset = ref(10)
const digit = ref(0)
const pos = computed(() => pointAfterRounding(offset.value,digit.value))
const format = n => Number(n.toFixed(4))
const pair = key => '('+format(pos.value.x[key])+', '+format(pos.value.y[key])+')'
const difference = computed(() => {
  const {x,y} = pos.value
  if (!x.inside) return '向左越界 '+format(target[0]-x.end)+' 像素'
  if (!y.inside) return '向上越界 '+format(target[1]-y.end)+' 像素'
  return '回到框内，距左边 '+format(x.end-target[0])+' 像素'
})
</script>

<template>
  <section class="point-precision" aria-label="坐标精度与框内判定">
    <div class="layout">
      <figure>
        <svg viewBox="480 259 21 18" role="img" aria-label="目标框局部放大，空心圆为原来的点，十字为还原点">
          <rect x="480" y="259" width="21" height="18" fill="var(--paper)" />
          <rect x="484" y="262" width="14" height="12" class="wash" />
          <g stroke="var(--ink)" opacity=".2" stroke-width=".035">
            <path v-for="n in 20" :key="'x'+n" :d="'M'+(480+n)+' 259v18'"/>
            <path v-for="n in 17" :key="'y'+n" :d="'M480 '+(259+n)+'h21'"/>
          </g>
          <rect x="484" y="262" width="14" height="12" stroke="var(--ink)" stroke-width=".105" fill="none" />
          <path :d="'M'+pos.x.start+' '+pos.y.start+' L'+pos.x.end+' '+pos.y.end"
            stroke="var(--mark)" stroke-width=".085" stroke-dasharray=".18 .12" />
          <circle :cx="pos.x.start" :cy="pos.y.start" r=".38" fill="var(--paper)" stroke="var(--ink)" stroke-width=".13" />
          <g :transform="'translate('+pos.x.end+' '+pos.y.end+')'">
            <path d="M-.6 0h1.2M0 -.6v1.2" stroke="var(--mark)" stroke-width=".19" />
          </g>
        </svg>
        <figcaption>○ 原来的点　<b>＋ 还原点</b><br>每格是原图的 1 像素</figcaption>
      </figure>
      <div class="settings">
        <label>从左上角沿对角线走 {{ offset }}%
          <input v-model.number="offset" type="range" min="0" max="50" step="1" :aria-valuetext="offset+'%'">
        </label>
        <label>千分位写法
          <select v-model.number="digit">
            <option :value="0">四舍五入到整数</option>
            <option :value="1">保留一位小数</option>
          </select>
        </label>
        <button type="button" @click="offset=10;digit=0">回到起始例子</button>
      </div>
    </div>
    <output aria-live="polite" aria-atomic="true">
      <span>原图坐标 <b>{{ pair('start') }}</b></span>
      <span>保存的千分位 <b>({{ pos.x.saved.toFixed(digit) }}, {{ pos.y.saved.toFixed(digit) }})</b></span>
      <span>还原到原图 <b>{{ pair('end') }}</b></span>
      <strong :class="{miss:!pos.hit}">{{ pos.hit?'命中':'未命中' }} · {{ difference }}</strong>
    </output>
  </section>
</template>

<style scoped>
.point-precision { --ink:#155f61; --mark:#aa4413; --paper:#f2f8f7; --tint:#d1e9e4; margin:1.35em 0; border-block:2px solid var(--ink); padding-block:1em; font-variant-numeric:tabular-nums; line-height:1.6 }
.dark .point-precision { --ink:#84ded3; --mark:#ffae80; --paper:#19292a; --tint:#234342 }
.point-precision .layout { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,13em),1fr)); align-items:center; gap:1em }
.point-precision figure { margin:0; min-width:0 }
.point-precision svg { display:block; margin:auto; width:100%; max-width:22em; border-radius:4px }
.point-precision .wash { fill:var(--tint) }
.point-precision figcaption { text-align:center; font-size:.9em; margin-top:.36em }
.point-precision figcaption b, .point-precision strong.miss { color:var(--mark) }
.point-precision :is(.settings,label,output) { display:grid; min-width:0; gap:.45em }
.point-precision input, .point-precision select, .point-precision button { font:inherit; color:inherit; min-width:0; width:100%; min-height:44px; appearance:auto; cursor:pointer; accent-color:var(--ink) }
.point-precision input[type=range] { box-sizing:border-box; margin:0 }
.point-precision :is(select,button) { border:1px solid var(--vp-c-divider); border-radius:4px; padding:.3em; background:var(--vp-c-bg) }
.point-precision button { appearance:none; color:var(--ink) }
.point-precision :is(input,select,button):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px }
.point-precision output { margin-top:1em; background:var(--paper); padding:.72em; overflow-wrap:anywhere }
.point-precision output span { display:flex; gap:.1em .65em; justify-content:space-between; flex-wrap:wrap }
.point-precision output strong { color:var(--ink); border-top:1px solid var(--vp-c-divider); padding-top:.42em }
</style>
