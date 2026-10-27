<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import recorded from '../data/alignment-examples.json'

const props = defineProps({ mode: { type: String, default: 'scores' } })
const headings = {
  scores: ['01 / 两个方向', '同一配对，换一个竞争集合', '选择一格，分别读它的行概率、列概率和逐对sigmoid值。'],
  relations: ['02 / 标签与候选', '多一句话，分母和目标怎样变', '先比较R01与R02，再比较M01与M02；相同向量不一定有相同的数据ID。'],
  blocks: ['03 / 全局关系', '移动到一个块，标签仍由ID决定', '点选一个块，看它包含哪些图文组合及对完整loss的贡献。'],
}
const entries = computed(() => (recorded.modes[props.mode] ?? []).map(id => recorded.cases[id]))
const caseId = ref(entries.value[0]?.id ?? 'C01')
const current = computed(() => recorded.cases[caseId.value])
const full = computed(() => current.value.full)
const rowIndex = ref(0)
const colIndex = ref(0)
const blockIndex = ref(0)
const metric = ref(props.mode === 'blocks' ? 'logits' : 'row_probability')
const copied = ref('')
let copyGeneration = 0
const metricOptions = computed(() => [
  ['cosine', '余弦'], ['logits', 'Logit'], ['row_probability', '行概率 · 图选文'],
  ['column_probability', '列概率 · 文选图'], ['sigmoid_probability', '逐对Sigmoid'],
  ...(full.value.gradient ? [['gradient', 'Loss对logit的梯度']] : []),
])
const matrix = computed(() => metric.value === 'gradient' ? full.value.gradient.logits : full.value[metric.value])
const metricLabel = computed(() => metricOptions.value.find(item => item[0] === metric.value)?.[1])
const block = computed(() => current.value.blocks[blockIndex.value])
const status = computed(() => pairStatus(rowIndex.value, colIndex.value))
const rowSum = computed(() => full.value.row_probability[rowIndex.value].reduce((a,b) => a+b, 0))
const colSum = computed(() => full.value.column_probability.reduce((sum,row) => sum+row[colIndex.value], 0))
const objectiveNames = { clip_single: 'CLIP · 单正对', clip_mass: 'CLIP · 正集合总概率', clip_mean: 'CLIP · 每正对CE平均', sigmoid: '逐对Sigmoid', retrieval: '仅查看分数，不计算loss' }
const maxMagnitude = computed(() => Math.max(...matrix.value.flat().map(Math.abs), 1e-12))
const number = value => value === null ? '不计算' : Math.abs(value) > 0 && Math.abs(value) < 1e-6 ? value.toExponential(3) : Number(value.toFixed(6)).toString()
const fixed = value => value.toFixed(6)
const vector = values => `[${values.map(number).join(', ')}]`
function pairStatus(r,c) { return full.value.ignored[r][c] ? '忽略' : full.value.positive[r][c] ? '正对' : '负对' }
function resetCase() {
  rowIndex.value = 0; colIndex.value = 0; blockIndex.value = 0; copied.value = ''; copyGeneration++
  if (!metricOptions.value.some(item => item[0] === metric.value)) metric.value = 'row_probability'
}
function selectCell(r,c) { rowIndex.value = r; colIndex.value = c; copied.value = ''; copyGeneration++ }
function selectBlock() { selectCell(block.value.row_range[0],block.value.column_range[0]) }
function inBlock(r,c) { return props.mode === 'blocks' && r >= block.value.row_range[0] && r < block.value.row_range[1] && c >= block.value.column_range[0] && c < block.value.column_range[1] }
function heat(value) {
  const normalized = metric.value.includes('probability') ? value : Math.abs(value)/maxMagnitude.value
  return { '--heat': 0.04 + normalized*0.21, '--tone': value < 0 ? '196, 106, 67' : '47, 151, 121' }
}
function move(event,r,c) {
  const changes = { ArrowRight: [0,1], ArrowLeft: [0,-1], ArrowDown: [1,0], ArrowUp: [-1,0] }
  if (!changes[event.key]) return
  event.preventDefault()
  const [dr,dc] = changes[event.key]
  const nextR = Math.max(0,Math.min(full.value.shape[0]-1,r+dr))
  const nextC = Math.max(0,Math.min(full.value.shape[1]-1,c+dc))
  selectCell(nextR,nextC)
  event.currentTarget.closest('table').querySelector(`[data-row="${nextR}"][data-column="${nextC}"] button`)?.focus()
}
const selectedRecord = computed(() => {
  const f = full.value, r = rowIndex.value, c = colIndex.value
  return { case_id: caseId.value, objective: current.value.parameters.objective,
    image_id: f.image_ids[r], text_id: f.text_ids[c], positive: f.positive[r][c], ignored: f.ignored[r][c],
    cosine: f.cosine[r][c], logit: f.logits[r][c], row_probability: f.row_probability[r][c],
    column_probability: f.column_probability[r][c], sigmoid_probability: f.sigmoid_probability[r][c],
    logit_gradient: f.gradient?.logits[r][c] ?? null }
})
async function copyPair() {
  const generation = ++copyGeneration
  try {
    await navigator.clipboard.writeText(JSON.stringify(selectedRecord.value, null, 2))
    if (generation === copyGeneration) copied.value = '已复制当前配对的完整数值'
  } catch {
    if (generation === copyGeneration) copied.value = '复制未完成；可展开原始数值后手动复制'
  }
}
</script>

<template>
  <figure v-if="mode === 'materials'" class="alignment-materials">
    <div class="material-grid">
      <figure v-for="item in recorded.materials" :key="item.image_id">
        <img :src="withBase(item.src)" :alt="`原创白底${item.translation}输入图`" width="256" height="256" loading="lazy">
        <figcaption><strong>{{ item.translation }}</strong><span>{{ item.caption }}</span></figcaption>
      </figure>
    </div>
    <figcaption class="material-note">六种概念的居中图。每种另有一幅偏左横图，共12幅。后文二维向量由作者指定，不是这些图片经过模型的输出。</figcaption>
  </figure>
  <section v-else class="alignment" :class="mode" :aria-label="headings[mode][1]" :data-mode="mode" :data-case="caseId" :data-metric="metric">
    <header>
      <p class="kicker">{{ headings[mode][0] }}</p>
      <p class="widget-title">{{ headings[mode][1] }}</p>
      <p class="intro">{{ headings[mode][2] }}</p>
    </header>
    <label :for="`alignment-${mode}-case`">实验路线</label>
    <select :id="`alignment-${mode}-case`" v-model="caseId" @change="resetCase">
      <option v-for="item in entries" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option>
    </select>
    <p class="setup"><strong>{{ objectiveNames[current.parameters.objective] }}</strong><br>{{ full.shape[0] }}幅图 × {{ full.shape[1] }}段文字 · 倍率 {{ number(current.parameters.scale) }} · 偏置 {{ number(current.parameters.bias) }}</p>
    <div class="controls">
      <div><label :for="`alignment-${mode}-metric`">矩阵显示</label><select :id="`alignment-${mode}-metric`" v-model="metric"><option v-for="[key,label] in metricOptions" :key="key" :value="key">{{ label }}</option></select></div>
      <div v-if="mode === 'blocks'"><label for="alignment-blocks-block">查看哪个块</label><select id="alignment-blocks-block" v-model.number="blockIndex" @change="selectBlock"><option v-for="(item,i) in current.blocks" :key="i" :value="i">块{{ i }} · {{ item.pairs }}个pair · {{ item.positives }}个正对</option></select></div>
    </div>
    <div class="scroll-area" tabindex="0" role="region" :aria-label="`${headings[mode][1]}矩阵，可横向滚动`">
      <table class="pair-matrix">
        <caption>{{ metricLabel }} · 行是图片，列是文字；格内三位小数</caption>
        <thead><tr><th scope="col">图↓ 文→</th><th v-for="(id,c) in full.text_ids" :key="id" scope="col" :class="{ chosen: c === colIndex }">{{ id }}</th></tr></thead>
        <tbody><tr v-for="(values,r) in matrix" :key="full.image_ids[r]">
          <th scope="row" :class="{ chosen: r === rowIndex }">{{ full.image_ids[r] }}</th>
          <td v-for="(value,c) in values" :key="full.text_ids[c]" :data-row="r" :data-column="c" :class="{ ignored: full.ignored[r][c], 'active-block': inBlock(r,c), selected: r === rowIndex && c === colIndex }" :style="heat(value)">
            <button type="button" :tabindex="r === rowIndex && c === colIndex ? 0 : -1" :aria-pressed="r === rowIndex && c === colIndex" :aria-label="`图片${full.image_ids[r]}，文字${full.text_ids[c]}，${metricLabel}${fixed(value)}，${pairStatus(r,c)}`" @click="selectCell(r,c)" @focus="selectCell(r,c)" @keydown="move($event,r,c)">
              <span class="cell-value">{{ value.toFixed(3) }}</span><span class="pair-tag">{{ pairStatus(r,c) }}</span>
            </button>
          </td>
        </tr></tbody>
      </table>
    </div>
    <p class="legend">点选格子或用方向键移动。{{ metric.includes('probability') ? '深浅按0到1固定刻度。' : '绿色表示非负，暖色表示负值；深浅按本矩阵最大绝对值缩放。' }}{{ mode === 'blocks' ? '虚线框出当前块，实线标出选中配对。' : '正对、负对和忽略由输入关系表定义。' }}</p>
    <div class="detail-panel" aria-live="polite" aria-atomic="true">
      <p class="detail-title">{{ full.image_ids[rowIndex] }} → {{ full.text_ids[colIndex] }} <span class="relation-badge">{{ status }}</span></p>
      <dl class="readings">
        <div><dt>余弦</dt><dd data-value="cosine">{{ fixed(selectedRecord.cosine) }}</dd></div>
        <div><dt>Logit</dt><dd data-value="logit">{{ fixed(selectedRecord.logit) }}</dd></div>
        <div><dt>图选文 · 行概率</dt><dd data-value="row-probability">{{ fixed(selectedRecord.row_probability) }}</dd></div>
        <div><dt>文选图 · 列概率</dt><dd data-value="column-probability">{{ fixed(selectedRecord.column_probability) }}</dd></div>
        <div><dt>逐对Sigmoid</dt><dd data-value="sigmoid-probability">{{ fixed(selectedRecord.sigmoid_probability) }}</dd></div>
        <div><dt>Loss对logit的梯度</dt><dd data-value="logit-gradient">{{ number(selectedRecord.logit_gradient) }}</dd></div>
      </dl>
      <p class="small">所选图的行概率和 {{ fixed(rowSum) }} · 所选文字的列概率和 {{ fixed(colSum) }}</p>
      <p v-if="status === '忽略'" class="notice">这对不进入目标；这一格的行概率、列概率、目标梯度均为0。原始logit与逐对sigmoid仍保存供诊断，不代表它参与了训练。</p>
      <details class="vectors"><summary>查看单位向量与原始范数</summary><p class="numeric">图 {{ vector(full.image_unit[rowIndex]) }} · 原范数 {{ number(full.image_norms[rowIndex]) }}</p><p class="numeric">文 {{ vector(full.text_unit[colIndex]) }} · 原范数 {{ number(full.text_norms[colIndex]) }}</p><template v-if="full.gradient"><p class="numeric">图原向量梯度 {{ vector(full.gradient.image_raw[rowIndex]) }}</p><p class="numeric">文原向量梯度 {{ vector(full.gradient.text_raw[colIndex]) }}</p></template></details>
    </div>
    <div v-if="mode === 'blocks'" class="block-detail">
      <p class="detail-title">块 {{ blockIndex }} / 共{{ current.blocks.length }}块 <span class="small">{{ current.parameters.block_shape.join(' × ') }}分块</span></p>
      <p class="numeric" data-value="block-range">行 [{{ block.row_range.join(', ') }}) · 列 [{{ block.column_range.join(', ') }})</p>
      <p class="small" data-value="block-ids">图 {{ block.image_ids.join('、') }} · 文 {{ block.text_ids.join('、') }}</p>
      <p class="small" data-value="block-counts">{{ block.pairs }}个pair · {{ block.positives }}个正对 · {{ block.ignored }}个忽略</p>
      <p class="numeric" data-value="block-loss">对完整loss的贡献 {{ number(block.loss_contribution) }}</p>
      <p class="small">全部块遍历完成后，每个pair覆盖{{ [...new Set(current.coverage.flat())].join('、') }}次。这里展示完整记录中的一个块，没有启动GPU通信。</p>
    </div>
    <div class="total"><span>完整目标 Loss</span><strong data-value="total-loss">{{ number(full.loss) }}</strong><small v-if="current.parameters.objective === 'sigmoid'">所有有效pair损失求和 / {{ full.shape[0] }}幅图</small><small v-else-if="full.loss !== null">图方向均值与文方向均值，再取平均</small><small v-else>未提供此路线的训练目标或质量指标</small></div>
    <div class="copy-row"><button type="button" class="copy-pair" @click="copyPair">复制当前配对</button><span role="status">{{ copied }}</span></div>
    <details class="raw-record"><summary>当前配对的完整数值</summary><pre>{{ JSON.stringify(selectedRecord, null, 2) }}</pre></details>
    <p class="record-note">来自Lab99 {{ caseId }} 的已保存CPU小向量记录。页面不重新计算模型；这些向量没有图片编码或识别准确率含义。</p>
  </section>
</template>

<style scoped>
.alignment { margin: 30px 0; padding: 22px; min-width: 0; border: 1px solid var(--vp-c-divider); border-top: 4px solid var(--vp-c-brand-1); border-radius: 4px 4px 12px 12px; background: var(--vp-c-bg-soft); }
.alignment p { margin: 8px 0; }
.kicker { font: 12px var(--vp-font-family-mono); color: var(--vp-c-brand-1); letter-spacing: .06em; }
.widget-title { font: 600 22px/1.5 Georgia, 'Noto Serif SC', 'Songti SC', serif; }
.intro, .setup { font-size: 14px; line-height: 1.8; color: var(--vp-c-text-2); }
.setup { border-bottom: 1px solid var(--vp-c-divider); padding: 10px 0 14px; }
label { display: block; font-size: 13px; font-weight: 600; margin: 12px 0 5px; }
select { width: 100%; min-width: 0; min-height: 44px; padding: 10px 8px; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; font-size: 14px; }
.controls { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 0 14px; margin-bottom: 14px; }
button { color: var(--vp-c-text-1); cursor: pointer; }
button:focus-visible, select:focus-visible, summary:focus-visible, .scroll-area:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
.scroll-area { max-width: 100%; min-width: 0; overflow-x: auto; padding: 5px; }
.pair-matrix { display: table; border-collapse: separate; border-spacing: 5px; width: max-content; margin: 0; font: calc(var(--ev-table-unit) * 13)/1.5 var(--vp-font-family-mono); }
.pair-matrix caption { text-align: left; font: calc(var(--ev-table-unit) * 12)/1.7 var(--vp-font-family-base); color: var(--vp-c-text-2); margin-bottom: 8px; }
.pair-matrix tr { background: transparent; border: none; }
.pair-matrix th { font-size: calc(var(--ev-table-unit) * 12); font-weight: 500; background: var(--vp-c-bg); padding: 8px; min-width: 59px; border: 1px solid transparent; }
.pair-matrix td { padding: 0; border: 1px solid transparent; background: rgba(var(--tone),var(--heat)); min-width: 76px; }
.pair-matrix td.ignored { background: var(--vp-c-default-soft); }
.pair-matrix td.active-block { border: 2px dashed var(--vp-c-brand-1); }
.pair-matrix td.selected { outline: 2px solid var(--vp-c-brand-1); outline-offset: 1px; }
.pair-matrix th.chosen { color: var(--vp-c-brand-1); font-weight: 700; }
.pair-matrix button { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; width: 100%; min-height: 58px; padding: 7px 10px; background: transparent; }
.cell-value { font-variant-numeric: tabular-nums; }
.pair-tag { font: calc(var(--ev-table-unit) * 10)/1.5 var(--vp-font-family-base); color: var(--vp-c-text-2); }
.legend, .small, .record-note, .notice { font-size: 12px; line-height: 1.8; color: var(--vp-c-text-2); }
.detail-panel { margin-top: 15px; padding: 15px 16px; border-left: 3px solid var(--vp-c-brand-1); border-radius: 0 6px 6px 0; background: var(--vp-c-bg); }
.detail-title { font-size: 16px; font-weight: 600; }
.relation-badge { margin-left: 8px; border: 1px solid var(--vp-c-divider); padding: 2px 6px; border-radius: 3px; font-size: 11px; font-weight: 400; }
.readings { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 12px 18px; margin: 15px 0; }
.readings dt { font-size: 11px; color: var(--vp-c-text-2); }
.readings dd { margin: 3px 0 0; font: 16px/1.6 var(--vp-font-family-mono); overflow-wrap: anywhere; }
.numeric { font: 12px/1.8 var(--vp-font-family-mono); overflow-wrap: anywhere; }
.notice { padding: 8px 10px; border-left: 3px solid var(--vp-c-warning-1); background: var(--vp-c-warning-soft); }
summary { cursor: pointer; font-size: 12px; min-height: 36px; padding: 8px 0; }
.block-detail { margin: 16px 0; padding: 12px 15px; border: 1px dashed var(--vp-c-brand-1); border-radius: 5px; }
.total { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 15px; margin: 18px 0 12px; }
.total span { font-size: calc(var(--ev-table-unit) * 12); }.total strong { font: 600 22px/1.7 var(--vp-font-family-mono); }.total small { width: 100%; font-size: 12px; color: var(--vp-c-text-2); }
.copy-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; font-size: 12px; }
.copy-pair { min-height: 44px; padding: 8px 12px; border: 1px solid var(--vp-c-divider); border-radius: 5px; background: var(--vp-c-bg); font-size: 12px; }
.raw-record pre { font: 12px/1.7 var(--vp-font-family-mono); white-space: pre-wrap; overflow-wrap: anywhere; margin: 5px 0; padding: 10px; background: var(--vp-c-bg); }
.record-note { margin-top: 16px !important; padding-top: 13px; border-top: 1px solid var(--vp-c-divider); }
.alignment-materials { margin: 28px 0; }.material-grid { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 16px; }.material-grid figure { margin: 0; border: 1px solid var(--vp-c-divider); border-radius: 5px; overflow: hidden; background: var(--vp-c-bg-soft); }.material-grid img { display: block; width: 100%; height: auto; cursor: zoom-in; }.material-grid figcaption { padding: 10px; }.material-grid strong { display: block; font-size: 13px; }.material-grid span { font: calc(var(--ev-table-unit) * 11)/1.8 var(--vp-font-family-mono); display: block; color: var(--vp-c-text-2); }.material-note { margin-top: 10px; color: var(--vp-c-text-2); font-size: 12px; line-height: 1.8; }
@media (max-width: 640px) {
  .alignment { padding: 16px 12px; }.controls { grid-template-columns: minmax(0,1fr); }.detail-panel { padding: 12px 10px; }.readings { gap: 10px 8px; }.readings dd { font-size: 14px; }.material-grid { grid-template-columns: repeat(2,minmax(0,1fr)); gap: 10px; }
}
</style>
