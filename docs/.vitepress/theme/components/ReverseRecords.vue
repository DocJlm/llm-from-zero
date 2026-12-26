<script setup>
import { computed, ref } from 'vue'
import { examples, loops, traceRecords } from '../utils/reverse-records.mjs'

const sample = ref(0)
const loop = ref(0)
const step = ref(0)
const run = computed(() => traceRecords(sample.value, loop.value))
const taken = computed(() => run.value.visits.slice(0, step.value))
const current = computed(() => taken.value.at(-1))
const finished = computed(() => step.value === run.value.visits.length)
const next = computed(() => run.value.visits[step.value])
const read = computed(() => taken.value.filter(row => !row.error))
const total = computed(() => current.value?.total ?? 0)

function select(which, mode) {
  step.value = 0
  sample.value = which
  loop.value = mode
}

const message = computed(() => {
  const { records, start, stop } = run.value
  if (current.value?.error) return 'IndexError · 没有索引 ' + start + '，程序在第一次取值时就停了。'
  if (!records.length) return '起点 ' + start + ' 不大于 ' + stop + '，循环没有执行，也没有取值。'
  if (!finished.value) {
    const last = current.value
    const action = last ? '读到 ' + last.value + '，' : ''
    return action + '下一次尝试读取 records[' + next.value.index + ']。'
  }
  if (read.value.length < records.length) {
    return '索引 0 没有被访问。' + (records[0] === 0
      ? '漏掉的是 0，合计碰巧一样。看一看条数。'
      : '少算了第一条的 ' + records[0] + ' 道。')
  }
  return '已读到索引 0。下一个数是 −1，循环在取值之前结束。'
})
</script>

<template>
  <section class="reverse-records" aria-label="倒序读取练习记录">
    <div class="choices">
      <div role="group" aria-label="选择记录">
        <button v-for="([name], i) in examples" :key="name" type="button"
                :aria-pressed="sample === i" @click="select(i, loop)">{{ name }}</button>
      </div>
      <div role="group" aria-label="选择循环">
        <button v-for="([name], i) in loops" :key="name" type="button"
                :aria-pressed="loop === i" @click="select(sample, i)">{{ name }}</button>
      </div>
    </div>
    <div class="track">
      <div class="expression"><span>本次循环</span><code>range({{ run.start }}, {{ run.stop }}, -1)</code></div>
      <div v-if="run.records.length" class="rail">
        <div v-for="(value, i) in run.records" :key="i" class="slot"
             :class="{ active: current?.index === i, seen: read.some(row => row.index === i),
                       missing: finished && !current?.error && i === 0 && loop === 1 }">
          <span>索引 {{ i }}</span>
          <b>{{ value }}</b>
          <small>{{ current?.index === i ? '刚读' : read.some(row => row.index === i) ? '已读' : '未读' }}</small>
        </div>
      </div>
      <div v-else class="empty">records = []</div>
      <div class="numbers">
        <span>已读 <b>{{ read.length }} / {{ run.records.length }}</b> 条</span>
        <span>答对 <b>{{ total }}</b> 道</span>
      </div>
    </div>
    <div class="controls">
      <button type="button" :disabled="!step" @click="step = 0">重来</button>
      <button type="button" :disabled="!step" @click="step--">上一步</button>
      <button type="button" class="primary" :disabled="finished" @click="step++">下一步</button>
    </div>
    <div role="status" aria-atomic="true" :class="{ warn: current?.error || (finished && read.length < run.records.length) }">
      <span class="sr-only">已读 {{ read.length }} 条，答对 {{ total }} 道。</span>{{ message }}
    </div>
  </section>
</template>

<style scoped>
.reverse-records {
  --ink: #10584e; --wash: #e4f4ef; --rust: #913612; --peach: #fff0e4;
  margin: 1.4em 0; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider);
  border-radius: .85em; line-height: 1.5; font-variant-numeric: tabular-nums;
  container-type: inline-size;
}
.dark .reverse-records {
  --ink: #9ce4d6; --wash: #123b36; --rust: #ffbf99; --peach: #502b1a;
}
.choices, .track, .controls, [role="status"] { padding: .85em 1em; }
.choices { display: grid; gap: .55em; }
[role="group"], .controls, .numbers, .expression {
  display: flex; gap: .4em; flex-wrap: wrap; align-items: center; justify-content: space-between;
}
button {
  flex: auto; padding: .4em .55em; min-height: 44px; font: inherit; font-size: .94em;
  color: var(--vp-c-text-1); border-radius: .5em; background: var(--vp-c-bg-soft);
  cursor: pointer; font-weight: 600;
}
button[aria-pressed="true"], .primary { background: var(--ink); color: var(--vp-c-bg); }
button:disabled { cursor: default; color: var(--vp-c-text-2); background: var(--vp-c-default-soft); }
button:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
button:enabled:hover { box-shadow: inset 0 0 0 2px var(--vp-c-brand-2); }
.track { border-block: 1px solid var(--vp-c-divider); }
.expression { color: var(--vp-c-text-2); }
.expression code { font-size: .94em; color: var(--vp-c-text-1); overflow-wrap: anywhere; }
.rail { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .45em; margin: 1em 0; }
.slot { border: 1px dashed var(--vp-c-divider); border-radius: .45em; text-align: center; padding: .5em .1em; }
.slot b { font-size: 1.55em; display: block; }
.slot span, .slot small { font-size: .84em; }
.seen { background: var(--wash); color: var(--ink); border: 1px solid transparent; }
.active { border-color: var(--ink); box-shadow: inset 0 0 0 1px var(--ink); }
.missing { color: var(--rust); border-color: var(--rust); }
.numbers b { color: var(--ink); font-size: 1.15em; }
.empty { text-align: center; padding: 1.5em 0; font-family: var(--vp-font-family-mono); }
[role="status"] { color: var(--ink); background: var(--wash); border-radius: 0 0 .85em .85em; overflow-wrap: anywhere; }
[role="status"].warn { color: var(--rust); background: var(--peach); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@container (max-width: 26em) {
  .choices, .track, .controls, [role="status"] { padding: .75em .6em; }
  .rail { gap: .25em; }
  .slot span, .slot small { font-size: .78em; }
  button { font-size: .88em; }
}
@container (max-width: 15em) {
  /* Keep the next button in place as the total grows from one digit to two. */
  .numbers { display: grid; gap: .15em; }
}
</style>
