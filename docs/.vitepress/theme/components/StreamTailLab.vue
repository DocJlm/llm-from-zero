<script setup>
import { computed, ref } from 'vue'
import records from '../../../../labs/170-stream-tail/reference.json'

const samples = ref(9001)
const delay = ref(480)
const packet = ref('20ms')
const extend = ref(false)
const row = computed(() => records.find(r => r.samples === samples.value && r.delay_ms === delay.value &&
  r.packet === packet.value && r.extend === extend.value))
</script>

<template>
  <section class="stream-tail" aria-label="实时字幕末包实验">
    <div class="stream-choices">
      <label>录音采样点
        <select v-model="samples"><option v-for="n in [8999,9000,9001,10279,10280,16001]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label>目标延迟
        <select v-model="delay"><option v-for="d in [240,480,960,2400]" :key="d" :value="d">{{ d }} 毫秒</option></select>
      </label>
      <label>发包方式
        <select v-model="packet"><option value="20ms">每包 320 点</option><option value="uneven">不等长交替</option><option value="4096bytes">每包 2048 点</option></select>
      </label>
    </div>
    <label class="stream-toggle"><input v-model="extend" type="checkbox"> 结束前用静音补齐末窗</label>
    <div class="stream-result" aria-live="polite">
      <p>首窗需要 {{ row.first_required }} 点。{{ row.first_packet_sample === null ? '结束时仍未凑齐。' : '累计收到 ' + row.first_packet_sample + ' 点时，首窗就绪。' }}</p>
      <p>本次送入 {{ row.packets }} 包，补零 {{ row.appended_silence }} 点，共交出 {{ row.window_count }} 个窗口。</p>
      <p>录音中还有 {{ row.unwindowed_original_samples }} 个原始点没有进窗。</p>
      <p class="marker-label">末尾标记进窗 {{ row.marker_samples_in_windows }} / 64 点</p>
      <div class="marker" aria-hidden="true"><span :style="{width: row.marker_samples_in_windows / 64 * 100 + '%'}"></span></div>
    </div>
  </section>
</template>

<style scoped>
.stream-tail { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; margin: 1.3rem 0; }
.stream-choices { display: flex; flex-wrap: wrap; align-items: end; gap: .5rem 1rem; }
.stream-choices label { display: grid; max-width: 100%; gap: .25rem; }
.stream-choices select { max-width: 100%; padding: .25em .5em; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .25rem; }
.stream-toggle { display: flex; align-items: center; gap: .4rem; margin: .85rem 0; }
.stream-toggle input { appearance: auto; width: 1em; height: 1em; flex-shrink: 0; }
.stream-result p { margin: .45rem 0; }
.marker { height: .65rem; border: 1px solid var(--vp-c-divider); background-color: var(--vp-c-bg-soft); border-radius: .35rem; overflow: hidden; }
.marker span { display: block; height: 100%; background-color: var(--vp-c-brand-1); }
</style>
