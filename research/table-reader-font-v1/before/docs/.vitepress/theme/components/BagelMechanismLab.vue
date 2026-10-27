<script setup>
import { computed, ref, useId } from 'vue'
import { flowSchedule, maskEdge, maskGrid, maskSlots } from '../utils/seed-vision.mjs'
const uid = useId(), mode = ref('image'), query = ref(12), key = ref(4), sameDocument = ref(true)
const points = ref(50), shift = ref(3), lower = ref(40)
const slots = computed(() => maskSlots(mode.value))
const grid = computed(() => maskGrid(mode.value, sameDocument.value))
const edge = computed(() => maskEdge(mode.value, query.value, key.value, sameDocument.value))
const visibleKeys = computed(() => grid.value[query.value].flatMap((yes, i) => yes ? [i] : []))
const schedule = computed(() => flowSchedule(points.value, shift.value, lower.value))
const px = i => 45 + i * 480 / (points.value - 1), py = t => 30 + (1 - t) * 130
const polyline = computed(() => schedule.value.rows.map(r => `${px(r.index)},${py(r.t)}`).join(' '))
function reset() { mode.value = 'image'; query.value = 12; key.value = 4; sameDocument.value = true; points.value = 50; shift.value = 3; lower.value = 40 }
</script>
<template>
  <section class="seed-vision-lab" data-bagel-mechanism :aria-labelledby="uid + '-title'">
    <header>02 / 可见关系与计算预算 <span>原创数学模型</span></header>
    <h3 :id="uid + '-title'">先问谁能看谁，再数生成走了几步</h3>
    <p>14个位置只是论文图示的缩小表示。行代表发起查询的位置，列代表可读取的键；有色格表示允许直接注意。</p>
    <div class="seed-vision-controls">
      <label :for="uid + '-mode'">序列类型<select :id="uid + '-mode'" v-model="mode" data-bagel-mode><option value="image">图文交错</option><option value="video">视频分组</option></select></label>
      <label class="seed-vision-checkbox" :for="uid + '-document'"><input :id="uid + '-document'" v-model="sameDocument" data-bagel-document type="checkbox" /> 行与列属于同一条样本</label>
      <label :for="uid + '-query'">查询位置<select :id="uid + '-query'" v-model.number="query" data-bagel-query><option v-for="slot in slots" :key="slot.index" :value="slot.index">{{slot.index}} · {{slot.label}}</option></select></label>
      <label :for="uid + '-key'">要读取的键<select :id="uid + '-key'" v-model.number="key" data-bagel-key><option v-for="slot in slots" :key="slot.index" :value="slot.index">{{slot.index}} · {{slot.label}}</option></select></label>
    </div>
    <div class="seed-vision-scroll" role="region" aria-label="14乘14注意力矩阵，可横向滚动" tabindex="0">
      <svg class="seed-vision-matrix" viewBox="0 0 480 480" role="img" :aria-label="`${mode === 'image' ? '图文' : '视频'}注意力矩阵，查询${query}读取键${key}：${edge.allowed ? '允许' : '禁止'}`">
        <text x="240" y="20" text-anchor="middle">键 / 列 {{sameDocument ? '（同一样本）' : '（另一条样本）'}}</text>
        <g aria-hidden="true">
          <text v-for="i in 14" :key="'x' + i" :x="55 + (i - 1) * 30" y="42" text-anchor="middle">{{i - 1}}</text>
          <g v-for="(row, q) in grid" :key="q">
            <text x="27" :y="72 + q * 30" text-anchor="end">{{q}}</text>
            <rect v-for="(allowed, k) in row" :key="k" :x="40 + k * 30" :y="51 + q * 30" width="29" height="29"
              :class="['seed-mask-cell', { allowed, selected: q === query && k === key, query: q === query }]"
              :data-mask-q="q" :data-mask-k="k" :data-mask-allowed="allowed" />
          </g>
        </g>
      </svg>
    </div>
    <p class="seed-scroll-help">左右滑动可查看后面的列；上方选择框也能检查任意一格。</p>
    <div class="seed-vision-verdict" :class="{ warning: !edge.allowed }" role="status" aria-live="polite">
      <strong data-bagel-edge>{{query}} → {{key}}：{{edge.allowed ? '允许' : '禁止'}}</strong><p data-bagel-reason>{{edge.reason}}</p>
      <p class="seed-vision-note" data-bagel-visible>此查询可见的索引：{{visibleKeys.length ? visibleKeys.join('、') : '无'}}。</p>
    </div>
    <p class="seed-vision-note">矩阵说明直接可见关系，不模拟模型输出或多层网络。文本仍因果；图文模式的历史噪声列被移除，视频模式的组内及先前组可见。取消“同一样本”时，整个跨样本区域应被阻断。</p>
    <h4>“50”是时间点数量，还是更新次数？</h4>
    <div class="seed-vision-controls seed-three-controls">
      <label :for="uid + '-points'">时间点数量<select :id="uid + '-points'" v-model.number="points" data-bagel-points><option v-for="n in [5,24,50,80]" :key="n" :value="n">{{n}} 个点</option></select></label>
      <label :for="uid + '-shift'">时间变换shift<select :id="uid + '-shift'" v-model.number="shift" data-bagel-shift><option v-for="n in [1,3,4]" :key="n" :value="n">{{n}}</option></select></label>
      <label :for="uid + '-lower'">CFG时间下界<select :id="uid + '-lower'" v-model.number="lower" data-bagel-lower><option v-for="n in [0,40,50,80]" :key="n" :value="n">t &gt; {{n / 100}}</option></select></label>
    </div>
    <div class="seed-vision-ledger">
      <div><span>Euler更新</span><strong data-bagel-updates>{{schedule.updates}}</strong></div>
      <div><span>启用CFG的更新</span><strong data-bagel-guided>{{schedule.guidedUpdates}}</strong></div>
      <div><span>按双条件推算前向数</span><strong data-bagel-forwards>{{schedule.twoConditionForwards}}</strong></div>
    </div>
    <div class="seed-vision-scroll" role="region" aria-label="变换后时间点及CFG区间，可横向滚动" tabindex="0">
      <svg class="seed-vision-flow" viewBox="0 0 570 205" role="img" :aria-label="`${points}个时间点，${schedule.updates}次更新，其中${schedule.guidedUpdates}次启用CFG`">
        <rect x="45" y="30" width="480" :height="130 * (1 - lower / 100)" class="seed-cfg-zone" />
        <line x1="45" y1="160" x2="525" y2="160" class="seed-axis" /><line x1="45" y1="30" x2="45" y2="160" class="seed-axis" />
        <text x="35" y="35" text-anchor="end">1</text><text x="35" y="165" text-anchor="end">0</text>
        <text x="525" :y="Math.max(22, py(lower / 100) - 8)" text-anchor="end">CFG下界 {{lower / 100}}</text>
        <polyline :points="polyline" fill="none" class="seed-flow-line" />
        <circle v-for="r in schedule.rows" :key="r.index" :cx="px(r.index)" :cy="py(r.t)" :r="r.update ? 3.5 : 5"
          :class="['seed-flow-dot', { guided: r.guided, endpoint: !r.update }]" :data-time-index="r.index" :data-time-guided="r.guided" />
        <text x="45" y="190">第0个点</text><text x="525" y="190" text-anchor="end">第{{points - 1}}个点：终点，不再更新</text>
      </svg>
    </div>
    <p class="seed-scroll-help">左右滑动可查看完整曲线；精确数值列在下方时间点表。</p>
    <p class="seed-vision-note" data-bagel-schedule-note>每次更新至少算1路速度；若CFG区间内再算文字、图像两路对照，则为 {{schedule.updates}} + 2 × {{schedule.guidedUpdates}} = {{schedule.twoConditionForwards}} 次。只加文字对照则为 {{schedule.textConditionForwards}} 次。这里推算调用数，没有运行模型或测GPU时间。</p>
    <details><summary>查看时间点及边界规则</summary><p>数学示意先变换时间，再判断 t 是否严格大于下界，上界固定为1；最终t=0只作积分终点。这里用有理数比较边界，实际浮点内核临界值可能不同。50点、shift1/3、下界0.4的30/41次结果与固定源码有限核查一致。</p>
      <div class="seed-vision-scroll"><table class="seed-time-table"><thead><tr><th>点</th><th>精确t</th><th>用途</th></tr></thead><tbody><tr v-for="r in schedule.rows" :key="r.index"><td>{{r.index}}</td><td>{{r.numerator}} / {{r.denominator}}</td><td>{{!r.update ? '终点' : r.guided ? '更新并启用CFG' : '更新，不启用CFG'}}</td></tr></tbody></table></div>
    </details>
    <div class="seed-vision-actions"><button type="button" @click="reset" data-bagel-reset>恢复图文与50点例子</button></div>
  </section>
</template>
<style scoped src="./seed-vision-lab.css"></style>
