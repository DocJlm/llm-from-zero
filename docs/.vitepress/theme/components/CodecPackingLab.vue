<script setup>
import { computed, ref } from 'vue'

const count = ref(25)
const mode = ref('fields')
const probe = ref(0.01)
const code = computed(() => Math.round(10 * (Math.tanh(probe.value) + 1)))
const width = computed(() => mode.value === 'rank' ? 172 : 193)
const bytes = computed(() => {
  const base = mode.value === 'rank' ? 21n : 32n
  const output = []
  let pending = 0n
  let bits = 0
  for (let t = 0; t < count.value; t++) {
    let frame = BigInt(7919 * t % 8192)
    for (let j = 0; j < 36; j++) {
      const index = t === 0 && j === 0 ? code.value : (j + 3 * t) % 21
      frame = frame * base + BigInt(index)
    }
    pending = (pending << BigInt(width.value)) | frame
    bits += width.value
    while (bits >= 8) {
      bits -= 8
      output.push(Number(pending >> BigInt(bits)))
      pending &= (1n << BigInt(bits)) - 1n
    }
  }
  if (bits > 0) output.push(Number(pending << BigInt(8 - bits)))
  return Uint8Array.from(output)
})
const preview = computed(() => Array.from(bytes.value.slice(0, 12), n => n.toString(16).padStart(2, '0')).join(' '))
function saveBytes() {
  const url = URL.createObjectURL(new Blob([bytes.value], { type: 'application/octet-stream' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = 'codec-' + mode.value + '-' + count.value + '.bin'
  anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
</script>

<template>
  <section class="codec-lab" aria-label="声音码本打包实验">
    <div class="codec-inputs">
      <label>音频帧数
        <select v-model="count"><option v-for="n in [0,1,2,7,8,13,25,125]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label>编号写法
        <select v-model="mode"><option value="fields">每项固定宽度</option><option value="rank">整帧编号</option></select>
      </label>
      <label>首帧首个声学值
        <select v-model="probe" :disabled="count === 0"><option v-for="n in [-0.2,-0.02,0.01,0.02,0.2]" :key="n" :value="n">{{ n }}</option></select>
      </label>
    </div>
    <div class="codec-result" aria-live="polite">
      <p>{{ count ? '首个声学值量化为编号 ' + code + '。' : '零帧没有声学编号。' }}</p>
      <p>{{ count }} 帧 × {{ width }} 位，共 {{ count * width }} 位；末尾补 {{ bytes.length * 8 - count * width }} 位，写出 {{ bytes.length }} 字节。</p>
      <p>开头字节（十六进制）：<code>{{ preview || '空' }}</code></p>
    </div>
    <button type="button" @click="saveBytes">保存这组编号</button>
  </section>
</template>

<style scoped>
.codec-lab { margin: 1.3rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.codec-inputs { display: flex; flex-wrap: wrap; align-items: end; gap: .5rem 1rem; }
.codec-inputs label { display: grid; max-width: 100%; gap: .2rem; }
.codec-inputs select,.codec-lab button { max-width: 100%; padding: .25em .5em; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; }
.codec-inputs select:disabled { opacity: .6; }
.codec-result p { margin: .65rem 0; }
.codec-result code { white-space: normal; overflow-wrap: anywhere; }
.codec-lab button { cursor: pointer; }
</style>
