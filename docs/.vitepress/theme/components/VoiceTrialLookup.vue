<script setup>
import { computed, ref, onBeforeUnmount } from 'vue'
import { data as waves } from '../data/voice-trials.data.js'
import { fileSHA256 } from '../utils/lab-downloads.mjs'

const examples = [
  ['D03-0011', 'E05 · 六次相同'],
  ['D02-0002', 'E01 · 冷启动'],
  ['D02-0015', 'E01 · 预热后'],
  ['D02-0005', 'T01 · 四线程']
]
const sample = ref(examples[0][0])
const chosen = ref('')
const message = ref('')
const group = computed(() => sample.value
  ? waves.find(w => w.runs.some(r => r.id === sample.value))
  : chosen.value && waves.find(w => w.wav === chosen.value || w.flac === chosen.value))
const formats = computed(() => group.value?.flac === chosen.value ? 'FLAC' : 'WAV')
const input = ref(null)
let turn = 0
onBeforeUnmount(() => { turn++ })

function select(id) {
  turn++
  sample.value = id
  chosen.value = ''
  message.value = ''
  input.value.value = ''
}

async function inspect(event) {
  const file = event.target.files[0]
  if (!file) return
  const current = ++turn
  sample.value = ''
  chosen.value = ''
  if (!file.size || file.size > 8 * 1024 * 1024) {
    message.value = '请选一份非空文件，登记的每份文件都小于 8 MiB。'
    return
  }
  message.value = '正在本地计算文件摘要…'
  try {
    const hash = await fileSHA256(file)
    if (turn !== current) return
    if (!hash) {
      message.value = '当前环境无法计算摘要。请用 HTTPS 或本机预览地址打开此页。'
      return
    }
    chosen.value = hash
    message.value = group.value ? '' : '没有匹配的文件。换过封装或改过文件头也会改变摘要，不能据此判断音质。'
  } catch {
    if (turn === current) message.value = '读取或计算失败，请重新选择可读取的文件。'
  }
}
</script>

<template>
  <section class="wave-lookup" aria-label="按文件查语音请求">
    <div class="presets" role="group" aria-label="查看原始 WAV 的记录">
      <button v-for="[id,label] of examples" :key="id" type="button"
        :aria-pressed="sample === id" @click="select(id)">{{ label }}</button>
    </div>
    <label>或在本地核对一份 WAV / FLAC
      <input ref="input" type="file" accept=".wav,.flac" @change="inspect" />
    </label>
    <small>只在浏览器中按文件内容核对，不上传、不播放。选上方任一示例可清除文件。</small>
    <div class="result" role="status" aria-atomic="true">
      <template v-if="group">
        <strong>{{ sample ? '示例 WAV' : '匹配到 ' + formats }} · {{ group.material }} · {{ group.threads }} 线程</strong>
        <div>{{ group.voice }}　速度 {{ group.speed.toFixed(1) }}　{{ group.samples.toLocaleString('en-US') }} 点　{{ (group.samples / 24000).toFixed(3) }} 秒</div>
        <div v-if="formats === 'FLAC'">这份 FLAC 选自 {{ group.selected }}。下方按压缩前的 WAV 合并请求。</div>
        <div class="caption">原 WAV 完全相同的请求共 {{ group.runs.length }} 条</div>
        <p class="clock-note">每行从处理原文开始计时，到整份 WAV 在内存中准备好为止。未计写盘或播放时间。</p>
        <div class="runs">
          <div v-for="run in group.runs" :key="run.id">
            <span>{{ run.id }}</span><span>{{ run.cold ? '冷启动' : '预热后' }}</span>
            <span class="ready">{{ run.readySeconds.toFixed(3) }} 秒</span>
            <b v-if="run.id === group.selected">课文选用</b>
          </div>
        </div>
      </template>
      <template v-else>{{ message }}</template>
    </div>
    <details v-if="group" :key="group.wav + formats">
      <summary>查看完整 SHA-256</summary>
      <div>原 WAV 文件</div><code>{{ group.wav }}</code>
      <div>有符号 16 位小端 PCM 采样数据</div><code>{{ group.pcm }}</code>
      <template v-if="group.flac">
        <div>课文 FLAC 文件</div><code>{{ group.flac }}</code>
      </template>
    </details>
  </section>
</template>

<style scoped>
.clock-note { font-size:.94em; color:var(--vp-c-text-2); }
.runs > div { display:grid; grid-template-columns:1fr auto; gap:3px 8px; align-items:baseline;
  padding:8px 10px; background:var(--vp-c-bg-soft); border-radius:7px; }
.runs .ready { white-space:nowrap; font-variant-numeric:tabular-nums; font-weight:600; color:var(--vp-c-brand-1); }
.wave-lookup {
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  padding: clamp(12px, 3vw, 22px);
  font-size: 0.94em;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.presets { display: flex; flex-wrap: wrap; gap: 8px; }
.presets button, input::file-selector-button {
  background: var(--vp-c-bg-soft);
  color: var(--vp-c-text-1);
  border: 1px solid var(--vp-c-divider);
  border-radius: 7px;
  padding: 6px 10px;
  min-height: 40px;
  font: inherit;
  cursor: pointer;
}
.presets button[aria-pressed=true] {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  border-color: currentColor;
}
button:focus-visible, input:focus-visible, summary:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
label, input { display: block; width: 100%; min-width: 0; margin-top: 12px; }
input { margin: 6px 0; font-size: 0.92em; }
small { display: block; color: var(--vp-c-text-2); font-size: 0.9em; }
.result { border-top: 1px solid var(--vp-c-divider); padding-top: 12px; margin-top: 14px; }
.runs { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: 4px 12px; }
.runs span { font: 0.97em var(--vp-font-family-mono); }
.runs b { text-align:right; color: var(--vp-c-brand-1); font-size: 0.9em; }
.caption, details, details div { margin-top: 0.65em; }
summary { color: var(--vp-c-brand-1); cursor: pointer; }
.wave-lookup code { display: block; white-space: normal; word-break: break-all; }
</style>
