<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import references from '../../../../labs/169-chime-blocks/reference.json'
import observations from '../../../../labs/169-chime-blocks/processor-results.json'

const selected = ref('two-files')
const mode = ref('chat')
const labels = {
  'one-second': '一秒低铃', 'two-files': '低铃、高铃分成两份', joined: '低铃、高铃合为一份',
  reversed: '高铃、低铃合为一份', 'before-boundary': '30 秒少一点',
  'at-boundary': '恰好 30 秒', 'past-boundary': '30 秒多一点', 'silent-extension': '补到 60 秒'
}
const refRow = computed(() => references.find(row => row.case === selected.value))
const observed = computed(() => observations.cases.find(row => row.case === selected.value))
const requests = computed(() => mode.value === 'chat' ? [observed.value.chat] : observed.value.transcription_per_file)
function originalWav(index) {
  const digest = observed.value.wav_sha256[index]
  return withBase('/labs/chime-blocks/' + digest.slice(0, 16) + '.wav')
}
</script>

<template>
  <section class="chime-lab" aria-label="提示音与音频位置">
    <div class="chime-controls">
      <label>录音组合
        <select v-model="selected"><option v-for="r in references" :key="r.case" :value="r.case">{{ labels[r.case] }}</option></select>
      </label>
      <label>处理任务
        <select v-model="mode"><option value="chat">一起提问</option><option value="transcribe">逐份转写</option></select>
      </label>
    </div>
    <div v-for="(file, i) in refRow.files" :key="originalWav(i)" class="clip">
      <p>附件 {{ i + 1 }} · {{ file.samples }} 个采样点 · 补齐后 {{ file.chunks }} 块</p>
      <audio controls preload="none" :src="originalWav(i)" :aria-label="'播放附件 ' + (i + 1)"></audio>
    </div>
    <div aria-live="polite" class="chime-result">
      <p>按原始波形核出的顺序：{{ refRow.reference_order.map(x => x === 'A' ? '低铃' : '高铃').join(' → ') }}。</p>
      <p v-for="(request, i) in requests" :key="i">
        请求 {{ i + 1 }} · {{ request.shape[0] }} 个梅尔特征块，每块 {{ request.shape[1] }} 个频带、{{ request.shape[2] }} 帧。
        {{ request.audio_positions }} 个音频位置，加上 {{ request.non_audio_ids.length }} 个其他标记，共 {{ request.input_length }} 个输入位置。
      </p>
    </div>
  </section>
</template>

<style scoped>
.chime-lab { margin: 1.25rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.chime-controls { display: flex; gap: .65rem 1rem; align-items: end; flex-wrap: wrap; }
.chime-controls label { display: grid; gap: .2rem; max-width: 100%; }
.chime-controls select { max-width: 100%; padding: .3em .45em; border: 1px solid var(--vp-c-divider); border-radius: .3em; color: var(--vp-c-text-1); background: var(--vp-c-bg); font: inherit; }
.clip audio { display: block; width: min(100%, 22rem); }
.clip p,.chime-result p { margin: .75em 0 .35em; }
</style>
