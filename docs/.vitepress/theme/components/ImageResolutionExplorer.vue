<script setup>
import { computed, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import saved from '../data/resolution-examples.json'

const props = defineProps({ mode: { type: String, default: 'detail' } })
const uid = useId()
const headings = {
  detail: ['01 / 看像素', '同一处小字，不同处理路线'],
  geometry: ['02 / 数位置', '先看实际尺寸，再数视觉位置'],
  mapping: ['03 / 找回原件', '一块局部图属于哪一页、哪一格'],
  positions: ['04 / 三轴位置', '序列索引没有被空间ID替代'],
  images: ['05 / 图像归属', '图片顺序沿整段对话保存'],
  ambiguity: ['06 / 证据是否足够', '同一张裁剪可以来自不同原图'],
  labels: ['07 / 监督位置', '有效输入不一定是预测目标'],
}
const mode = computed(() => headings[props.mode] ? props.mode : 'detail')
const entries = computed(() => (saved.modes[mode.value] || []).map(key => saved.cases[key]))
const caseId = ref(entries.value[0]?.id || '')
const current = computed(() => saved.cases[caseId.value])
const card = ref('card-a'), route = ref('original'), zoom = ref(6)
const mappingTab = ref('coordinates'), mapId = ref('R01'), claimId = ref('C01')
const mapCurrent = computed(() => saved.cases[mappingTab.value === 'coordinates' ? mapId.value : claimId.value])
const mapPage = computed(() => mappingTab.value === 'coordinates' ? mapCurrent.value.input.page_id : mapCurrent.value.result.actual_region.page_id)
const mapBox = computed(() => mappingTab.value === 'coordinates' ? mapCurrent.value.result.source_box_xyxy : mapCurrent.value.result.actual_region.text_bbox)
const parent = ref(saved.ambiguity.parents[0]), questionId = ref('U01')
const question = computed(() => saved.ambiguity.questions.find(q => q.id === questionId.value))
const policy = ref('last_assistant'), position = ref(mode.value === 'labels' ? current.value.result.assistant_spans.at(-1).start : 2)
const tile = ref(0), copied = ref('')
let copyEpoch = 0
const image = key => saved.images[key]
const imageUrl = key => withBase(image(key).url)
const mainImage = computed(() => route.value === 'original' ? card.value : `${card.value}-${route.value}`)
const cropImage = computed(() => `${card.value}-${route.value}-detail`)
const selectedRoute = computed(() => saved.detail.routes.find(r => r.id === route.value))
const isTiles = computed(() => current.value?.kind === 'internvl_geometry')
const geometricGrid = computed(() => {
  const result = current.value?.result
  if (!result || result.status === 'rejected') return [0, 0]
  return isTiles.value ? result.grid : [result.width / 28, result.height / 28]
})
const gridCells = computed(() => Array.from({ length: geometricGrid.value[0] * geometricGrid.value[1] }, (_, i) => ({
  i, x: i % geometricGrid.value[0], y: Math.floor(i / geometricGrid.value[0]),
})))
const imageMapping = computed(() => current.value?.result.image_mapping || current.value?.result.mapping || [])
const imageOrder = computed(() => current.value?.result.image_order || current.value?.result.image_ids || current.value?.input.images || [])
const tokenIds = computed(() => mode.value === 'positions' ? current.value.input.input_ids : current.value?.result.input_ids || [])
const selectedLabel = computed(() => current.value?.labels?.[policy.value]?.[position.value])
const targets = computed(() => current.value?.labels?.[policy.value]?.flatMap((v, i) => v === -100 ? [] : [i]) || [])
const windowRows = computed(() => {
  const start = Math.max(0, Math.min(tokenIds.value.length - 7, position.value - 3))
  return Array.from({ length: Math.min(7, tokenIds.value.length) }, (_, i) => start + i)
})
function tokenName(i) {
  const value = tokenIds.value[i]
  if (mode.value === 'positions' && !current.value.input.attention_mask[i]) return 'padding'
  return ({ 151652: '图像开始', 151653: '图像结束', 151655: '视觉位置', 151644: '轮次开始', 151645: '轮次结束', 151643: 'padding' })[value] || '文字条件 / 答案'
}
function labelRole(i) {
  const spans = current.value.result.assistant_spans
  const span = spans.find(s => s.start <= i && i < s.end_exclusive)
  if (span) return span === spans.at(-1) ? '最后助手目标段' : '历史助手目标段'
  return tokenName(i)
}
function resetCase() {
  tile.value = 0
  position.value = mode.value === 'labels' ? current.value.result.assistant_spans.at(-1).start : 2
}
function nextTarget(direction) {
  position.value = direction > 0 ? targets.value.find(i => i > position.value) ?? targets.value[0]
    : targets.value.findLast(i => i < position.value) ?? targets.value.at(-1)
}
const snapshot = computed(() => {
  if (mode.value === 'detail') return { mode: mode.value, card: card.value, route: route.value, display_zoom: zoom.value, image: image(mainImage.value), crop: image(cropImage.value), route_record: selectedRoute.value }
  if (mode.value === 'mapping') return { mode: mode.value, ...mapCurrent.value }
  if (mode.value === 'ambiguity') return { mode: mode.value, possible_parent: image(parent.value), observed: image(saved.ambiguity.observed), question: question.value }
  return { mode: mode.value, ...current.value, ...(mode.value === 'labels' ? { selected_policy: policy.value, selected_position: position.value } : {}) }
})
const stateId = computed(() => mode.value === 'detail' ? `${card.value}:${route.value}` : mode.value === 'mapping' ? mapCurrent.value.id : mode.value === 'ambiguity' ? `${parent.value}:${questionId.value}` : caseId.value)
watch([caseId, card, route, zoom, mappingTab, mapId, claimId, parent, questionId, policy, position], () => { copied.value = ''; copyEpoch++ })
async function copy() {
  const epoch = ++copyEpoch
  try { await navigator.clipboard.writeText(JSON.stringify(snapshot.value, null, 2)); if (epoch === copyEpoch) copied.value = '已复制当前完整记录' }
  catch { if (epoch === copyEpoch) copied.value = '复制未完成；可展开原始记录手动复制' }
}
</script>

<template>
  <section class="resolution-lab" :data-mode="mode" :data-case="stateId" :aria-label="headings[mode][1]">
    <header><p class="kicker">{{ headings[mode][0] }}</p><p class="widget-title">{{ headings[mode][1] }}</p></header>

    <template v-if="mode === 'detail'">
      <div class="controls"><label :for="`card-${uid}`">原图卡<select :id="`card-${uid}`" v-model="card"><option value="card-a">A1 · 横图</option><option value="card-b">B2 · 竖图</option></select></label><label :for="`route-${uid}`">处理路线<select :id="`route-${uid}`" v-model="route"><option v-for="item in saved.detail.routes" :key="item.id" :value="item.id">{{ item.label }}</option></select></label></div>
      <figure class="whole-image"><img :src="imageUrl(mainImage)" :alt="`${card}的${selectedRoute.label}实际图像`" :data-native-size="`${image(mainImage).width}x${image(mainImage).height}`"><figcaption>实际图像 {{ image(mainImage).width }}×{{ image(mainImage).height }} · {{ selectedRoute.visual_tokens }}个视觉位置{{ route === 'local-tile' ? '（仅此局部图；整张原图三视图合计768）' : '' }}</figcaption></figure>
      <div class="controls"><label :for="`zoom-${uid}`">小字显示倍数<select :id="`zoom-${uid}`" v-model.number="zoom"><option :value="1">1倍：原生像素</option><option :value="6">6倍：看像素块</option><option :value="12">12倍：进一步放大显示</option></select></label></div>
      <div class="scroll crop-stage" tabindex="0" role="region" aria-label="实际小字窗口，可横向滚动"><img class="pixel-crop" :src="imageUrl(cropImage)" :alt="`${selectedRoute.label}的小字像素窗口`" :style="{ width: `${image(cropImage).width * zoom}px`, height: `${image(cropImage).height * zoom}px` }"></div>
      <p class="result" data-value="crop-size">原生窗口 {{ image(cropImage).width }}×{{ image(cropImage).height }} · 当前只放大显示{{ zoom }}倍</p><p class="hint">位置数按固定patch14 / 空间合并2计算。显示放大不会重新生成细节；这里没有OCR模型回答。</p>
    </template>

    <template v-else-if="['geometry', 'positions', 'images', 'labels'].includes(mode)">
      <label :for="`case-${uid}`">切换算例<select :id="`case-${uid}`" v-model="caseId" @change="resetCase"><option v-for="item in entries" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option></select></label>
      <template v-if="mode === 'geometry'">
        <p class="hint">原始高×宽 {{ current.input.height }}×{{ current.input.width }} · {{ isTiles ? `局部块上限${current.input.max_tiles}` : `像素预算${current.input.min_pixels}–${current.input.max_pixels}` }}</p>
        <div v-if="current.result.status === 'rejected'" class="detail failure" role="status"><b>本条件被入口拒绝</b><p data-value="geometry-rejection">{{ current.result.code }}</p><p>实际取整高×宽 {{ current.result.detail.height }}×{{ current.result.detail.width }}，面积{{ current.result.detail.actual_pixels }}，超过请求上限{{ current.result.detail.max_pixels }}。</p></div>
        <template v-else>
          <div class="metrics"><div><span>实际高×宽</span><strong data-value="actual-size">{{ isTiles ? `${current.result.canvas[1]}×${current.result.canvas[0]}` : `${current.result.height}×${current.result.width}` }}</strong></div><div><span>合并视觉位置</span><strong data-value="visual-count">{{ current.result.visual_tokens }}</strong></div></div>
          <svg class="grid-diagram" viewBox="0 0 420 180" role="img" :aria-label="`${geometricGrid[0]}列${geometricGrid[1]}行${isTiles ? '局部视图' : '合并视觉位置'}示意`"><rect v-for="cell in gridCells" :key="cell.i" :x="10 + cell.x * 400 / geometricGrid[0]" :y="10 + cell.y * 160 / geometricGrid[1]" :width="400 / geometricGrid[0] - 1" :height="160 / geometricGrid[1] - 1" :class="{ chosen: isTiles && tile === cell.i }" /></svg>
          <p class="hint">{{ isTiles ? '图中每格是一个局部视图；每视图另外包含256个视觉位置。' : '图中每格是一个合并后的视觉位置；不是一个原始像素。' }}</p>
          <template v-if="isTiles"><div class="button-row" role="group" aria-label="选择分块视图"><button v-for="i in current.result.views" :key="i" type="button" :aria-pressed="tile === i - 1" @click="tile = i - 1">{{ i - 1 === current.result.thumbnail_index ? `全局图 ${i - 1}` : `局部图 ${i - 1}` }}</button></div><p class="detail" data-value="tile-box">{{ tile === current.result.thumbnail_index ? '全局缩略图：直接从原图缩放，没有局部画布偏移。' : `画布中的半开裁剪框 [${current.result.local_boxes[tile].join(', ')}]` }}</p><p>局部{{ current.result.local_views }}个 + 全局{{ current.result.thumbnail_index === null ? 0 : 1 }}个 = {{ current.result.views }}视图</p></template>
          <p v-else class="result" data-value="grid-thw">grid_thw = [{{ current.result.grid_thw.join(', ') }}]（合并前）· 图像边界另外{{ current.result.boundary_tokens }}个</p>
        </template>
      </template>

      <template v-else-if="mode === 'positions'">
        <div class="button-row" role="group" aria-label="选择序列位置"><button v-for="(token, i) in tokenIds" :key="i" type="button" :aria-pressed="position === i" @click="position = i">{{ i }} · {{ tokenName(i) }}</button></div>
        <div class="scroll" tabindex="0" role="region" aria-label="三轴位置表，可横向滚动"><table><caption>序列索引与三轴ID</caption><thead><tr><th>序列索引</th><th v-for="(_, i) in tokenIds" :key="i" :class="{ active: position === i }">{{ i }}</th></tr></thead><tbody><tr v-for="(row, axis) in current.result.positions" :key="axis"><th scope="row">{{ ['时间', '高度', '宽度'][axis] }}</th><td v-for="(value, i) in row" :key="i" :class="{ active: position === i }">{{ value }}</td></tr></tbody></table></div>
        <div class="detail" aria-live="polite"><p data-value="selected-position">位置{{ position }}：{{ tokenName(position) }} · mask={{ current.input.attention_mask[position] }}</p><p>三轴 [{{ current.result.positions.map(row => row[position]).join(', ') }}]{{ current.input.attention_mask[position] ? '' : ' 是padding占位，不作有效图像坐标' }}</p></div>
        <p class="result" data-value="rope-delta">完整长度{{ tokenIds.length }} + delta({{ current.result.delta }}) = 下一位置{{ current.result.next_position }}</p>
      </template>

      <template v-else-if="mode === 'images'">
        <div class="thumb-row"><figure v-for="(key, i) in imageOrder" :key="`${key}-${i}`"><img v-if="saved.images[key]" :src="imageUrl(key)" :alt="`第${i + 1}次出现的${key}`"><figcaption>{{ i }} · {{ key }}</figcaption></figure></div>
        <div v-if="current.result.status === 'rejected'" class="detail failure"><b>明确拒绝</b><p data-value="image-rejection">{{ current.result.code }}</p><p class="numeric">{{ current.result.detail }}</p></div>
        <template v-else><p class="result" data-value="input-count">{{ current.result.input_tokens }}个输入token · {{ current.result.visual_tokens }}个视觉位置 · {{ current.result.boundary_tokens }}个图像边界</p><div class="scroll" tabindex="0" role="region" aria-label="每图来源和区间，可横向滚动"><table><caption>区间右端不包含在内；图像ID是审查元数据</caption><thead><tr><th>出现序号 / 原图</th><th>grid</th><th>patch行</th><th>合并特征</th><th>视觉token</th></tr></thead><tbody><tr v-for="item in imageMapping" :key="item.occurrence"><th scope="row">{{ item.occurrence }} / {{ item.image_id }}</th><td>{{ item.grid_thw }}</td><td>{{ item.patch_interval }}</td><td>{{ item.feature_interval }}</td><td>{{ item.token_interval }}</td></tr></tbody></table></div><p v-if="current.reference_answer" class="hint">该题参考答案：{{ current.reference_answer }}。这里只展示输入准备，没有生成模型回答。</p></template>
      </template>

      <template v-else-if="mode === 'labels'">
        <label :for="`policy-${uid}`">监督策略<select :id="`policy-${uid}`" v-model="policy"><option value="last_assistant">只监督最后助手答案</option><option value="all_assistants">监督全部助手轮次</option></select></label>
        <p class="result" data-value="supervised-count">{{ current.result.input_ids.length }}个输入位置 · {{ current.result.supervised_counts[policy] }}个有效目标</p>
        <label :for="`position-${uid}`">检查位置 {{ position }}<input :id="`position-${uid}`" v-model.number="position" type="range" min="0" :max="tokenIds.length - 1" step="1"></label>
        <div class="button-row"><button type="button" @click="nextTarget(-1)">上一目标</button><button type="button" @click="nextTarget(1)">下一目标</button><button v-if="current.result.assistant_spans.length > 1" type="button" @click="position = current.result.assistant_spans[0].start">检查历史助手正文</button></div>
        <div class="scroll" tabindex="0" role="region" aria-label="标签局部窗口，可横向滚动"><table><caption>当前位置附近的7个位置；完整ID与labels见下方记录</caption><thead><tr><th>位置</th><th>输入ID</th><th>所在区域</th><th>label</th></tr></thead><tbody><tr v-for="i in windowRows" :key="i" :class="{ active: position === i }"><th scope="row">{{ i }}</th><td>{{ tokenIds[i] }}</td><td>{{ labelRole(i) }}</td><td>{{ current.labels[policy][i] }}</td></tr></tbody></table></div>
        <div class="detail" aria-live="polite"><p data-value="label-prediction">{{ selectedLabel === -100 ? `位置${position}不作为预测目标，label=-100` : `logit位置${position - 1}预测目标位置${position}，目标ID=${selectedLabel}` }}</p><p>{{ labelRole(position) }}。视觉/条件位置可以影响答案，不因此成为loss目标。</p></div>
      </template>
    </template>

    <template v-else-if="mode === 'mapping'">
      <div class="button-row" role="group" aria-label="文档检查方式"><button type="button" :aria-pressed="mappingTab === 'coordinates'" @click="mappingTab = 'coordinates'">坐标回到原图</button><button type="button" :aria-pressed="mappingTab === 'fields'" @click="mappingTab = 'fields'">转录与字段归属</button></div>
      <label v-if="mappingTab === 'coordinates'" :for="`map-${uid}`">选择坐标算例<select :id="`map-${uid}`" v-model="mapId"><option v-for="key in saved.modes.mapping" :key="key" :value="key">{{ key }} · {{ saved.cases[key].label }}</option></select></label>
      <label v-else :for="`claim-${uid}`">选择字段算例<select :id="`claim-${uid}`" v-model="claimId"><option v-for="key in saved.modes.association" :key="key" :value="key">{{ key }} · {{ saved.cases[key].label }}</option></select></label>
      <svg class="page-diagram" viewBox="0 0 800 1300" role="img" :aria-label="`${mapPage}原图与当前区域`"><image :href="imageUrl(mapPage)" width="800" height="1300"/><rect v-if="mapBox" :x="mapBox[0]" :y="mapBox[1]" :width="mapBox[2] - mapBox[0]" :height="mapBox[3] - mapBox[1]"/></svg>
      <p class="source-open"><a :href="imageUrl(mapPage)" target="_blank" rel="noopener">查看{{ mapPage }}原图（800×1300）</a></p>
      <div v-if="mapCurrent.result.status === 'rejected'" class="detail failure"><b>坐标被拒绝</b><p data-value="map-rejection">{{ mapCurrent.result.code }}</p></div>
      <div v-else-if="mappingTab === 'coordinates'" class="detail" aria-live="polite"><p>页{{ mapCurrent.input.page_id }} · 视图{{ mapCurrent.input.view_index }} · {{ mapCurrent.result.view_role === 'thumbnail' ? '全局缩略图' : '局部图' }}</p><p class="numeric">输入框 [{{ mapCurrent.input.box.join(', ') }}] / {{ mapCurrent.input.units }}单位<br>画布偏移 [{{ mapCurrent.result.canvas_offset.join(', ') }}]</p><p class="numeric" data-value="source-box">原图连续框 [{{ mapCurrent.result.source_box_fraction.join(', ') }}]</p><p class="numeric">完整覆盖像素框 [{{ mapCurrent.result.pixel_cover.join(', ') }}]</p></div>
      <div v-else class="detail" aria-live="polite"><p>观察区域 {{ mapCurrent.input.observed_region_id }} · 抄写“{{ mapCurrent.input.transcription }}”</p><p>归到 {{ mapCurrent.input.assigned.page_id }} / {{ mapCurrent.input.assigned.row_id }} / {{ mapCurrent.input.assigned.column_id }}</p><p data-value="association">文字转录{{ mapCurrent.result.transcription_correct ? '正确' : '错误' }} · 字段归属{{ mapCurrent.result.association_correct ? '正确' : '错误' }} · {{ mapCurrent.result.accepted ? '两项均通过' : '不能作为正确字段交付' }}</p></div>
      <p class="hint">框来自作者给定的坐标算例，不是模型检测。坐标逆映射不等于恢复缩放前的像素。</p>
    </template>

    <template v-else-if="mode === 'ambiguity'">
      <label :for="`parent-${uid}`">查看一种可能的原图<select :id="`parent-${uid}`" v-model="parent"><option v-for="key in saved.ambiguity.parents" :key="key" :value="key">{{ key.endsWith('43') ? '小字是43，VALUE仍是18' : '小字是81，VALUE仍是18' }}</option></select></label>
      <div class="ambiguity-images"><figure><img :src="imageUrl(parent)" alt="一种可能的完整原图"><figcaption>一种可能的原图</figcaption></figure><figure><img :src="imageUrl(saved.ambiguity.observed)" alt="实际提供的同一张左半裁剪"><figcaption>实际提供：同一张左半裁剪</figcaption></figure></div>
      <label :for="`question-${uid}`">依据裁剪回答<select :id="`question-${uid}`" v-model="questionId"><option v-for="item in saved.ambiguity.questions" :key="item.id" :value="item.id">{{ item.text }}</option></select></label>
      <p class="result" data-value="answerability">参考答案：{{ question.answer }}</p><p class="hint">改变左边的可能原图，右边的输入像素不变。看不到DETAIL时不能从仍可见的VALUE=18推断小字也等于18。</p>
    </template>

    <div class="copy-row"><button type="button" @click="copy">复制当前记录</button><span role="status">{{ copied }}</span></div>
    <details class="raw"><summary>展开完整原始记录</summary><pre>{{ JSON.stringify(snapshot, null, 2) }}</pre></details>
    <p class="source-note">来自Lab101保存的原创CPU/处理器记录。页面切换只读取记录，不运行预训练模型。</p>
  </section>
</template>

<style scoped>
.resolution-lab{min-width:0;margin:30px 0;padding:22px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--vp-c-brand-1);border-radius:4px 4px 12px 12px;background:var(--vp-c-bg-soft)}
.resolution-lab p{margin:10px 0}.kicker{font:12px var(--vp-font-family-mono);letter-spacing:.05em;color:var(--vp-c-brand-1)}.widget-title{font:600 22px/1.5 Georgia,'Noto Serif SC','Songti SC',serif}.hint,figcaption,.source-note{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}
label{display:block;min-width:0;margin:12px 0;font-size:13px;line-height:1.8}select{display:block;width:100%;max-width:100%;min-height:44px;margin-top:5px;padding:8px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.controls:has(>label:only-child){grid-template-columns:1fr}
button{min-height:44px;padding:8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);font-size:12px;line-height:1.5;color:var(--vp-c-text-1);cursor:pointer}button[aria-pressed=true]{outline:2px solid var(--vp-c-brand-1);outline-offset:1px}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,.scroll:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}.button-row{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
figure{margin:12px 0;min-width:0}figure img{margin:0 auto;display:block}.resolution-lab img{border-radius:0}.whole-image img{width:auto;height:auto;max-width:100%;max-height:250px;object-fit:contain}.whole-image{padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider)}figcaption{margin-top:8px}.scroll{min-width:0;max-width:100%;overflow-x:auto;margin:14px 0;padding:5px}.crop-stage{padding:15px;background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);min-height:70px}.pixel-crop{display:block;max-width:none!important;image-rendering:pixelated;margin:0!important}
.result{padding:10px 0;border-top:1px solid var(--vp-c-divider);font:13px/1.9 var(--vp-font-family-mono)}.metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:16px 0}.metrics span{display:block;font-size:12px;color:var(--vp-c-text-2)}.metrics strong{display:block;font:22px/1.6 var(--vp-font-family-mono)}.grid-diagram{display:block;width:100%;height:auto;max-height:180px}.grid-diagram rect{fill:var(--vp-c-brand-soft);stroke:var(--vp-c-brand-1);stroke-width:.5}.grid-diagram rect.chosen{fill:var(--vp-c-brand-1)}
.detail{padding:12px 14px;background:var(--vp-c-bg);border-left:3px solid var(--vp-c-brand-1);margin:14px 0;font-size:13px;line-height:1.8;overflow-wrap:anywhere}.detail.failure{border-color:var(--vp-c-warning-1)}.numeric{font:12px/1.9 var(--vp-font-family-mono);overflow-wrap:anywhere}.scroll table{display:table;min-width:100%;width:max-content;margin:0;border-collapse:separate;border-spacing:2px;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.scroll caption{text-align:left;padding-bottom:8px;color:var(--vp-c-text-2);font-family:var(--vp-font-family-base)}.scroll th,.scroll td{border:1px solid var(--vp-c-divider);padding:7px 9px;white-space:nowrap}.scroll tr{background:var(--vp-c-bg);border:0}.scroll .active{background:var(--vp-c-brand-soft);outline:1px solid var(--vp-c-brand-1)}.scroll th{font-weight:500}
.thumb-row{display:flex;gap:12px;flex-wrap:wrap}.thumb-row figure{width:120px}.thumb-row img{width:100%;height:100px;object-fit:contain;background:var(--vp-c-bg)}.thumb-row figcaption{overflow-wrap:anywhere}.page-diagram{display:block;width:100%;height:360px;margin:16px auto}.page-diagram rect{fill:rgba(234,164,48,.15);stroke:#d57908;stroke-width:6}.ambiguity-images{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:16px;align-items:start}.ambiguity-images img{width:100%;height:auto}.ambiguity-images figcaption{font-size:11px}
.resolution-lab[data-mode="positions"] th,.resolution-lab[data-mode="positions"] td{min-width:28px;padding:6px}.resolution-lab[data-mode="positions"] th:first-child{min-width:70px}.source-open a{display:inline-flex;align-items:center;min-height:44px;font-size:13px}
input[type=range]{display:block;width:100%;height:40px;accent-color:var(--vp-c-brand-1)}.copy-row{display:flex;align-items:center;flex-wrap:wrap;gap:10px;font-size:12px;margin-top:20px}.raw summary{min-height:44px;padding:12px 0;cursor:pointer;font-size:12px}.raw pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:320px;overflow-y:auto;padding:12px;background:var(--vp-c-bg);font:11px/1.8 var(--vp-font-family-mono)}.source-note{border-top:1px solid var(--vp-c-divider);padding-top:12px}
@media(max-width:640px){.resolution-lab{padding:16px 12px}.widget-title{font-size:20px}.controls{grid-template-columns:1fr;gap:0}.metrics strong{font-size:19px}.ambiguity-images{grid-template-columns:1fr 1fr;gap:10px}.page-diagram{height:320px}.detail{padding:10px}.button-row{gap:7px}}
</style>
