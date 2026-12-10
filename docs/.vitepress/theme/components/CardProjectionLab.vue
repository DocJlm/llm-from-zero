<script setup>
import { computed, ref, useId } from 'vue'

const uid = useId()
const angle = ref(45)
const points = [[6, 6], [2, 2], [5, 3], [3, 5]]
const ticks = [1, 2, 3, 4, 5, 6, 7]
const xAt = x => 138 + 31 * (x - 4)
const yAt = y => 122 - 31 * (y - 4)

const projection = computed(() => {
  const radians = angle.value * Math.PI / 180
  const u = Math.cos(radians)
  const v = Math.sin(radians)
  const rows = points.map(([x, y]) => {
    const score = (x - 4) * u + (y - 4) * v
    const restoredX = 4 + score * u
    const restoredY = 4 + score * v
    return { x, y, score, restoredX, restoredY, error: (x-restoredX)**2 + (y-restoredY)**2 }
  })
  return {
    rows, u, v,
    variance: rows.reduce((sum, row) => sum + row.score**2, 0) / rows.length,
    error: rows.reduce((sum, row) => sum + row.error, 0) / rows.length,
  }
})
</script>

<template>
  <div class="card-projection" role="group" aria-label="四张卡的投影方向">
    <figure>
      <svg viewBox="0 0 276 247" role="img" :aria-label="'投影线与横轴夹角 ' + angle + ' 度，虚线连接原卡和恢复位置'">
        <g class="mesh">
          <template v-for="n in ticks" :key="n">
            <line :x1="xAt(n)" :x2="xAt(n)" :y1="yAt(1)" :y2="yAt(7)" />
            <line :x1="xAt(1)" :x2="xAt(7)" :y1="yAt(n)" :y2="yAt(n)" />
          </template>
        </g>
        <g class="tick-text">
          <template v-for="n in [2, 4, 6]" :key="n">
            <text :x="xAt(n)" y="232" text-anchor="middle">{{ n }}</text>
            <text x="36" :y="yAt(n)+4" text-anchor="end">{{ n }}</text>
          </template>
          <text x="42" y="18">第二项计数</text>
          <text x="263" y="244" text-anchor="end">第一项计数</text>
        </g>
        <line class="direction" :x1="xAt(4-3.15*projection.u)" :y1="yAt(4-3.15*projection.v)"
              :x2="xAt(4+3.15*projection.u)" :y2="yAt(4+3.15*projection.v)" />
        <g v-for="row in projection.rows" :key="row.x">
          <line class="residual" :x1="xAt(row.x)" :y1="yAt(row.y)"
                :x2="xAt(row.restoredX)" :y2="yAt(row.restoredY)" />
          <rect class="restored" :x="xAt(row.restoredX)-5" :y="yAt(row.restoredY)-5" width="10" height="10" />
          <circle class="original" :cx="xAt(row.x)" :cy="yAt(row.y)" r="3.5" />
        </g>
      </svg>
      <figcaption>实心圆是原卡，空心方框是恢复位置。虚线越长，这张卡的恢复误差越大。</figcaption>
    </figure>
    <div class="settings">
      <label :for="uid">投影轴角度 <strong>{{ angle }}°</strong></label>
      <input :id="uid" v-model.number="angle" type="range" min="0" max="180" step="1"
             :aria-valuetext="angle + ' 度'" />
      <div class="presets">
        <button v-for="n in [0,45,135]" :key="n" type="button" :aria-pressed="angle === n"
                :aria-label="'把投影轴转到 ' + n + ' 度'" @click="angle=n">{{ n }}°</button>
      </div>
      <dl aria-live="polite">
        <div><dt>保留方差</dt><dd>{{ projection.variance.toFixed(2) }}</dd></div>
        <div><dt>平均平方误差</dt><dd>{{ projection.error.toFixed(2) }}</dd></div>
      </dl>
    </div>
  </div>
</template>

<style scoped>
.card-projection { --axis: #16635e; --point: #8f411d; --paper: #f4f8f6; margin: 1.25rem 0; padding: 1rem;
  display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); align-items: center; gap: 1.2rem;
  background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 8px; }
:global(.dark .card-projection) { --axis: #85d9c9; --point: #ffb789; --paper: #172524; }
figure { margin: 0; min-width: 0; }
svg { display: block; width: 100%; background: var(--paper); }
.mesh { stroke: var(--vp-c-divider); stroke-width: 1; }
.tick-text { fill: var(--vp-c-text-2); font: 11px var(--vp-font-family-base); }
.direction { stroke: var(--axis); stroke-width: 2; }
.residual { stroke: var(--point); stroke-width: 1.5; stroke-dasharray: 3 3; }
.restored { fill: var(--paper); stroke: var(--axis); stroke-width: 1.8; }
.original { fill: var(--point); }
figcaption { margin-top: .4rem; font-size: .83em; line-height: 1.5; color: var(--vp-c-text-2); }
.settings { min-width: 0; }
label, dl > div { display: flex; gap: .5em; justify-content: space-between; align-items: baseline; }
strong, dd { font-variant-numeric: tabular-nums; color: var(--axis); }
input { display: block; width: 100%; height: 40px; accent-color: var(--axis); }
.presets { display: flex; flex-wrap: wrap; gap: .4rem; }
button { min-height: 40px; padding: 0 .65em; border: 1px solid var(--vp-c-divider); border-radius: 4px;
  background: var(--vp-c-bg); font: inherit; color: var(--vp-c-text-1); cursor: pointer; }
button[aria-pressed="true"] { border-color: var(--axis); color: var(--axis); }
:is(button, input):focus-visible { outline: 2px solid var(--axis); outline-offset: 2px; }
dl { margin: 1rem 0 0; }
dl > div { border-top: 1px solid var(--vp-c-divider); padding: .35rem 0; }
dd { margin: 0; font-weight: 650; }
@media (max-width: 660px) { .card-projection { grid-template-columns: minmax(0,1fr); gap: .75rem; } }
</style>
