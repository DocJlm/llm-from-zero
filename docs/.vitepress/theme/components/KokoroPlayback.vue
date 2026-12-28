<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import experiment from '../../../../research/first-edition-review/part16-voice-record/lesson.json'
import transcriptions from '../../../../research/first-edition-review/part16-voice-record/asr-preview.json'
import { data as waves } from '../data/voice-trials.data.js'
import { boundaries, remaining, playhead, matchWave } from '../utils/speech-clock.mjs'
import { fileSHA256 } from '../utils/lab-downloads.mjs'

const rate = experiment.sample_rate
const material = ref('E05')
const speed = ref(1)
const item = computed(() => experiment.samples.find(entry => entry.id === material.value))
const trial = computed(() => item.value.variants.find(entry => entry.speed === speed.value) || item.value.variants[0])
const transcription = computed(() => transcriptions[trial.value.id])
const parts = computed(() => boundaries(trial.value))
const cursor = ref(0)
const complete = computed(() => parts.value.filter(p => p.end <= cursor.value).length)
const phase = ref('idle')
const active = computed(() => phase.value === 'playing' || phase.value === 'loading')
const status = { idle: '待开始', loading: '正在准备', playing: '进行中', stopped: '已打断', ended: '已到结尾', error: '已停止' }
const seconds = n => (n / rate).toFixed(3)
const attached = ref(false)
const input = ref(null)
const volume = ref(0.45)
const trouble = ref('')
let generation = 0, frame = 0, initial = 0, startAt = 0
let context, gain, file
let sources = []

function advance() {
  const now = attached.value ? context.currentTime : performance.now() / 1000
  cursor.value = playhead(initial, now - startAt, rate, trial.value.samples)
}

function halt(next = 'stopped') {
  generation++
  if (phase.value === 'playing') advance()
  if (frame) cancelAnimationFrame(frame)
  frame = 0
  for (const source of sources) {
    source.onended = null
    try { source.stop() } catch { /* A source can be disconnected before it starts. */ }
    source.disconnect()
  }
  sources = []
  phase.value = next
}

function seek(n) {
  halt('idle')
  cursor.value = n
}

function clearFile() {
  seek(0)
  if (input.value) input.value.value = ''
  file = null
  attached.value = false
  trouble.value = ''
}

async function attach(event) {
  const selected = event.target.files[0]
  if (!selected) return
  clearFile()
  const token = generation
  phase.value = 'loading'
  try {
    if (!selected.size || selected.size > 8 * 1024 * 1024) throw Error('请选择不超过 8 MiB 的本地 WAV。')
    const hash = await fileSHA256(selected)
    if (token !== generation) return
    if (!hash) throw Error('请用 HTTPS 或本机预览地址核对文件。')
    matchWave(waves, trial.value.id, hash)
    file = selected
    attached.value = true
    phase.value = 'idle'
  } catch (error) {
    if (token !== generation) return
    trouble.value = error.message
    phase.value = 'error'
  }
}

async function play() {
  if (trial.value.status !== 'generated' || active.value) return
  halt('loading')
  const token = generation
  trouble.value = ''
  if (cursor.value === trial.value.samples) cursor.value = 0
  initial = cursor.value
  try {
    if (attached.value) {
      if (!context) {
        context = new AudioContext({ sampleRate: rate })
        gain = context.createGain()
        gain.connect(context.destination)
      }
      gain.gain.value = volume.value
      await context.resume()
      if (token !== generation) return
      const buffer = await context.decodeAudioData(await file.arrayBuffer())
      if (token !== generation) return
      if (buffer.sampleRate !== rate || buffer.length !== trial.value.samples || buffer.numberOfChannels !== 1) {
        throw Error('解码结果与记录中的采样率、长度或声道数不符。')
      }
      startAt = context.currentTime + 0.04
      for (const piece of remaining(parts.value, initial)) {
        const source = context.createBufferSource()
        source.buffer = buffer
        source.connect(gain)
        sources.push(source)
        source.start(startAt + piece.delay / rate, piece.start / rate, piece.length / rate)
      }
    } else {
      startAt = performance.now() / 1000
    }
    phase.value = 'playing'
    const tick = () => {
      if (token !== generation) return
      advance()
      if (cursor.value >= trial.value.samples) halt('ended')
      else frame = requestAnimationFrame(tick)
    }
    tick()
  } catch (error) {
    if (token !== generation) return
    halt('error')
    trouble.value = String(error.message || error)
  }
}

watch(material, () => { speed.value = 1 }, { flush: 'sync' })
watch(() => trial.value.id, clearFile, { flush: 'sync' })
watch(volume, value => { if (gain) gain.gain.value = value })
onBeforeUnmount(() => {
  halt()
  file = null
  if (context) context.close().catch(() => {})
})
</script>

<template>
<section class="kokoro-playback" aria-label="合成记录与分块打断">
  <div class="settings">
    <label>原文材料<select v-model="material"><option v-for="s in experiment.samples" :value="s.id" :key="s.id">{{ s.id }} · {{ s.text.slice(0,28) }}</option></select></label>
    <label>速度参数<select v-model.number="speed"><option v-for="v in item.variants" :key="v.id" :value="v.speed">{{ v.speed.toFixed(1) }}</option></select></label>
  </div>
  <details v-if="item.text.length>160"><summary>查看完整原文</summary><p>{{ item.text }}</p></details>
  <p v-else>{{ item.text }}</p>
  <p v-if="trial.status!=='generated'">这项没有音频。{{ item.id==='T10'?'原文含 🧪，实验没有约定它应当怎样读。':trial.reason }}</p>
  <template v-else>
    <p class="dimensions">{{ item.voice }} · {{ trial.phoneme_counts.join(' + ') }} 个音素字符 · {{ trial.units }} 个时长单位 · {{ trial.samples }} 个采样点 · {{ seconds(trial.samples) }} 秒</p>
    <div class="mode"><strong>{{ attached ? '本地 WAV 已核对' : '无声演示' }}</strong> · {{ trial.id }} · {{ parts.length }} 块</div>
    <div class="track" aria-hidden="true">
      <div v-for="p in parts" :key="p.start" :style="{ flex: p.end - p.start }">
        <div :style="{ width: 100 * Math.min(1, Math.max(0, (cursor - p.start) / (p.end - p.start))) + '%' }" />
      </div>
    </div>
    <input class="position" type="range" v-model.number="cursor" aria-label="播放位置（采样点）"
      :aria-valuetext="seconds(cursor) + ' 秒'" min="0" :max="trial.samples" step="1" :disabled="active">
    <div class="readout">{{ seconds(cursor) }} / {{ seconds(trial.samples) }} 秒 · 已越过 {{ complete }} 个块尾</div>
    <div class="actions">
      <button type="button" :disabled="active" @click="play">{{ attached ? '播放本轮' : '开始演示' }}</button>
      <button type="button" :disabled="!active" @click="halt()">打断本轮</button>
      <button type="button" @click="seek(0)">回到开头</button>
    </div>
    <p role="status">{{ status[phase] }}<span v-if="trouble"> · {{ trouble }}</span></p>
    <div v-if="parts.length > 1" class="jumps">
      <span>跳到块首</span>
      <button type="button" v-for="(p,i) in parts" :key="p.start" @click="seek(p.start)">第 {{ i+1 }} 块 · {{ seconds(p.start) }} 秒</button>
    </div>
    <details>
      <summary>用本地 WAV 试听（可选）</summary>
      <p>按实验包 START.txt 在本地导出 {{ trial.id }}.wav。选择文件后只在浏览器内核对，不上传。摘要相同才能按这组边界播放。切换材料或速度会清除文件。</p>
      <label>选择本地 WAV<input type="file" ref="input" accept=".wav" @change="attach"></label>
      <div class="actions" v-if="attached">
        <label>音量<input v-model.number="volume" type="range" min="0" max="1" step="0.05"></label>
        <button type="button" @click="clearFile">移除本地文件</button>
      </div>
    </details>
    <details v-if="transcription" :key="trial.id">
      <summary>对照 Whisper tiny 的历史听写</summary>
      <p>{{ transcription.text || '（空输出）' }}</p>
      <p>与原文规范化后对齐，编辑 {{ transcription.edits }} 次，参考共 {{ transcription.units }} 个{{ item.lang === 'en' ? '英文词' : '字符' }}。单看文字差异还无法判定是哪一步出了错。</p>
    </details>
  </template>
</section>
</template>

<style scoped>
.kokoro-playback{border:1px solid var(--vp-c-divider);padding:clamp(12px,3vw,22px);border-radius:12px;overflow-wrap:anywhere}
.settings,.actions,.jumps{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.settings{align-items:end}
label{display:grid;grid-template-columns:minmax(0,1fr);min-width:0;gap:.2rem;max-width:100%;font-weight:600}
select,button,input::file-selector-button{max-width:100%;padding:.4rem .55rem;min-height:44px;color:var(--vp-c-text-1);background:var(--vp-c-bg-soft);border:1px solid var(--vp-c-divider);border-radius:6px;font:inherit}
input{min-width:0;max-width:100%;width:100%;accent-color:var(--vp-c-brand-1)}
select{text-overflow:ellipsis}
button:disabled{opacity:.54}button:not(:disabled),summary{cursor:pointer}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}
.track{display:flex;gap:3px;margin-top:.8rem}
.track>div{background:var(--vp-c-bg-soft);height:1rem;border-radius:3px;overflow:hidden}
.track>div>div{height:100%;background:var(--vp-c-brand-1)}
.mode strong,summary{color:var(--vp-c-brand-1)}
.readout,.dimensions,.jumps{color:var(--vp-c-text-2);font-size:.92em;font-variant-numeric:tabular-nums}
.position{display:block;min-height:32px;margin:0}
.actions,details{margin-top:.75rem}
</style>
