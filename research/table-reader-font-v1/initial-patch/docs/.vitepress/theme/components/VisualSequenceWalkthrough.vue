<script setup>
import { computed, ref } from 'vue'
import recorded from '../data/visual-sequence-examples.json'

const props = defineProps({ mode: { type: String, default: 'patch' } })
const labels = {
  patch: ['从一块像素到四个数', '选一块，核对源像素、展开顺序和共享投影。'],
  position: ['一张位置表，换一种网格', '选择目标位置，看旧网格坐标与保存的插值结果。'],
  attention: ['一行注意力到底看了谁', '切换层、头与query，观察概率、掩码和最后的表示。'],
}
const entries = computed(() => recorded[props.mode])
const caseId = ref(entries.value[0].id)
const current = computed(() => entries.value.find(item => item.id === caseId.value))
const imageIndex = ref(0)
const patchIndex = ref(0)
const targetIndex = ref(0)
const dimension = ref(0)
const layerIndex = ref(0)
const headIndex = ref(0)
const queryIndex = ref(0)
const keyIndex = ref(0)
const img = computed(() => current.value.images?.[imageIndex.value])
const selectedPatch = computed(() => img.value.patch_boxes[patchIndex.value])
const targetCells = computed(() => current.value.grid.flatMap((row, r) => row.map((value, c) => ({ r, c, value }))))
const target = computed(() => targetCells.value[targetIndex.value])
const oldGrid = recorded.position[0].grid
const oldCoordinates = computed(() => {
  const [h, w] = current.value.grid_size
  return [h === 1 ? 0.5 : target.value.r / (h - 1), w === 1 ? 1 : target.value.c * 2 / (w - 1)]
})
const head = computed(() => img.value.layers[layerIndex.value][headIndex.value])
const row = computed(() => head.value.probabilities[queryIndex.value])
const rowSum = computed(() => row.value.reduce((a, b) => a + b, 0))
const allowedCount = computed(() => head.value.allowed[queryIndex.value].filter(Boolean).length)
const positions = computed(() => img.value.sequence_patch_indices.map((patch, index) => ({ index, patch })))
const selectedKeyPatch = computed(() => img.value.sequence_patch_indices[keyIndex.value])
const vector = value => `[${value.map(number).join(', ')}]`
function number(value) { return Number(value.toFixed(6)).toString() }
function resetImage() { patchIndex.value = 0; queryIndex.value = 0; keyIndex.value = 0 }
function resetCase() { imageIndex.value = 0; targetIndex.value = 0; layerIndex.value = 0; headIndex.value = 0; resetImage() }
function patchPixels(index) {
  const [left, top, right, bottom] = img.value.patch_boxes[index]
  const result = []
  for (let y = top; y < bottom; y++) for (let x = left; x < right; x++) {
    const source = img.value.canvas_to_source_yx[y][x]
    result.push(source === null ? '补' : source[0] * img.value.source_size[1] + source[1] + 1)
  }
  return result
}
function positionLabel(index) {
  const patch = img.value.sequence_patch_indices[index]
  return `s${index} · ${patch === null ? 'CLS' : `原块${patch}`}`
}
function heat(value) { return { '--intensity': 0.04 + Math.min(1, Math.abs(value)) * 0.7 } }
</script>

<template>
  <section class="visual-sequence" :class="mode" :aria-label="labels[mode][0]" :data-mode="mode" :data-case="caseId">
    <header>
      <p class="kicker">{{ mode === 'patch' ? '01 / 局部计算' : mode === 'position' ? '02 / 空间位置' : '03 / 信息交换' }}</p>
      <p class="widget-title">{{ labels[mode][0] }}</p>
      <p class="intro">{{ labels[mode][1] }}</p>
    </header>
    <label :for="`vs-${mode}-case`">实验路线</label>
    <select :id="`vs-${mode}-case`" v-model="caseId" @change="resetCase">
      <option v-for="item in entries" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option>
    </select>
    <template v-if="img && current.images.length > 1">
      <label :for="`vs-${mode}-image`">批中的图片</label>
      <select :id="`vs-${mode}-image`" v-model.number="imageIndex" @change="resetImage">
        <option v-for="(item, index) in current.images" :key="index" :value="index">图片 {{ index + 1 }} · 高{{ item.source_size[0] }} × 宽{{ item.source_size[1] }}</option>
      </select>
    </template>

    <template v-if="mode === 'patch'">
      <p class="shape-note">原图 {{ img.source_size.join(' × ') }} → 画布 {{ img.canvas_size.join(' × ') }} → 块网格 {{ img.grid_size.join(' × ') }}（均为高 × 宽）</p>
      <div class="scroll-area" tabindex="0" role="region" aria-label="图像块网格，可横向滚动">
        <div class="patch-grid" :style="{ gridTemplateColumns: `repeat(${img.grid_size[1]}, minmax(72px, 1fr))` }">
          <button v-for="(box, index) in img.patch_boxes" :key="index" type="button" class="patch-choice"
            :class="{ padded: img.coverage[index] < 1, empty: !img.patch_valid[index] }"
            :aria-label="`块${index}，真实像素覆盖${img.coverage[index] * 100}%`" :aria-pressed="patchIndex === index" @click="patchIndex = index">
            <span class="block-number">块 {{ index }}</span>
            <span class="small-pixels"><span v-for="(pixel, k) in patchPixels(index)" :key="k" :class="{ fill: pixel === '补' }">{{ pixel }}</span></span>
          </button>
        </div>
      </div>
      <p class="legend">格内数字是源像素编号；“补”表示画布补值。虚线边框表示含补边。</p>
      <div class="detail-panel" aria-live="polite" aria-atomic="true">
        <p class="detail-title">块 {{ patchIndex }} · 真实像素覆盖 {{ img.coverage[patchIndex] * 100 }}%</p>
        <p class="small">画布区间 [左,上,右,下) = {{ vector(selectedPatch) }}；{{ img.patch_valid[patchIndex] ? '有效块' : '全补边块' }}</p>
        <p class="step-label">按块内行、列、RGB展开</p>
        <p class="numeric" data-value="patch">{{ vector(img.patches[patchIndex]) }}</p>
        <p class="step-label">共享投影 + 偏置 → 四维向量</p>
        <p class="numeric result" data-value="projection">{{ vector(img.projection[patchIndex]) }}</p>
      </div>
      <p v-if="img.discarded_source_boxes_xyxy.length" class="notice">此路线丢弃源坐标条带：{{ img.discarded_source_boxes_xyxy.map(vector).join('、') }}。图中只显示留下的画布。</p>
    </template>

    <template v-else-if="mode === 'position'">
      <label for="vs-position-dimension">网格内显示哪一维</label>
      <select id="vs-position-dimension" v-model.number="dimension">
        <option v-for="d in 4" :key="d" :value="d - 1">第 {{ d - 1 }} 维</option>
      </select>
      <p class="shape-note">旧表 2 × 3 → 新表 {{ current.grid_size.join(' × ') }}；CLS位置单独保留</p>
      <div class="position-pair">
        <div>
          <p class="step-label">旧表 · 第 {{ dimension }} 维</p>
          <div class="old-grid">
            <template v-for="(r, y) in oldGrid" :key="y">
              <span v-for="(cell, x) in r" :key="x" class="old-cell"><small>({{ y }},{{ x }})</small>{{ number(cell[dimension]) }}</span>
            </template>
          </div>
        </div>
        <div class="target-panel">
          <p class="step-label">新表 · 点选一个位置</p>
          <div class="scroll-area" tabindex="0" role="region" aria-label="目标位置网格，可横向滚动">
            <div class="target-grid" :style="{ gridTemplateColumns: `repeat(${current.grid_size[1]}, 55px)` }">
              <button v-for="(cell, i) in targetCells" :key="i" type="button" class="target-cell"
                :aria-label="`目标位置(${cell.r},${cell.c})，第${dimension}维值${number(cell.value[dimension])}`"
                :aria-pressed="targetIndex === i" @click="targetIndex = i">
                <small>({{ cell.r }},{{ cell.c }})</small>{{ number(cell.value[dimension]) }}
              </button>
            </div>
          </div>
        </div>
      </div>
      <div class="detail-panel" aria-live="polite" aria-atomic="true">
        <p class="detail-title">新位置 ({{ target.r }},{{ target.c }}) → 旧坐标 ({{ oldCoordinates.map(number).join(', ') }})</p>
        <p class="numeric result" data-value="position">{{ vector(target.value) }}</p>
        <p class="small">CLS位置不参与二维插值：{{ vector(current.cls) }}</p>
      </div>
      <p class="legend">本例采用端点对齐双线性；新轴仅有一项时取旧轴中心。这里显示已保存的数值。</p>
    </template>

    <template v-else-if="mode === 'attention'">
      <div class="controls">
        <div><label for="vs-attention-layer">编码器层</label><select id="vs-attention-layer" v-model.number="layerIndex"><option v-for="(_, i) in img.layers" :key="i" :value="i">第 {{ i + 1 }} 层</option></select></div>
        <div><label for="vs-attention-head">注意力头</label><select id="vs-attention-head" v-model.number="headIndex"><option v-for="(_, i) in img.layers[layerIndex]" :key="i" :value="i">头 {{ i }}</option></select></div>
        <div><label for="vs-attention-query">query行</label><select id="vs-attention-query" v-model.number="queryIndex"><option v-for="item in positions" :key="item.index" :value="item.index">{{ positionLabel(item.index) }}</option></select></div>
        <div><label for="vs-attention-key">key列</label><select id="vs-attention-key" v-model.number="keyIndex"><option v-for="item in positions" :key="item.index" :value="item.index">{{ positionLabel(item.index) }}</option></select></div>
      </div>
      <p class="notice" v-if="caseId === 'E08'">错误对照：全补边块也被当作key。与E07比较同一行。</p>
      <p class="notice" v-if="caseId === 'E13'">错误对照：给CLS加因果mask，它只能看到自己。</p>
      <p class="shape-note">一张图 · {{ img.layers[layerIndex].length }}头 · 每头 {{ positions.length }} × {{ positions.length }}；行=query，列=key</p>
      <div class="scroll-area matrix-scroll" tabindex="0" role="region" aria-label="注意力概率矩阵，可横向滚动">
        <table class="attention-table">
          <caption>第{{ layerIndex + 1 }}层、头{{ headIndex }}；矩阵显示三位小数，选中项在下方显示六位</caption>
          <thead><tr><th scope="col">Q↓ K→</th><th v-for="item in positions" :key="item.index" scope="col" :class="{ chosen: item.index === keyIndex }">s{{ item.index }}</th></tr></thead>
          <tbody><tr v-for="(values, q) in head.probabilities" :key="q" :class="{ 'query-row': q === queryIndex }">
            <th scope="row">s{{ q }}</th>
            <td v-for="(value, k) in values" :key="k" :style="heat(value)" :class="{ masked: !head.allowed[q][k], selected: q === queryIndex && k === keyIndex }" :data-query="q" :data-key="k">{{ head.allowed[q][k] ? value.toFixed(3) : '×' }}</td>
          </tr></tbody>
        </table>
      </div>
      <p class="legend">颜色随概率从浅到深，不作逐行拉伸；× 表示被mask排除（概率为0）。序列位置与原块对应见选择框。</p>
      <div class="detail-panel" aria-live="polite" aria-atomic="true">
        <p class="detail-title">{{ positionLabel(queryIndex) }} → {{ positionLabel(keyIndex) }}</p>
        <p class="numeric result" data-value="probability">概率 {{ row[keyIndex].toFixed(6) }}</p>
        <p class="small">本行允许 {{ allowedCount }} 个key · 概率和 {{ rowSum.toFixed(6) }} · 当前key{{ head.allowed[queryIndex][keyIndex] ? '允许参与' : '被排除' }}</p>
        <p class="small" v-if="selectedKeyPatch !== null">key内容源块覆盖 {{ img.coverage[selectedKeyPatch] * 100 }}% · {{ img.sequence_valid[keyIndex] ? '含真实像素' : '全补边' }}</p>
        <p class="step-label">当前query的内容 + 位置 → 编码器输入</p>
        <p class="numeric">{{ vector(img.content[queryIndex]) }} + {{ vector(img.positions[queryIndex]) }}</p>
        <p class="numeric" data-value="sequence">= {{ vector(img.sequence[queryIndex]) }}</p>
        <p class="step-label">同一位置经过两层与最终LN</p>
        <p class="numeric" data-value="encoded">{{ vector(img.encoded[queryIndex]) }}</p>
        <p class="step-label">整图CLS分类头输出（三项没有类别含义）</p>
        <p class="numeric" data-value="logits">{{ vector(img.logits) }}</p>
      </div>
    </template>
    <p class="record-note">显示Lab98 <code>{{ caseId }}</code> 已保存的CPU记录；权重是未训练的演算参数。页面切换记录，不重新运行模型。</p>
  </section>
</template>

<style scoped>
.visual-sequence { margin: 28px 0; padding: 22px; border: 1px solid var(--vp-c-divider); border-top: 4px solid var(--vp-c-brand-1); border-radius: 4px 4px 12px 12px; background: var(--vp-c-bg-soft); min-width: 0; }
.visual-sequence p { margin: 8px 0; }
.kicker { font: 12px var(--vp-font-family-mono); color: var(--vp-c-brand-1); letter-spacing: .05em; }
.widget-title { font: 600 22px/1.5 Georgia, 'Noto Serif SC', 'Songti SC', serif; }
.intro, .shape-note { font-size: 14px; color: var(--vp-c-text-2); }
.shape-note { padding: 12px 0; }
label { display: block; font-size: 13px; font-weight: 600; margin: 12px 0 5px; }
select { display: block; width: 100%; min-width: 0; padding: 10px 8px; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; font-size: 14px; }
button { color: var(--vp-c-text-1); cursor: pointer; }
button:focus-visible, select:focus-visible, .scroll-area:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
.scroll-area { max-width: 100%; min-width: 0; overflow-x: auto; padding: 5px; }
.patch-grid { display: grid; gap: 7px; min-width: max-content; }
.patch-choice { border: 1px solid var(--vp-c-divider); border-radius: 4px; background: var(--vp-c-bg); padding: 7px; }
.patch-choice.padded { border-style: dashed; }
.patch-choice.empty { background: var(--vp-c-default-soft); }
[aria-pressed='true'] { outline: 2px solid var(--vp-c-brand-1); outline-offset: 1px; }
.block-number { display: block; font-size: 12px; margin-bottom: 4px; color: var(--vp-c-text-2); }
.small-pixels { display: grid; grid-template-columns: 1fr 1fr; gap: 2px; font: 13px/1.8 var(--vp-font-family-mono); }
.small-pixels span { background: var(--vp-c-brand-soft); border-radius: 2px; }
.small-pixels .fill { background: var(--vp-c-default-soft); color: var(--vp-c-text-2); font-size: 11px; }
.detail-panel { margin-top: 16px; padding: 14px 16px; background: var(--vp-c-bg); border-left: 3px solid var(--vp-c-brand-1); border-radius: 0 6px 6px 0; }
.detail-title { font-weight: 600; font-size: 15px; }
.step-label { font-size: 12px; color: var(--vp-c-text-2); margin-top: 14px !important; }
.numeric { font: 13px/1.8 var(--vp-font-family-mono); overflow-wrap: anywhere; }
.result { font-size: 16px; font-weight: 600; }
.legend, .small, .record-note, .notice { font-size: 12px; line-height: 1.7; color: var(--vp-c-text-2); }
.notice { border-left: 3px solid var(--vp-c-warning-1); padding: 8px 10px; background: var(--vp-c-warning-soft); }
.record-note { border-top: 1px solid var(--vp-c-divider); padding-top: 13px; margin-top: 18px !important; }
.position-pair { display: grid; grid-template-columns: minmax(120px, .55fr) minmax(0, 1fr); gap: 20px; }
.old-grid, .target-grid { display: grid; gap: 4px; }
.old-grid { grid-template-columns: repeat(3, minmax(32px, 1fr)); }
.target-grid { width: max-content; }
.old-cell, .target-cell { display: flex; flex-direction: column; text-align: center; padding: 6px 2px; font: 14px/1.8 var(--vp-font-family-mono); border: 1px solid var(--vp-c-divider); border-radius: 3px; background: var(--vp-c-bg); }
.old-cell small, .target-cell small { font-size: 10px; color: var(--vp-c-text-2); }
.controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; }
.attention-table { display: table; width: max-content; margin: 0; border-collapse: separate; border-spacing: 2px; font: calc(var(--ev-table-unit) * 11)/1.5 var(--vp-font-family-mono); }
.attention-table caption { text-align: left; font: calc(var(--ev-table-unit) * 12)/1.7 var(--vp-font-family-base); color: var(--vp-c-text-2); margin-bottom: 8px; }
.attention-table th, .attention-table td { min-width: 43px; padding: 6px 3px; text-align: center; border: 1px solid transparent; }
.attention-table th { background: var(--vp-c-bg); font-weight: 500; }
.attention-table tr { background: transparent; }
.attention-table td { background: rgba(47, 151, 121, var(--intensity)); }
.attention-table td.masked { background: var(--vp-c-default-soft); color: var(--vp-c-text-2); }
.attention-table .query-row td { border-bottom-color: var(--vp-c-brand-1); }
.attention-table td.selected, .attention-table th.chosen { outline: 2px solid var(--vp-c-brand-1); outline-offset: -1px; }
@media (max-width: 640px) {
  .visual-sequence { padding: 16px 12px; }
  .position-pair { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .old-grid { max-width: 210px; }
  .detail-panel { padding: 12px 10px; }
  .controls { gap: 0 8px; }
}
</style>
