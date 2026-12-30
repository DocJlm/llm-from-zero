<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { pairFrames } from '../utils/video-pairs.mjs'
import evidence from '../../../../research/first-edition-review/part16-video-record/lesson.json'

const paths = name => withBase('/labs/video-selection/' + name)
const selection = ref(0)
const slot = ref(3)
const view = computed(() => evidence.views[selection.value])
const index = computed(() => view.value.indices[slot.value])
const frame = computed(() => evidence.frames[index.value])
const group = computed(() => Math.floor(slot.value / 2))
const pairs = computed(() => pairFrames(evidence.frames,view.value))
const pair = computed(() => pairs.value[group.value])
const names = {
  'left-dark': '蓝卡在框左，灯灭', 'slot-dark': '蓝卡在框内，灯灭',
  'slot-light': '蓝卡在框内，灯亮', 'right-dark': '蓝卡在框右，灯灭'
}
const choices = { A: '灯先亮', B: '卡先进入框内', C: '画面证据不足' }

function choose(event) {
  const previous = index.value
  const selected = Number(event.target.value)
  const indices = evidence.views[selected].indices
  let nearest = 0
  for (let i = 1; i < indices.length; i++) {
    if (Math.abs(indices[i] - previous) < Math.abs(indices[nearest] - previous)) nearest = i
  }
  selection.value = selected
  slot.value = nearest
}
</script>

<template>
<section class="video-frame-evidence" aria-label="核对视频原帧与模型回答">
  <details class="movie"><summary>播放完整的 0.52 秒短片</summary>
    <video muted playsinline controls preload="metadata" :src="paths('B01-preview.mp4')" aria-label="蓝卡与绿灯原片的网页预览" />
  </details>
  <label class="strategy">送入模型的画面
    <select :value="selection" @change="choose">
      <option v-for="(v,i) in evidence.views" :key="v.id" :value="i">{{ v.label }}</option>
    </select>
  </label>
  <figure>
    <img :src="paths(frame.content_id+'.png')" :alt="names[frame.content_id]" width="288" height="192" />
    <figcaption>源帧 {{ index }} · {{ frame.ms }} 毫秒 · {{ names[frame.content_id] }}</figcaption>
  </figure>
  <label class="slot">查看输入中的第 {{ slot + 1 }} / {{ view.indices.length }} 张画面
    <input type="range" min="0" :max="view.indices.length-1" step="1" v-model.number="slot" aria-label="输入画面序号" />
  </label>
  <p class="indices">源帧索引 {{ view.indices.join('、') }}</p>
  <div class="pair" aria-live="polite" aria-atomic="true">
    <strong>第 {{ group + 1 }} 组 · <span class="unit">中心 {{ pair.center }} 毫秒</span></strong>
    <div class="members">
      <button v-for="(m,i) in pair.members" :key="i" type="button" :disabled="i===1 && pair.padded"
        :aria-pressed="slot===m.slot && !(i===1 && pair.padded)" @click="slot=m.slot">
        <span>{{ i===1 && pair.padded ? '补齐' : '源帧' }} {{ m.id }}</span>
        <span>{{ m.ms }} 毫秒</span>
      </button>
    </div>
    <p v-if="pair.padded" class="pad">为凑成一对又用了一次最后一帧，原片没有多出一张。</p>
    <div>提示中的时间文字 <code>{{ pair.tag }}</code></div>
    <div v-if="pair.matches.length>1" class="matches">
      <span>同一段时间文字对应 {{ pair.matches.length }} 组画面</span>
      <button v-for="i in pair.matches" :key="i" type="button" :aria-pressed="i===group" @click="slot=pairs[i].members[0].slot">
        第 {{ i+1 }} 组 · {{ pairs[i].center }} 毫秒
      </button>
    </div>
  </div>
  <p class="tokens">整个输入含 {{ view.input_length }} 个 token，其中 {{ view.visual_positions }} 个是视频占位。</p>
  <table>
    <thead><tr><th>按所选画面判断</th><th>模型实际输出</th></tr></thead>
    <tbody><tr><td>{{ view.reference }} · {{ choices[view.reference] }}</td><td>{{ view.raw || '（空输出）' }}</td></tr></tbody>
  </table>
</section>
</template>

<style scoped>
.video-frame-evidence { margin: 1.4rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; }
.strategy, .slot { display: grid; gap: .35rem; max-width: 31rem; font-weight: 600; }
.movie summary,figcaption,.pair strong,.matches > span { text-wrap:balance; }
.pair strong { display:block; }
.strategy select { min-height:44px; font-size:1rem; width: fit-content; max-width: 100%; color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 4px; padding: .25rem .6rem; }
figure { margin: 1rem 0; }
figure img { width: min(100%,288px); height: auto; image-rendering: pixelated; }
figcaption, .indices { font-size: .92rem; color: var(--vp-c-text-2); }
video { display: block; max-width: 100%; width: 384px; margin: .5rem 0; }
.movie { margin-bottom: .8rem; }
.pair { margin-top:.7rem; padding:.8rem; background:var(--vp-c-bg-soft); border-radius:8px; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
.members,.matches { display:grid; gap:8px; margin:.5rem 0; }
.members { grid-template-columns:1fr 1fr; }
.pair button { min-height:44px; border:1px solid var(--vp-c-divider); border-radius:6px; padding:.4rem; background:var(--vp-c-bg); color:var(--vp-c-text-1); }
.pair button span { display:block; }
.pair button[aria-pressed=true] { border-color:var(--vp-c-brand-1); color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); }
.pair button:disabled { color:var(--vp-c-text-2); border-style:dashed; }
.pair button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.pair .pad { margin:.6rem 0; }
.pair .unit { white-space:nowrap; }
.pair button { font-size:1rem; }
@media (max-width:420px) {
  .matches button { font-size:.95rem; }
  .members button { padding-inline:.15rem; }
}
.matches { border-top:1px solid var(--vp-c-divider); padding-top:.6rem; margin-bottom:0; }
@media (min-width:600px) {
  .matches { grid-template-columns:1fr 1fr; }
  .matches > span { grid-column:1/-1; }
}
table { margin-bottom: 0; }
</style>
