<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import experiment from '../../../../research/first-edition-review/part16-voice-record/lesson.json'
import transcriptions from '../../../../research/first-edition-review/part16-voice-record/asr-preview.json'

const material = ref('E05')
const speed = ref(1)
const item = computed(() => experiment.samples.find(entry => entry.id === material.value))
const trial = computed(() => item.value.variants.find(entry => entry.speed === speed.value) || item.value.variants[0])
const transcription = computed(() => transcriptions[trial.value.id])
watch(material, () => { speed.value = 1 }, { flush: 'sync' })

const phase = ref('idle')
const position = ref(0)
const scheduled = ref(0)
const finished = ref(0)
const volume = ref(0.45)
const trouble = ref('')
const phaseText = {
  idle: '待播放', loading: '正在解码音频', playing: '已排入播放',
  stopped: '本轮已停止', ended: '本轮已播完', error: '播放失败'
}
const active = computed(() => phase.value === 'loading' || phase.value === 'playing')
let generation = 0
let context, gain, request
let sources = []
let animation = 0
let startAt = 0
let playingDuration = 0

function playbackPosition() {
  return Math.max(0, Math.min(playingDuration, context.currentTime - startAt))
}

function halt(clear = false) {
  const hadWork = active.value
  if (phase.value === 'playing') position.value = playbackPosition()
  generation++
  request?.abort()
  request = null
  cancelAnimationFrame(animation)
  animation = 0
  for (const source of sources) {
    source.onended = null
    try { source.stop() } catch { /* An already-ended source needs only disconnecting. */ }
    source.disconnect()
  }
  sources = []
  if (clear) {
    phase.value = 'idle'
    position.value = 0
    scheduled.value = 0
    finished.value = 0
    trouble.value = ''
  } else if (hadWork) {
    phase.value = 'stopped'
  }
}

async function play() {
  const selected = trial.value
  if (selected.status !== 'generated') return
  halt(true)
  const token = generation
  phase.value = 'loading'
  try {
    if (!context) {
      context = new AudioContext({ sampleRate: experiment.sample_rate })
      gain = context.createGain()
      gain.connect(context.destination)
    }
    gain.gain.value = volume.value
    await context.resume()
    if (token !== generation) return
    request = new AbortController()
    const response = await fetch(withBase('/labs/generated-speech/' + selected.file), { signal: request.signal })
    if (!response.ok) throw Error('HTTP ' + response.status)
    const buffer = await context.decodeAudioData(await response.arrayBuffer())
    if (token !== generation) return
    if (Math.abs(buffer.duration - selected.seconds) > 2 / context.sampleRate) {
      throw Error('音频时长与记录不符')
    }
    startAt = context.currentTime + 0.04
    playingDuration = selected.seconds
    let offset = 0
    for (const samples of selected.chunk_samples) {
      const source = context.createBufferSource()
      source.buffer = buffer
      source.connect(gain)
      sources.push(source)
      source.onended = () => {
        source.disconnect()
        if (token !== generation) return
        finished.value++
        if (finished.value === selected.chunk_samples.length) {
          phase.value = 'ended'
          position.value = selected.seconds
          sources = []
          cancelAnimationFrame(animation)
          animation = 0
        }
      }
      const begin = offset / experiment.sample_rate
      source.start(startAt + begin, begin, samples / experiment.sample_rate)
      offset += samples
    }
    scheduled.value = sources.length
    phase.value = 'playing'
    const advance = () => {
      if (token !== generation || phase.value !== 'playing') return
      position.value = playbackPosition()
      animation = requestAnimationFrame(advance)
    }
    advance()
  } catch (error) {
    if (token !== generation) return
    halt()
    phase.value = 'error'
    trouble.value = String(error.message || error)
  }
}
watch(() => trial.value.id, () => halt(true), { flush: 'sync' })
watch(volume, value => { if (gain) gain.gain.value = value })
onBeforeUnmount(() => {
  halt(true)
  if (context) context.close().catch(() => {})
})
</script>

<template>
<section class="kokoro-playback" aria-label="预置声线的实际合成与打断">
  <div class="settings">
    <label>原文材料<select v-model="material"><option v-for="s in experiment.samples" :value="s.id" :key="s.id">{{ s.id }} · {{ s.text.slice(0,28) }}</option></select></label>
    <label>速度参数<select v-model.number="speed"><option v-for="v in item.variants" :key="v.id" :value="v.speed">{{ v.speed.toFixed(1) }}</option></select></label>
  </div>
  <details class="long-script" v-if="item.text.length>160"><summary>查看完整原文</summary><p>{{ item.text }}</p></details>
  <p v-else class="source-text">{{ item.text }}</p>
  <p v-if="trial.status!=='generated'" class="blocked">这项没有音频。{{ item.id==='T10'?'原文含 🧪，实验没有约定它应当怎样读。':trial.reason }}</p>
  <template v-else>
    <p class="dimensions">{{ item.voice }} · {{ trial.phoneme_counts.join(' + ') }} 个音素字符 · {{ trial.units }} 个时长单位 · {{ trial.samples }} 个样本 · {{ trial.seconds.toFixed(3) }} 秒</p>
    <div class="actions">
      <button type="button" :disabled="active" @click="play">播放本轮</button>
      <button type="button" :disabled="!active" @click="halt()">打断本轮</button>
      <label>音量<input v-model.number="volume" type="range" min="0" max="1" step="0.05"></label>
    </div>
    <progress aria-label="播放进度" :value="position" :max="trial.seconds" />
    <p class="output" aria-live="polite"><strong>{{ phaseText[phase] }}</strong> · 已排入 {{ scheduled }} 块，完整结束 {{ finished }} 块<span v-if="trouble"> · {{ trouble }}</span></p>
    <p class="clock">播放时钟 {{ position.toFixed(2) }} / {{ trial.seconds.toFixed(2) }} 秒 · <a :href="withBase('/labs/generated-speech/'+trial.file)" download>下载这段合成音频</a></p>
    <details v-if="transcription" class="transcription">
      <summary>对照 Whisper tiny 的听写</summary>
      <p>{{ transcription.text || '（空输出）' }}</p>
      <p>与原文规范化后对齐，编辑 {{ transcription.edits }} 次，参考共 {{ transcription.units }} 个{{ item.lang === 'en' ? '英文词' : '字符' }}。可试听有差异的地方，再判断是合成、识别还是书写形式造成的。</p>
    </details>
  </template>
</section>
</template>

<style scoped>
.settings,.actions{display:flex;flex-wrap:wrap;align-items:end;gap:.7rem 1rem}
label{display:grid;grid-template-columns:minmax(0,1fr);min-width:0;gap:.2rem;max-width:100%;font-weight:600}
select,button{max-width:100%;padding:.35rem .6rem;color:var(--vp-c-text-1);background:var(--vp-c-bg-soft);border:1px solid var(--vp-c-divider);border-radius:5px}
button:disabled{opacity:.54} button:not(:disabled){cursor:pointer}
progress{width:100%;height:.65rem;margin-top:1rem;accent-color:var(--vp-c-brand-1)}
.clock,.dimensions{color:var(--vp-c-text-2);font-size:.9rem}.source-text{overflow-wrap:anywhere}.output{margin-bottom:0}
</style>
