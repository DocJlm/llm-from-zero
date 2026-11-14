<script setup>
import { computed, ref } from 'vue'
import profiles from '../../../../labs/175-hybrid-history/profiles.json'

const length = ref(512)
const batch = ref(1)
const width = ref(2)
const lengths = [0, 1, 7, 8, 512, 528, 529, 530, 4096, 65536, 131072]
const names = { micro: 'Micro', 'h-micro': 'H-Micro', 'h-tiny': 'H-Tiny', 'h-small': 'H-Small' }
const number = new Intl.NumberFormat('zh-CN')
const rows = computed(() => Object.entries(profiles).map(([id, p]) => {
  const unit = batch.value * width.value
  const recurrent = p.layers - p.attention_layers
  const kv = 2 * p.attention_layers * p.kv_heads * p.head_size * length.value * unit
  const conv = recurrent * (p.inner + 2 * p.groups * p.state_size) * p.conv_kernel * unit
  const ssm = recurrent * p.ssm_heads * p.ssm_head_size * p.state_size * unit
  return { id, name: names[id], kv, conv, ssm, total: kv + conv + ssm }
}))
const maxBytes = computed(() => Math.max(...rows.value.map(r => r.total)))
const difference = computed(() => rows.value[1].total - rows.value[0].total)
</script>

<template>
  <section class="history-lab" aria-label="Granite 历史缓存实验">
    <div class="history-controls">
      <label>每条对话的位置数
        <select v-model.number="length"><option v-for="n in lengths" :key="n" :value="n">{{ number.format(n) }}</option></select>
      </label>
      <label>并行对话数
        <select v-model.number="batch"><option v-for="n in [1,2,8]" :key="n" :value="n">{{ n }}</option></select>
      </label>
      <label>每个元素的字节数
        <select v-model.number="width"><option :value="2">2 字节</option><option :value="4">4 字节</option></select>
      </label>
    </div>
    <p class="history-gap" aria-live="polite">{{ difference === 0 ? '两种 Micro 的历史载荷相等。' : 'H-Micro 比 Micro ' + (difference > 0 ? '多' : '少') + '用 ' + number.format(Math.abs(difference)) + ' 字节。' }}</p>
    <p>条长按本组最大合计等比例绘制。蓝色为键值，橙色为卷积状态，紫色为循环状态。</p>
    <div v-for="r in rows" :key="r.id" class="history-row">
      <strong>{{ r.name }}</strong>
      <div class="history-track" aria-hidden="true">
        <span v-for="key in ['kv','conv','ssm']" :key="key" :class="key" :style="{ width: (r[key] / maxBytes * 100) + '%' }"></span>
      </div>
      <dl><div v-for="[label,key] in [['键值','kv'],['卷积状态','conv'],['循环状态','ssm'],['合计','total']]" :key="key">
        <dt>{{ label }}</dt><dd>{{ number.format(r[key]) }} 字节</dd>
      </div></dl>
    </div>
  </section>
</template>

<style scoped>
.history-lab { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.history-controls, .history-row dl { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 9rem),1fr)); gap: .7rem; }
.history-controls label { display: grid; gap: .25rem; align-content: start; }
.history-controls select { max-width: 100%; font: inherit; color: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .2em .4em; }
.history-row { border-top: 1px solid var(--vp-c-divider); padding: .8rem 0; }
.history-row dl { margin: .45rem 0 0; }
.history-row dt { color: var(--vp-c-text-2); font-size: .85em; }
.history-row dd { margin: 0; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.history-track { display: flex; height: .7rem; margin-top: .35rem; background: var(--vp-c-bg-soft); border-radius: .15rem; overflow: hidden; }
.kv { background: #4278bd; } .conv { background: #c26e27; } .ssm { background: #8c63ba; }
.history-gap { font-weight: 600; }
</style>
