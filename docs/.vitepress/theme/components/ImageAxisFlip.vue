<script setup>
import { computed, ref } from 'vue'
import data from '../data/image-input-examples.json'
import { flipGroups } from '../utils/image-axis.mjs'

const grid = data.examples.find(item => item.id === 'I01').stages[0].samples
const options = [
  ['one', '一张彩色图', 'image=a'],
  ['raw', '当成灰度批次', 'images=a'],
  ['batch', '补上批次轴', 'images=a[None, ...]']
]
const mode = ref('one')
const alpha = ref(false)
const index = ref(0)
const diagram = computed(() => flipGroups(grid, mode.value, alpha.value))
const group = computed(() => diagram.value.groups[index.value])
const raw = computed(() => mode.value === 'raw')
const call = computed(() => options.find(v => v[0] === mode.value)[2])
const names = computed(() => alpha.value ? ['R', 'G', 'B', 'A'] : ['R', 'G', 'B'])
const order = computed(() => raw.value ? names.value.slice().reverse() : names.value)
</script>

<template>
  <section class="axis-lab" aria-label="用十二个像素核对水平翻转">
    <div class="intro">
      <strong>翻转后，数去了哪里？</strong>
      <label><input type="checkbox" v-model="alpha"> 加透明度 A（255）</label>
    </div>
    <div class="choices" role="group" aria-label="选择图像的传入方式">
      <button v-for="[key, name] in options" :key="key" type="button"
        :aria-pressed="mode === key" @click="mode = key">{{ name }}</button>
    </div>
    <div class="input-line">
      <span>{{ call }}</span>
      <span>{{ raw ? 'NHW' : mode === 'batch' ? 'NHWC' : 'HWC' }} [{{ diagram.shape.join(', ') }}]</span>
    </div>
    <div class="workspace">
      <div class="output">
        <div class="pixels" role="group" aria-label="选择翻转后的一个位置">
          <button v-for="(g, i) in diagram.groups" type="button" :key="i"
            :aria-pressed="i === index"
            :aria-label="`第 ${g.y + 1} 行第 ${g.x + 1} 列，来自 ${g.number} 号，结果 ${g.values.join('、')}`"
            @click="index = i">
            <span class="sample" :style="{ background: 'rgb(' + g.channels.slice(0, 3).join(',') + ')' }"></span>
            <span>#{{ g.number }}</span>
          </button>
        </div>
        <p class="key">点格子查结果。色条和编号标记原图中的来源。</p>
      </div>
      <div class="readout" aria-live="polite" aria-atomic="true">
        <p class="where">第 {{ group.y + 1 }} 行 · 第 {{ group.x + 1 }} 列</p>
        <div class="verdict">取自原图 <b>#{{ group.number }}</b></div>
        <p class="source-values">[{{ group.channels.join(', ') }}]</p>
        <div class="numbers" :style="{ '--count': names.length }">
          <span v-for="(n, i) in group.values" :key="i">
            <small>{{ order[i] }}</small><b>{{ n }}</b>
          </span>
        </div>
        <p v-if="raw">程序读到 {{ diagram.count }} 张灰度图，每张宽 {{ diagram.width }}、高 4。上面是一行翻转后的灰度值。字母标出原来的通道。</p>
        <p v-else>程序读到一张宽 4、高 3 的彩色图。第 {{ group.from + 1 }} 列移到第 {{ group.x + 1 }} 列，同一个像素内的数顺序不变。</p>
      </div>
    </div>
    <p class="note">{{ raw ? (alpha ? '这次没有形状警告。最后一维是 4，翻转方向依然有误。' : '这次触发了形状警告。试着加上透明度通道，再看最后一维。') : '试着切换传入方式，观察同一位置的来源编号和数字顺序。' }}</p>
  </section>
</template>

<style scoped>
.axis-lab {
  --ink: var(--vp-c-brand-1);
  margin: 1.6em 0;
  scroll-margin-top: 132px;
  border: 1px solid var(--vp-c-divider);
  border-radius: 10px;
  background: var(--vp-c-bg);
  overflow-wrap: anywhere;
  container-type: inline-size;
}
.axis-lab p { margin: 0; font-size: 0.92em; line-height: 1.65; }
.intro, .choices, .input-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; }
.intro { padding: 18px 18px 6px; justify-content: space-between; }
.intro strong { font-family: Georgia, 'Songti SC', SimSun, serif; font-size: 1.1em; }
.intro label { display: flex; gap: 8px; align-items: center; cursor: pointer; min-height: 44px; font-size: 0.9em; }
.intro input { flex: none; width: 18px; height: 18px; accent-color: var(--ink); }
.choices { margin: 4px 18px 12px; gap: 5px; }
.axis-lab button { cursor: pointer; color: var(--vp-c-text-1); font: inherit; }
.axis-lab :is(input, button) { scroll-margin-block: 120px 56px; }
.choices button {
  flex: 1 1 7.5em; min-height: 44px; padding: 6px;
  border-radius: 6px; background: var(--vp-c-bg-soft); font-size: 0.94em;
}
.choices button[aria-pressed="true"] { background: var(--vp-c-brand-3); color: var(--vp-c-white); font-weight: 600; }
.input-line { padding: 10px 18px; color: var(--ink); background: var(--vp-c-brand-soft); justify-content: space-between; font: 0.9em/1.5 var(--vp-font-family-mono); }
.workspace { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.04fr); gap: 22px; padding: 20px 18px; }
.pixels { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 5px; }
.pixels button {
  min-height: 48px; border: 1px solid var(--vp-c-divider); border-radius: 5px;
  background: var(--vp-c-bg); display: grid; gap: 2px; padding: 5px;
  align-content: center; font: 600 0.88em/1.45 var(--vp-font-family-mono);
}
.pixels button[aria-pressed="true"] { color: var(--ink); background: var(--vp-c-brand-soft); box-shadow: inset 0 0 0 2px currentColor; }
.sample { height: 11px; border-radius: 2px; }
.axis-lab button:hover { border-color: var(--ink); }
.axis-lab :is(input, button):focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
.axis-lab .key, .axis-lab .where { color: var(--vp-c-text-2); font-size: 0.84em; }
.axis-lab .key { margin-top: 10px; }
.verdict { margin-top: 4px; font-weight: 600; }
.verdict b { color: var(--ink); font-family: var(--vp-font-family-mono); }
.axis-lab .source-values { font-family: var(--vp-font-family-mono); font-size: 0.88em; }
.numbers { margin: 12px 0; display: grid; grid-template-columns: repeat(var(--count), 1fr); gap: 4px; }
.numbers span { display: grid; text-align: center; background: var(--vp-c-bg-soft); padding: 6px 0; border-radius: 4px; font: 1em/1.45 var(--vp-font-family-mono); }
.numbers small { color: var(--vp-c-text-2); }
.axis-lab .note { padding: 12px 18px; border-top: 1px solid var(--vp-c-divider); }
@container (max-width: 540px) {
  .workspace { grid-template-columns: 1fr; gap: 12px; }
  .intro, .workspace, .input-line, .axis-lab .note { padding-inline: 12px; }
  .choices { margin-inline: 12px; }
  .pixels button { padding-inline: 3px; }
}
</style>
