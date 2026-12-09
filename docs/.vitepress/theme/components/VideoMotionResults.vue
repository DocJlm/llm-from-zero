<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'
import { withBase } from 'vitepress'

const motion = ref('left_s1'), training = ref(11), noise = ref(101), frame = ref(1)
const clips = shallowRef(null), error = ref(false), playing = ref(false)
const board = ref(null)
const motions = {
  left_s1:'左移 1 像素', right_s1:'右移 1 像素',
  left_s2:'左移 2 像素', right_s2:'右移 2 像素',
  left_s3:'左移 3 像素', right_s3:'右移 3 像素'
}
const names = ['目标', '逐帧版', '时间耦合版']
const key = computed(() => [motion.value,training.value,noise.value].join('|'))
const targetX = computed(() => 24 + frame.value * Number(motion.value.slice(-1)) * (motion.value.startsWith('left') ? -1 : 1))
const cache = new Map()
let token = 0, timer, manifest

function stop () { clearInterval(timer); playing.value = false }
function move (n) { stop(); frame.value = n }
function play () {
  if (playing.value) return stop()
  frame.value = 0
  playing.value = true
  timer = setInterval(() => {
    if (frame.value < 8) frame.value++
    else stop()
  },250)
}
function reset () {
  stop()
  motion.value = 'left_s1'
  training.value = 11
  noise.value = 101
  frame.value = 1
}
async function readBytes (id) {
  if (!cache.has(id)) {
    const reply = await fetch(withBase('/labs/video-motion/'+id+'.rgb'))
    if (!reply.ok) throw Error('Missing clip')
    const bytes = new Uint8Array(await reply.arrayBuffer())
    if (bytes.length !== 9*64*64*3) throw Error('Bad frame count')
    cache.set(id,bytes)
  }
  return cache.get(id)
}
async function load () {
  const current = ++token
  stop()
  error.value = false
  clips.value = null
  try {
    if (!manifest) {
      const response = await fetch(withBase('/labs/video-motion/index.json'))
      if (!response.ok) throw Error('Missing index')
      manifest = await response.json()
    }
    if (token !== current) return
    const id = manifest.group+'_'+motion.value
    const keys = [id, ...['independent','coupled'].map(a => [a,training.value,noise.value,id].join('-'))]
    const arrays = await Promise.all(keys.map(readBytes))
    if (token !== current) return
    clips.value = arrays.map((data,i) => ({ data, frames:i ? manifest.clips[keys[i]].frames : [] }))
    await nextTick()
    paint()
  } catch { if (current===token) error.value = true }
}
function paint () {
  if (!clips.value || !board.value) return
  const canvases = board.value.querySelectorAll('canvas')
  for (const [i,canvas] of canvases.entries()) {
    const ctx = canvas.getContext('2d')
    const pixels = ctx.createImageData(64,64)
    const raw = clips.value[i].data
    for (let j=0, start=frame.value*12288; j<4096; j++) {
      const offset=start+3*j
      pixels.data[4*j]=raw[offset]
      pixels.data[4*j+1]=raw[offset+1]
      pixels.data[4*j+2]=raw[offset+2]
      pixels.data[4*j+3]=255
    }
    ctx.putImageData(pixels,0,0)
  }
}
function assessment (i) {
  if (frame.value===0) return '已知首帧'
  if (!i) return 'x = '+targetX.value
  const info = clips.value[i].frames[frame.value-1]
  return info.valid ? 'x = '+info.box[0] : '未检出'
}
onMounted(load)
watch(key,load)
watch(frame,paint,{flush:'post'})
onUnmounted(() => { token++; stop() })
</script>

<template>
  <section class="motion-results" aria-label="同一首帧的两种模型输出">
    <header><strong>把目标和预测放在一起</strong><button type="button" @click="reset">复位</button></header>
    <div class="options">
      <label>每帧移动<select v-model="motion"><option v-for="(name,v) in motions" :key="v" :value="v">{{ name }}</option></select></label>
      <label>训练种子<select v-model.number="training"><option v-for="s in [11,29,47]" :key="s" :value="s">{{ s }}</option></select></label>
      <label>采样种子<select v-model.number="noise"><option v-for="s in [101,103,107,109]" :key="s" :value="s">{{ s }}</option></select></label>
    </div>
    <div class="stamp">
      <span>{{ motion.endsWith('3') ? '速度外推' : '常规测试' }}</span>
      <span>第 {{ frame }} 帧  /  {{ (frame/4).toFixed(2) }} 秒</span>
    </div>
    <div v-if="error" role="alert">没有读到完整记录。<button type="button" @click="load">重新读取</button></div>
    <div v-else-if="clips" ref="board" :data-selection="key" class="strip">
      <div v-for="(clip,i) in clips" :key="i">
        <strong>{{ names[i] }}</strong>
        <canvas width="64" height="64" :aria-label="names[i]+'第'+frame+'帧，'+assessment(i)" role="img" />
        <div class="outcome">{{ assessment(i) }}</div>
        <small v-if="frame">{{ i ? '候选 '+clip.frames[frame-1].area : '色块 60' }} 像素</small>
        <small v-else>不计入评分</small>
      </div>
    </div>
    <p v-else role="status">正在读取原始像素…</p>
    <div class="controls">
      <button class="play" type="button" :disabled="!clips" @click="play">{{ playing ? '暂停' : '从头播放' }}</button>
      <button type="button" aria-label="上一帧" :disabled="!frame || !clips" @click="move(frame-1)">−</button>
      <input type="range" aria-label="媒体帧号" min="0" max="8" step="1" :value="frame" :disabled="!clips" @input="move(Number($event.target.value))">
      <button type="button" aria-label="下一帧" :disabled="frame===8 || !clips" @click="move(frame+1)">+</button>
    </div>
    <p class="note">固定测试清单的第一组首帧，展示两版第 200 步的原始结果。每秒 4 帧。候选像素只按颜色筛选，还要检查面积和外接框才能报告位置。</p>
  </section>
</template>

<style scoped>
.motion-results { --ink:#145880; margin:1.5rem 0; padding:1.1rem; border:1px solid var(--vp-c-divider); border-top:3px solid var(--ink);
  border-radius:6px; background:var(--vp-c-bg-soft); font-size:.87rem; line-height:1.6; }
.dark .motion-results { --ink:#9fd7ff; }
header,.stamp,.controls { display:flex; align-items:center; gap:.6rem; justify-content:space-between; }
header { font-size:1.04rem; }
button,select,input { cursor:pointer; min-height:44px; }
button { color:var(--ink); min-width:44px; border-radius:4px; }
button:disabled { opacity:.4; cursor:default; }
header button { font-size:.86rem; }
:is(input,button,select):focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.options,.strip { display:grid; gap:.65rem; }
.options { grid-template-columns:1.5fr 1fr 1fr; margin:.6rem 0 .9rem; }
select { display:block; width:100%; color:inherit; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider);
  border-radius:4px; padding:.35rem; appearance:auto; font:inherit; margin-top:.2rem; }
.stamp { border-top:1px solid var(--vp-c-divider); padding:.7rem 0; color:var(--ink); font-weight:600; font-variant-numeric:tabular-nums; }
.strip { grid-template-columns:repeat(3,minmax(0,1fr)); text-align:center; }
canvas { display:block; width:100%; aspect-ratio:1; margin:.35rem auto; image-rendering:pixelated; }
.outcome { font-weight:600; }
small,.motion-results .note { color:var(--vp-c-text-2); font-size:.81rem; }
.controls { margin-top:.95rem; }
.controls button { background:var(--vp-c-bg); font-size:1.1rem; }
.controls .play { background:var(--ink); color:var(--vp-c-bg); font-size:.85rem; min-width:5.2rem; }
input { accent-color:var(--ink); flex:1; width:0; min-width:0; }
.motion-results .note { margin:.65rem 0 0; }
@media(max-width:580px) {
  .motion-results { padding:.6rem; font-size:.78rem; }
  header { font-size:.94rem; }
  .strip,.options,.controls { gap:.32rem; }
  .options { grid-template-columns:minmax(0,1.6fr) repeat(2,minmax(0,1fr)); }
  select { padding:.15rem; }
  small { font-size:.72rem; }
  .controls .play { min-width:4.5rem; font-size:.78rem; }
  .motion-results .note { margin-inline-end:3rem; }
}
</style>
