<script setup>
import { computed, ref } from 'vue'
import source from '../data/video-family-check.json'

const a = ref(0)
const b = ref(0)
const together = ref(true)
const same = computed(() => source.v1.example[0].frame_sha256[a.value] === source.v1.example[1].frame_sha256[b.value])
const names = { train:'训练', validation:'验证', test:'测试' }
const rows = computed(() => [a.value,b.value].map((frame,i) => ({
  frame, x:source.v1.example[i].positions[frame][0],
  sha:source.v1.example[i].frame_sha256[frame].slice(0,10),
  old:names[source.v1.example[i].split], current:names[source.v2.example[i].split]
})))
function adjust (i,event) {
  const n = Number(event.target.value)
  if (i === 0 || together.value) a.value = n
  if (i === 1 || together.value) b.value = n
}
function reset () { a.value = 0; b.value = 0; together.value = true }
</script>

<template>
  <section class="clip-split" aria-label="跨集合重复画面检查">
    <header><strong>从哪一帧开始重合？</strong><button type="button" @click="reset">复位</button></header>
    <label class="lock"><input v-model="together" type="checkbox" @change="b=a">两段使用同一帧号</label>
    <div class="pair">
      <div v-for="(r,i) in rows" :key="i" class="example">
        <strong>{{ i===0 ? '从 32 向左' : '从 24 向右' }}</strong>
        <div>旧版{{ r.old }} → 新版{{ r.current }}</div>
        <svg viewBox="0 0 64 64" shape-rendering="crispEdges" role="img" :aria-label="'方块左上角坐标 '+r.x+'，16'">
          <rect width="64" height="64" fill="#101010" />
          <rect :x="r.x" y="16" width="8" height="8" fill="#e06020" />
          <rect :x="r.x" y="16" width="2" height="2" fill="black" />
        </svg>
        <div>第 {{ r.frame }} 帧 · x = {{ r.x }}</div>
        <input :value="r.frame" type="range" min="0" max="8" step="1" :aria-label="i===0?'向左片段帧号':'向右片段帧号'" @input="adjust(i,$event)">
        <code>{{ r.sha }}</code>
      </div>
    </div>
    <div class="check" aria-live="polite"><b>{{ same?'两帧像素完全相同':'两帧像素不同' }}</b> · 相距 {{ Math.abs(rows[0].x-rows[1].x) }} 像素</div>
    <p>图下显示原始 RGB 摘要的前十位。比较用完整的 SHA256。改版只改变集合归属，轨迹没有变。</p>
  </section>
</template>

<style scoped>
.clip-split { --ink:#185d90; --soft:#e3f0fc; padding:1.2rem; border:1px solid var(--vp-c-divider); border-top:3px solid var(--ink);
  background:var(--vp-c-bg-soft); border-radius:6px; font-size:.9rem; line-height:1.65; margin:1.5rem 0; }
.dark .clip-split { --ink:#9bd1ff; --soft:#203752; }
header,.lock { display:flex; align-items:center; gap:.5rem; min-height:44px; }
header { justify-content:space-between; font-size:1.05rem; }
button { color:var(--ink); min-width:44px; min-height:44px; font-size:.88rem; }
button,.lock,input { cursor:pointer; }
input { accent-color:var(--ink); }
input[type=checkbox] { appearance:auto; width:18px; height:18px; }
input[type=range] { display:block; width:100%; min-width:0; height:44px; }
:is(input,button):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:1rem; margin:.5rem 0 1rem; text-align:center; }
.example { min-width:0; font-variant-numeric:tabular-nums; }
svg { width:100%; max-width:192px; display:block; margin:.45rem auto; }
.check { background:var(--soft); color:var(--ink); padding:.6rem .8rem; }
.clip-split p { color:var(--vp-c-text-2); font-size:.81rem; margin:.75rem 0 0; }
@media(max-width:580px){
  .clip-split { padding:.65rem; font-size:.8rem; }
  .pair { gap:.5rem; }
  .clip-split p { margin-inline-end:3rem; }
}
</style>
