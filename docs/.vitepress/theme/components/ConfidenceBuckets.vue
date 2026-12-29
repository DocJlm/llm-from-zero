<script setup>
import { computed, ref } from 'vue'
import { buckets, partitions } from '../utils/confidence-buckets.mjs'
const count = ref(2)
const data = computed(()=>buckets(count.value))
const points = computed(()=>data.value.rows.filter(b=>b.n))
const x = p => 38+200*p
const y = v => 228-200*v
const labels = [0,0.5,1]
</script>

<template>
  <section class="study confidence-buckets" aria-label="八份答卷的可靠性图">
    <strong>同样八份答卷，分成几桶？</strong>
    <div class="choices" role="group" aria-label="等宽分桶数量">
      <button v-for="n in partitions" :key="n" type="button" :aria-pressed="count===n" @click="count=n">{{ n }}</button>
    </div>
    <div class="kv" role="status" aria-atomic="true">经验 ECE <b>{{ data.ece.toFixed(3) }}</b></div>
    <div class="display">
      <svg viewBox="0 0 264 276" role="img" aria-label="横轴为平均报告概率，纵轴为通过比例。各点的坐标和样本数见分桶清单。">
        <text x="38" y="15">通过比例</text>
        <g v-for="t in labels" :key="t">
          <path class="grid" :d="'M38 '+y(t)+' H238 M'+x(t)+' 28 V228'"/>
          <text x="29" :y="y(t)+5" text-anchor="end">{{ t }}</text>
          <text :x="x(t)" y="247" text-anchor="middle">{{ t }}</text>
        </g>
        <path class="ideal" d="M38 228 L238 28"/>
        <g v-for="b in points" :key="b.span" class="point">
          <line :x1="x(b.p)" :x2="x(b.p)" :y1="y(b.p)" :y2="y(b.rate)"/>
          <circle :cx="x(b.p)" :cy="y(b.rate)" r="5"/>
        </g>
        <text x="138" y="270" text-anchor="middle">平均报告概率</text>
      </svg>
      <div class="bins">
        <div v-for="b in data.rows" :key="b.span" class="bin">
          <div class="kv"><b>{{ b.span }}</b><span>{{ b.n }} 份</span></div>
          <div class="values">{{ b.n ? '均值 '+b.p+' · 通过 '+b.rate : '无样本' }}</div>
        </div>
      </div>
    </div>
    <div class="quiet">虚线表示预测与观察相等。每个点对应一个有答卷的桶，竖线表示两者的差距。空桶不画点。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.32em; margin:.55em 0; }
.study button { padding:.2em .06em; min-height:44px; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.display { display:grid; grid-template-columns:1fr 1fr; gap:1em; align-items:start; margin:.8em 0; }
svg { width:100%; max-width:360px; display:block; margin:auto; overflow:visible; }
text { fill:var(--vp-c-text-1); font-size:14px; }
.grid { fill:none; stroke:var(--vp-c-divider); }
.ideal { stroke:var(--vp-c-text-2); stroke-dasharray:4 4; stroke-width:1.5; }
.point line { stroke:var(--alt); stroke-width:2.5; }
.point circle { fill:var(--mark); stroke:var(--vp-c-bg); stroke-width:1.5; }
.bin { padding:.3em 0; border-bottom:1px solid var(--vp-c-divider); }
.bin b { color:var(--mark); }
.values { font-size:.94em; }
@container(max-width:30em){ .display { grid-template-columns:1fr; } }
</style>
