<script setup>
import { computed, ref } from 'vue'
import records from '../../../../labs/176-reading-room-turns/rendered.json'

const stage = ref('after-tool')
const mode = ref('default')
const keep = ref(false)
const prefix = ref(true)
const pairs = computed(() => records.settings
  .filter(s => s.stage === stage.value && s.mode === mode.value && s.keep === keep.value && s.prefix === prefix.value)
  .map(s => ({ version: s.version, ...records.outputs[s.output] })))
</script>

<template>
  <section class="room-lab" aria-label="阅览室对话模板实验">
    <div class="room-controls">
      <label>对话停在哪里
        <select v-model="stage"><option value="question">读者刚问空位</option><option value="after-tool">已收到桌位记录</option></select>
      </label>
      <label>回答方式
        <select v-model="mode"><option value="default">默认</option><option value="low">低开销</option><option value="direct">直接作答</option></select>
      </label>
      <label><input v-model="keep" type="checkbox">保留上一轮的过程标记</label>
      <label><input v-model="prefix" type="checkbox">加上下一条助手前缀</label>
    </div>
    <div class="room-outputs">
      <div v-for="r in pairs" :key="r.version" class="room-version">
        <strong>Granite {{ r.version }} · 3B</strong>
        <p aria-live="polite">{{ r.ids.length }} 个输入词元</p>
        <dl>
          <dt>末尾六个编号</dt><dd class="room-tail">{{ r.ids.slice(-6).join(' ') }}</dd>
          <dt>上一轮标记 CARD-OLD</dt><dd>{{ r.text.includes('CARD-OLD') ? '保留' : '未写入' }}</dd>
          <dt>本轮标记 CARD-NEW</dt><dd>{{ r.text.includes('CARD-NEW') ? '保留' : '未写入' }}</dd>
        </dl>
        <details class="room-text"><summary>展开完整输入文本</summary><pre>{{ r.text }}</pre></details>
        <details class="room-ids"><summary>展开全部编号</summary><pre>{{ r.ids.join(' ') }}</pre></details>
      </div>
    </div>
  </section>
</template>

<style scoped>
.room-lab { padding: 1rem; margin: 1rem 0; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.room-controls, .room-outputs { display: grid; gap: .65rem 1rem; grid-template-columns: repeat(auto-fit,minmax(min(100%, 12rem),1fr)); }
.room-controls label { display: flex; align-items: center; flex-wrap: wrap; gap: .4rem; }
.room-controls select { max-width: 100%; color: inherit; background: var(--vp-c-bg); font: inherit; border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .2em .35em; }
.room-controls input { accent-color: var(--vp-c-brand-1); }
.room-outputs { margin-top: 1rem; }
.room-version { min-width: 0; border-top: 2px solid var(--vp-c-brand-1); padding-top: .55rem; }
.room-version dl { margin: .5rem 0; }
.room-version dt { font-size: .86em; color: var(--vp-c-text-2); }
.room-version dd { margin: 0 0 .5rem; overflow-wrap: anywhere; }
.room-version pre { margin: .45rem 0; font-size: .82em; white-space: pre-wrap; overflow-wrap: anywhere; }
.room-version summary { cursor: pointer; }
</style>
