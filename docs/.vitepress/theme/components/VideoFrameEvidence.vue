<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import evidence from '../../../../research/first-edition-review/part16-video-record/lesson.json'

const paths = name => withBase('/labs/video-selection/' + name)
const selection = ref(0)
const slot = ref(3)
const view = computed(() => evidence.views[selection.value])
const index = computed(() => view.value.indices[slot.value])
const frame = computed(() => evidence.frames[index.value])
const group = computed(() => Math.floor(slot.value / 2))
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
  <p class="tokens">这一组在提示中的时间文字为 <code>{{ view.time_strings[group] }}</code>。整个输入含 {{ view.input_length }} 个 token，其中 {{ view.visual_positions }} 个是视频占位。</p>
  <table>
    <thead><tr><th>按所选画面判断</th><th>模型实际输出</th></tr></thead>
    <tbody><tr><td>{{ view.reference }} · {{ choices[view.reference] }}</td><td>{{ view.raw || '（空输出）' }}</td></tr></tbody>
  </table>
</section>
</template>

<style scoped>
.video-frame-evidence { margin: 1.4rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; }
.strategy, .slot { display: grid; gap: .35rem; max-width: 31rem; font-weight: 600; }
.strategy select { width: fit-content; max-width: 100%; color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 4px; padding: .25rem .6rem; }
figure { margin: 1rem 0; }
figure img { width: min(100%,288px); height: auto; image-rendering: pixelated; }
figcaption, .indices { font-size: .92rem; color: var(--vp-c-text-2); }
video { display: block; max-width: 100%; width: 384px; margin: .5rem 0; }
.movie { margin-bottom: .8rem; }
table { margin-bottom: 0; }
</style>
