<script setup>
import { computed, ref } from 'vue'
import data from '../data/qwen-storage.json'
import { storageRows } from '../utils/qwen-storage.mjs'

const part = ref('all')
const unit = ref('GB')
const modes = [['all', '全部张量'], ['ngram', '只看查找表'], ['rest', '扣除查找表']]
const chart = computed(() => storageRows(data, part.value, unit.value))
const bars = n => (100 * n / chart.value.limit) + '%'
const number = n => n.toLocaleString('en-US')
</script>

<template>
  <section class="storage" aria-label="对照三个 35B-A3B 检查点">
    <div class="head">
      <strong>分片里装了什么</strong>
      <div role="group" aria-label="容量单位" class="units">
        <button v-for="u in ['GB','GiB']" :key="u" type="button" :aria-pressed="unit === u"
          @click="unit = u">{{ u }}</button>
      </div>
    </div>
    <div class="modes" role="group" aria-label="统计范围">
      <button v-for="[key,label] in modes" :key="key" type="button" :aria-pressed="part === key"
        @click="part = key">{{ label }}</button>
    </div>
    <div class="legend">
      <span><i class="ordinary"></i>其余张量</span>
      <span><i class="lookup"></i>短词组查找表</span>
    </div>
    <div role="status" aria-atomic="true">
      <div class="row" v-for="r in chart.rows" :key="r.key" :data-row="r.key">
        <div class="caption"><b>{{ r.label }}</b><strong>{{ r.value }} {{ unit }}</strong></div>
        <div class="track" aria-hidden="true">
          <i class="ordinary" :style="{width: bars(r.plain)}"></i>
          <i class="lookup" :style="{width: bars(r.lookup)}"></i>
        </div>
      </div>
      <div class="result">
        <template v-if="part === 'all'">前两份相差 <b>{{ chart.difference }} {{ unit }}</b>。切到“只看查找表”，看看它占差额的多少。</template>
        <template v-else-if="part === 'ngram'">Qwen4 的表占两代总差额的 <b>{{ chart.share }}%</b>。FP8 版的表连同它的比例尺，少用 {{ chart.saving }} {{ unit }}。</template>
        <template v-else>扣除这张表，两代仍差 <b>{{ chart.difference }} {{ unit }}</b>。剩下的部分包括视觉编码器、多词元预测模块等。这里仅做减法。</template>
      </div>
    </div>
    <small>各行共用同一把尺，最右端始终是 Qwen4 全部张量的大小。数值按选定单位保留三位小数。</small>
    <details>
      <summary>展开核对原始字节数</summary>
      <div v-for="r in chart.rows" :key="r.key" class="detail">
        <b>{{ r.label }} · {{ r.files }} 个文件</b>
        <span>当前选中部分</span><strong>{{ number(r.bytes) }}</strong>
        <span>全部张量</span><strong>{{ number(r.total) }}</strong>
        <span>文件头及长度字段</span><strong>{{ number(r.header) }}</strong>
        <span>分片合计</span><strong>{{ number(r.total + r.header) }}</strong>
      </div>
    </details>
  </section>
</template>

<style scoped>
.storage {
  --base: #14668d;
  --table: #b85319;
  --rule: var(--vp-c-divider);
  color: var(--vp-c-text-1);
  line-height: 1.55;
  font-variant-numeric: tabular-nums;
  border-block: 2px solid var(--base);
  padding: 1em 0;
  margin: 1.5em 0;
  container-type: inline-size;
}
:global(.dark) .storage { --base: #76c9ed; --table: #ffae70; }
.head, .legend, .caption, .modes, .units { display: flex; flex-wrap: wrap; align-items: center; }
.head, .caption { justify-content: space-between; gap: .3em 1em; }
.head > strong { font-size: 1.1em; }
button {
  font: inherit;
  cursor: pointer;
  color: var(--vp-c-text-2);
  background: transparent;
  padding: .35em .75em;
  min-height: 44px;
  border-radius: 6px;
}
button:focus-visible, summary:focus-visible { outline: 3px solid var(--base); outline-offset: 3px; }
.units, .modes { font-size: .9em; padding: 3px; gap: 3px; border-radius: 9px; background: var(--vp-c-bg-soft); }
.modes { margin: .8em 0 1em; }
.modes button { flex: 1 0 max-content; }
button:hover { color: var(--base); }
button[aria-pressed="true"] { background: var(--vp-c-bg); box-shadow: 0 1px 4px #0002; color: var(--base); font-weight: 650; }
.legend { gap: .35em 1.3em; font-size: .86em; color: var(--vp-c-text-2); }
.legend i { display: inline-block; margin-right: .42em; width: 1.25em; height: .76em; }
.ordinary { background: var(--base); }
.lookup { background: repeating-linear-gradient(-45deg,transparent 0 4px,#fff5 4px 6px),var(--table); }
.row { margin: 1.05em 0; }
.caption strong { font-size: 1.06em; }
.track { margin-top: .24em; background: var(--vp-c-bg-soft); height: 1em; display: flex; overflow: hidden; border-radius: 3px; }
@media (prefers-reduced-motion: no-preference) { .track i { transition: width .2s ease-out; } }
.result { border-left: 3px solid var(--table); padding: .35em 0 .35em .8em; }
.result b { color: var(--table); }
small { display: block; color: var(--vp-c-text-2); margin: .8em 0; font-size: .86em; }
.storage details { padding: 0; margin: 0; border: 0; }
summary { color: var(--base); cursor: pointer; line-height: 1.5; padding: .55em 0; }
.detail { border-top: 1px solid var(--rule); padding: .7em 0; display: grid; grid-template-columns: 1fr auto; gap: .2em .6em; font-size: .91em; }
.detail b { grid-column: 1 / -1; }
.detail span { color: var(--vp-c-text-2); }
.detail strong { text-align: right; overflow-wrap: anywhere; }
@container (max-width: 25em) {
  .modes { display: grid; grid-template-columns: 1fr; }
  .detail { grid-template-columns: 1fr; }
  .detail strong { text-align: left; }
  .caption { gap: 0 .5em; }
}
</style>
