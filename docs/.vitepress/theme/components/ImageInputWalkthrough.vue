<script setup>
import { computed, ref } from 'vue'
import recorded from '../data/image-input-examples.json'

const exampleId = ref('I01')
const stageIndex = ref(0)
const selected = ref({ x: 0, y: 0 })
const example = computed(() => recorded.examples.find(item => item.id === exampleId.value))
const current = computed(() => example.value.stages[stageIndex.value])
const stageLabels = { decoded: '解码', oriented: '方向', rgb: '颜色与透明度', cropped: '裁剪', geometry: '缩放与边框' }
const pixel = computed(() => current.value.samples[selected.value.y][selected.value.x])
const pixelText = computed(() => Array.isArray(pixel.value) ? pixel.value.join(', ') : String(pixel.value))
const cells = computed(() => current.value.samples.flatMap((row, y) => row.map((value, x) => ({ x, y, value }))))
const isFinal = computed(() => current.value.stage === 'geometry')
const finalTensor = computed(() => example.value.tensor.values.map(channel => channel[selected.value.y][selected.value.x]))
const inContent = computed(() => {
  const [l, t, r, b] = example.value.valid_output_box
  return selected.value.x >= l && selected.value.x < r && selected.value.y >= t && selected.value.y < b
})
function changeExample() { stageIndex.value = 0; selected.value = { x: 0, y: 0 } }
function changeStage(index) { stageIndex.value = index; selected.value = { x: 0, y: 0 } }
function color(value) {
  if (current.value.mode === 'P') {
    const rgb = current.value.palette_rgb.slice(value * 3, value * 3 + 3)
    const alpha = current.value.transparency === value ? 0 : 1
    return `rgba(${rgb.join(',')},${alpha})`
  }
  const channels = Array.isArray(value) ? value : [value, value, value]
  return `rgba(${channels.slice(0, 3).join(',')},${channels.length === 4 ? channels[3] / 255 : 1})`
}
function label(value) {
  if (!Array.isArray(value)) return String(value)
  const n = value[0] / 10
  if (value.length === 3 && Number.isInteger(n) && n >= 1 && n <= 12 && value[1] === n * 5 && value[2] === 255 - n * 10) return `#${n}`
  return value.length === 4 ? `α${value[3]}` : value[0] === value[1] && value[1] === value[2] ? String(value[0]) : 'RGB'
}
</script>

<template>
  <section class="image-input" aria-label="图像输入逐像素观察器">
    <header>
      <p class="eyebrow">一张小图的处理记录</p>
      <p class="intro">选择路线，再点一个格子，看它在这一步存的数值。</p>
    </header>
    <label for="image-input-case">处理路线</label>
    <select id="image-input-case" v-model="exampleId" @change="changeExample">
      <option v-for="item in recorded.examples" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option>
    </select>
    <ol class="stage-list" aria-label="已记录的处理步骤">
      <li v-for="(stage, index) in example.stages" :key="stage.stage">
        <button type="button" :aria-current="stageIndex === index ? 'step' : undefined" @click="changeStage(index)">
          <span>{{ index + 1 }}</span>{{ stageLabels[stage.stage] }}
        </button>
      </li>
    </ol>
    <div class="stage-caption" aria-live="polite" aria-atomic="true">
      <strong>{{ stageLabels[current.stage] }}</strong>
      <span>宽 {{ current.size[0] }} × 高 {{ current.size[1] }} · {{ current.mode }} · 数组 [{{ current.shape.join(', ') }}]</span>
    </div>
    <div class="inspection">
      <div class="grid-panel">
        <p class="axis-note">x 向右 →　y 向下 ↓　左上格为 (0, 0)</p>
        <div class="grid-scroll" tabindex="0" role="region" aria-label="像素网格，宽图可横向滚动">
          <div class="pixel-grid" :style="{ gridTemplateColumns: `repeat(${current.size[0]}, 42px)` }">
            <button v-for="cell in cells" :key="`${cell.x}-${cell.y}`" type="button" class="pixel"
              :aria-label="`像素 x=${cell.x} y=${cell.y}，值 ${Array.isArray(cell.value) ? cell.value.join(', ') : cell.value}`"
              :aria-pressed="selected.x === cell.x && selected.y === cell.y" @click="selected = { x: cell.x, y: cell.y }">
              <span class="swatch" :style="{ backgroundColor: color(cell.value) }" aria-hidden="true"></span>
              <span class="pixel-label">{{ label(cell.value) }}</span>
            </button>
          </div>
        </div>
        <p class="legend">#1—#12 是正文的追踪编号；α 后面是透明度值。棋盘格只是显示背景。</p>
      </div>
      <div class="pixel-detail" aria-live="polite" aria-atomic="true">
        <p class="coordinate">({{ selected.x }}, {{ selected.y }})</p>
        <p>{{ current.bands.join(' · ') }}</p>
        <p class="channel-values">[{{ pixelText }}]</p>
        <p v-if="current.mode === 'P'" class="detail-note">这里存的是调色板索引；格子颜色另查调色板与透明度。到“颜色与透明度”一步再看真正的三个RGB数值。</p>
        <p v-else-if="current.mode === 'RGBA'" class="detail-note">第四个数是Alpha。全透明的像素也保留前三个颜色数值。</p>
        <template v-if="isFinal">
          <p class="detail-note">{{ inContent ? '位于有效内容框内' : '位于补上的边框内，不是原图内容' }}</p>
          <p>张量通道 {{ example.tensor.channel_order }}</p>
          <p class="tensor-values">[{{ finalTensor.map(value => Number(value.toFixed(6))).join(', ') }}]</p>
          <p class="detail-note">这里为阅读保留六位小数；源记录保存完整float32值。</p>
        </template>
      </div>
    </div>
    <p class="record-note">显示Lab97已保存的CPU处理结果。页面不重新解码图片、不运行模型；数值以记录为准，色块仅帮助定位。</p>
  </section>
</template>

<style scoped>
.image-input { margin: 28px 0; padding: 24px; border: 1px solid var(--vp-c-divider); border-top: 4px solid var(--vp-c-brand-1); background: var(--vp-c-bg-soft); border-radius: 4px 4px 12px 12px; }
.image-input p { margin: 8px 0; }
.eyebrow { font-family: Georgia, 'Noto Serif SC', 'Songti SC', serif; font-size: 21px; font-weight: 600; }
.intro { color: var(--vp-c-text-2); font-size: 14px; }
label { display: block; margin: 18px 0 6px; font-size: 14px; font-weight: 600; }
select { width: 100%; max-width: 100%; border: 1px solid var(--vp-c-divider); padding: 10px; border-radius: 6px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; font-size: 15px; }
.stage-list { list-style: none; padding: 0 !important; margin: 18px 0; display: flex; flex-wrap: wrap; gap: 6px; }
.stage-list li { margin: 0; }
.stage-list button { display: flex; gap: 6px; align-items: center; padding: 7px 10px; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); font-size: 13px; }
.stage-list span { font-variant-numeric: tabular-nums; color: var(--vp-c-text-2); }
.stage-list button[aria-current='step'] { border-color: var(--vp-c-brand-1); box-shadow: inset 0 -2px var(--vp-c-brand-1); font-weight: 600; }
.stage-caption { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px; padding-bottom: 12px; border-bottom: 1px solid var(--vp-c-divider); }
.stage-caption span { font-size: 13px; color: var(--vp-c-text-2); }
.inspection { display: grid; grid-template-columns: minmax(0, 1fr) minmax(140px, .65fr); gap: 22px; margin-top: 16px; align-items: start; }
.grid-panel, .pixel-detail { min-width: 0; }
.axis-note, .legend, .detail-note, .record-note { font-size: 12px; line-height: 1.7; color: var(--vp-c-text-2); }
.grid-scroll { max-width: 100%; overflow-x: auto; padding: 5px; }
.pixel-grid { display: grid; gap: 3px; width: max-content; }
.pixel { position: relative; width: 42px; height: 46px; border: 1px solid var(--vp-c-divider); padding: 0; border-radius: 3px; overflow: hidden; background-color: #fff; background-image: linear-gradient(45deg,#d5d5d5 25%,transparent 25%),linear-gradient(-45deg,#d5d5d5 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#d5d5d5 75%),linear-gradient(-45deg,transparent 75%,#d5d5d5 75%); background-size: 12px 12px; background-position: 0 0,0 6px,6px -6px,-6px 0; }
.pixel[aria-pressed='true'] { outline: 3px solid var(--vp-c-brand-1); outline-offset: 1px; z-index: 1; }
.swatch { position: absolute; inset: 0; }
.pixel-label { position: relative; display: block; margin-top: 23px; width: 100%; font-size: 11px; line-height: 20px; font-family: var(--vp-font-family-mono); color: #17212b; background: #ffffffed; }
.pixel-detail { border-left: 2px solid var(--vp-c-divider); padding-left: 16px; }
.coordinate { font-size: 23px; font-family: var(--vp-font-family-mono); font-weight: 600; }
.channel-values, .tensor-values { font-family: var(--vp-font-family-mono); font-size: 14px; overflow-wrap: anywhere; }
.record-note { border-top: 1px solid var(--vp-c-divider); padding-top: 12px; margin-top: 20px !important; }
button { cursor: pointer; color: var(--vp-c-text-1); }
button:focus-visible, select:focus-visible, .grid-scroll:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
@media (max-width: 640px) { .image-input { padding: 16px 12px; } .inspection { grid-template-columns: minmax(0, 1fr); gap: 14px; } .pixel-detail { padding-left: 12px; } .stage-list button { padding: 8px; } }
</style>
