<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/speech-generation-examples.json'
import { conditionalMean, recurrenceExample, stopDecision, expandDurations, durationBatch,
  codecPlan, playbackAt, cancellationParts, ratingSummary, rankObjective, recordJson } from '../utils/speech-generation.mjs'

const props = defineProps({ mode: { type: String, default: 'condition' } })
const uid = useId()
const headings = {
  condition: ['01 / 条件', '平均得更准，还是选中一种读法？'],
  history: ['02 / 历史', '下一步读入谁的上一帧？'],
  duration: ['03 / 时间', '一个位置重复几次，梯度就从哪里回来'],
  codec: ['04 / 声码', '把十二个编号排到生成时间里'],
  playback: ['05 / 播放', '声音准备好了，为什么还没播完？'],
  cancel: ['06 / 打断', '取消这一刻，旧声音在哪里？'],
  quality: ['07 / 评价', '改一个分母，结论会怎样变化？'],
  training: ['08 / 训练', '标签的位置与更新的分母'],
}
const mode = computed(() => Object.hasOwn(headings, props.mode) ? props.mode : 'condition')
const heading = computed(() => headings[mode.value])
const fmt = value => value === null || value === undefined ? '未定义' : Number(value.toFixed(6)).toString()
const vector = values => '[' + values.map(fmt).join(', ') + ']'
const weight = ref(50)
const condition = computed(() => conditionalMean(weight.value / 100))
const lossBars = computed(() => [
  ['条件均值', condition.value.meanMSE], ['固定选A', condition.value.fixedAMSE],
  ['固定选B', condition.value.fixedBMSE], ['同频率独立抽样', condition.value.independentDrawMSE],
])
const increment = ref(saved.recurrence.increment), stopKey = ref('probabilities')
const history = computed(() => recurrenceExample(increment.value, saved.recurrence.target))
const stopped = computed(() => stopDecision(saved.stopping[stopKey.value]))
const durations = ref([...saved.duration.counts]), addSecond = ref(true)
const expansion = computed(() => expandDurations(saved.duration.features, durations.value))
const batch = computed(() => durationBatch([expansion.value, ...(addSecond.value
  ? [expandDurations(saved.duration.second_features, saved.duration.second_counts)] : [])]))
function durationPreset(values, second = true) { durations.value = [...values]; addSecond.value = second }
const pattern = ref('one'), completedRows = ref(4), target = ref([1, 1])
const delays = computed(() => saved.codec.patterns.find(p => p.id === pattern.value).delays)
const rowCount = computed(() => saved.codec.table.length + Math.max(...delays.value))
watch(rowCount, value => { completedRows.value = Math.min(completedRows.value, value) })
const codec = computed(() => codecPlan(saved.codec.table, delays.value, completedRows.value, target.value))
const isTarget = cell => cell && cell.t === target.value[0] && cell.q === target.value[1]
const isHistory = cell => cell && cell.order < codec.value.target.order
const patternNames = { plain: '不延迟 [0,0,0]', one: '后两本晚一行 [0,1,1]', ramp: '逐本延迟 [0,1,2]' }

const playbackKey = ref('P01'), cancelKey = ref('P05')
const sceneKey = computed(() => mode.value === 'cancel' ? cancelKey.value : playbackKey.value)
const scene = computed(() => saved.playback[sceneKey.value])
const sceneNames = {
  P01: '80ms预缓冲：中途断流', P02: '160ms预缓冲：等齐再播',
  P03: '乱序与重复：从开头接续', P04: '容量拒收后重试',
  P09: '90ms短尾：内容与设备补齐', P11: '播完以后才收到结束确认',
}
const cursor = ref(mode.value === 'cancel' ? 110 : 600)
watch(sceneKey, () => { cursor.value = mode.value === 'cancel'
  ? cancellationParts(scene.value).cancelledAt : scene.value.config.horizon_ms })
const asOf = computed(() => playbackAt(scene.value, cursor.value))
const parts = computed(() => cancellationParts(scene.value))
const eventPriority = { cancel: 0, request: 1, pcm: 2, close: 3 }
const events = computed(() => scene.value.events.filter(e => e.at_ms <= cursor.value)
  .sort((a, b) => a.at_ms - b.at_ms || eventPriority[a.kind] - eventPriority[b.kind]))
const spans = (result, name) => result[name] ?? []
const spanStyle = (start, end) => ({ left: start / scene.value.config.horizon_ms * 100 + '%',
  width: (end - start) / scene.value.config.horizon_ms * 100 + '%' })
const eventNames = { request: '请求', pcm: 'PCM到达', close: '结束声明', cancel: '取消' }
const statuses = { complete: '完整', cancelled: '取消', failed: '失败', incomplete: '不完整' }
const partRows = computed(() => parts.value ? [
  ['取消前已播放', parts.value.before], ['已提交设备的残留', parts.value.residual],
  ['应用队列丢弃', parts.value.discarded], ['计划内尚未接受', parts.value.notAccepted],
] : [])

const weightPolicy = ref('row'), retryPolicy = ref('first')
const ratings = computed(() => ratingSummary(saved.quality.rating_plan, saved.quality.ratings))
const ratingMaterials = ['M01', 'M02']
const scoreMap = new Map(saved.quality.ratings.map(r => [r.slot_id, r.score]))
const coverage = computed(() => retryPolicy.value === 'first'
  ? { complete: saved.quality.results.C02.complete, planned: saved.quality.results.C02.planned }
  : { complete: saved.quality.results.C03.complete, planned: saved.quality.results.C03.planned_tts })
const ratingDisplay = system => weightPolicy.value === 'planned'
  ? ratings.value.systems[system].bounds.map(fmt).join(' — ')
  : fmt(ratings.value.systems[system][weightPolicy.value])
const trainingView = ref('labels'), shift = ref(false), frame = ref(0), rankCounts = ref([2, 6])
const residual = computed(() => shift.value ? saved.training.wrong_shifted_residual_targets[frame.value] : saved.training.residual_targets[frame.value])
const objective = computed(() => rankObjective(rankCounts.value))
const currentRecord = computed(() => {
  if (mode.value === 'condition') return recordJson(condition.value)
  if (mode.value === 'history') return recordJson({ increment: increment.value, ...history.value, stopping: stopped.value, probabilities: saved.stopping[stopKey.value] })
  if (mode.value === 'duration') return recordJson({ durations: durations.value, includeSecond: addSecond.value, expansion: expansion.value, batch: batch.value })
  if (mode.value === 'codec') return recordJson(codec.value)
  if (['playback', 'cancel'].includes(mode.value)) return recordJson({ scenario: sceneKey.value, cursor_ms: cursor.value,
    played_by_cursor: asOf.value, cancellation_parts: parts.value }, scene.value)
  if (mode.value === 'quality') return recordJson({ weightPolicy: weightPolicy.value, retryPolicy: retryPolicy.value, ratings: ratings.value },
    { rating_plan: saved.quality.rating_plan, ratings: saved.quality.ratings, coverage: saved.quality.results })
  return trainingView.value === 'labels'
    ? recordJson({ displayed_frame: frame.value, double_shift: shift.value }, saved.training)
    : recordJson(objective.value)
})
const copied = ref('')
watch(currentRecord, () => { copied.value = '' })
async function copyRecord() {
  try { await navigator.clipboard.writeText(currentRecord.value); copied.value = '已复制当前记录' }
  catch { copied.value = '无法访问剪贴板，可展开下方记录手动复制' }
}
</script>

<template>
  <section class="generation-lab" :data-generation-mode="mode" :aria-labelledby="uid + '-title'">
    <header><span class="lab-kicker">{{ heading[0] }}</span><span class="lab-tag">作者教学算例</span></header>
    <h3 :id="uid + '-title'">{{ heading[1] }}</h3>

    <template v-if="mode === 'condition'">
      <p>两种目标是A=[1,−1]和B=[−1,1]。改变它们的出现比例，预测器仍不知道本次目标属于哪一种。</p>
      <label :for="uid + '-weight'">A的比例 {{ weight }}% · B的比例 {{ 100 - weight }}%
        <input :id="uid + '-weight'" v-model.number="weight" type="range" min="0" max="100" step="5">
      </label>
      <svg class="condition-axis" viewBox="0 0 540 100" role="img" aria-label="第一个元素的轴：B在负1，A在正1，均值在两者之间；第二个元素为相反数">
        <line x1="45" y1="45" x2="495" y2="45" class="axis-line"/>
        <line x1="270" y1="38" x2="270" y2="52" class="axis-line"/>
        <circle cx="45" cy="45" r="8" class="fixed-dot"/><circle cx="495" cy="45" r="8" class="fixed-dot"/>
        <circle :cx="45 + weight * 4.5" cy="45" r="13" class="mean-dot"/>
        <text x="45" y="83" text-anchor="middle">B · −1</text><text x="270" y="83" text-anchor="middle">0</text><text x="495" y="83" text-anchor="middle">A · +1</text>
        <text :x="Math.min(460, Math.max(80, 45 + weight * 4.5))" y="24" text-anchor="middle">均值 {{ fmt(condition.prediction[0]) }}</text>
      </svg>
      <p class="callout">最优固定预测：<strong class="mono">{{ vector(condition.prediction) }}</strong>。下面每项MSE都先对两个元素平均，再对目标出现概率平均。</p>
      <div class="loss-list" aria-live="polite">
        <div v-for="[name, value] in lossBars" :key="name"><span>{{ name }}</span><div class="meter"><i :style="{ width: value / 4 * 100 + '%' }"></i></div><strong>{{ fmt(value) }}</strong></div>
      </div>
      <p>独立抽样按同样比例选A/B，但不会预先知道这次参考目标。若任务确实给出允许使用的条件标签，理想条件预测可达MSE=0；这不是测试时偷看答案。</p>
    </template>

    <template v-else-if="mode === 'history'">
      <p>目标固定为[1,2,3]，函数为“输入 + 增量”。左右两条路径只改变上一帧的来源。</p>
      <label :for="uid + '-increment'">递推增量 {{ fmt(increment) }}
        <input :id="uid + '-increment'" v-model.number="increment" type="range" min="0" max="1.2" step="0.1">
      </label>
      <div class="scroll-table" tabindex="0" aria-label="真实历史与自由历史的逐步比较">
        <table class="history-table"><thead><tr><th>步 / 目标</th><th>真实历史输入 → 输出</th><th>自身历史输入 → 输出</th></tr></thead>
          <tbody><tr v-for="(row, i) in history.teacher" :key="i"><th>{{ i }} / {{ row.target }}</th><td>{{ fmt(row.input) }} → {{ fmt(row.output) }}</td><td>{{ fmt(history.free[i].input) }} → {{ fmt(history.free[i].output) }}</td></tr></tbody>
        </table>
      </div>
      <div class="stats" aria-live="polite"><div><small>Teacher forcing MSE</small><strong>{{ fmt(history.teacherMSE) }}</strong></div><div><small>自由递推MSE</small><strong>{{ fmt(history.freeMSE) }}</strong></div></div>
      <label :for="uid + '-stop'">另看停止规则<select :id="uid + '-stop'" v-model="stopKey"><option value="probabilities">0.1 → 0.5 → 0.51</option><option value="truncated_probabilities">0.1 → 0.2 → 0.5</option></select></label>
      <p class="callout" aria-live="polite">严格大于0.5才停：{{ stopped.status === 'complete' ? '索引' + stopped.index + '触发结束，共消费' + stopped.consumed + '帧。' : '三步内没有触发；预算用尽，记录截断。' }}</p>
      <p>增量0.8对应保存的A1算例；其他增量是当前小函数的变体。误差增长与停止状态都不代表真实语音模型的表现。</p>
    </template>

    <template v-else-if="mode === 'duration'">
      <p>A=[1,0]，B=[9,9]，C=[0,2]，D=[−1,1]。目标全为0，先观察本样本展开后的有效元素均值。</p>
      <div class="duration-controls"><label v-for="(name, i) in saved.duration.labels" :key="name" :for="uid + '-d' + i">{{ name }}的时长<select :id="uid + '-d' + i" v-model.number="durations[i]"><option v-for="n in 5" :key="n" :value="n - 1">{{ n - 1 }}帧</option></select></label></div>
      <div class="button-row"><button type="button" @click="durationPreset([2,0,3,1])">原例</button><button type="button" @click="durationPreset([1,1,3,1])">同长但错一帧</button><button type="button" @click="durationPreset([0,0,0,0], false)">全空</button></div>
      <div class="frame-strip" aria-label="展开后的帧与来源"><span v-if="!expansion.frames">空序列 ∅</span><span v-for="(source, t) in expansion.ids" :key="t" :class="'source-' + source"><small>帧{{ t }}</small><b>{{ saved.duration.labels[source] }}</b><small>{{ vector(expansion.expanded[t]) }}</small></span></div>
      <div class="stats" aria-live="polite"><div><small>本样本有效元素</small><strong>{{ expansion.frames }} × 2 = {{ expansion.denominator }}</strong></div><div><small>本样本均值</small><strong>{{ fmt(expansion.loss) }}</strong><small>平方和 {{ expansion.numerator }}</small></div></div>
      <p class="scroll-help">宽表可左右滑动；聚焦后也可用左右方向键查看。</p>
      <div class="scroll-table" tabindex="0" aria-label="时长区间与本样本均值梯度"><table><thead><tr><th>位置</th><th>帧区间</th><th>本样本均值对向量的梯度</th></tr></thead><tbody><tr v-for="(name, i) in saved.duration.labels" :key="name"><th>{{ name }}</th><td>[{{ expansion.intervals[i].join(', ') }})</td><td>{{ expansion.gradient ? vector(expansion.gradient[i]) : '未定义：有效分母为0' }}</td></tr></tbody></table></div>
      <label class="check-label"><input v-model="addSecond" type="checkbox">加入第二个样本：[[2,1],[-1,0]]，时长[1,2]</label>
      <div class="stats" aria-live="polite"><div><small>批次有效元素均值</small><strong>{{ fmt(batch.pooled) }}</strong><small>{{ batch.numerator }} / {{ batch.denominator }}</small></div><div><small>非空样本等权均值</small><strong>{{ fmt(batch.macro) }}</strong><small>{{ batch.includedSamples }}个非空样本</small></div><div><small>错误地除存储大小</small><strong>{{ fmt(batch.wrongStorageMean) }}</strong><small>{{ batch.numerator }} / {{ batch.storedElements }}</small></div></div>
      <p class="callout">每个样本存为{{ batch.storageFrames }}×2（至少8帧）。上面的向量梯度属于<strong>本样本均值</strong>，不是批次均值。空有效平均未定义；错误算法即使得到0，也不能说明完美预测。</p>
    </template>

    <template v-else-if="mode === 'codec'">
      <p>点击原表选择一个目标，再看它在完整生成顺序中的历史。编号0是普通声码，∅才是无目标占位。</p>
      <div class="controls"><label :for="uid + '-pattern'">生成顺序<select :id="uid + '-pattern'" v-model="pattern"><option v-for="(name, key) in patternNames" :key="key" :value="key">{{ name }}</option></select></label><label :for="uid + '-rows'">已完成生成行<select :id="uid + '-rows'" v-model.number="completedRows"><option v-for="n in rowCount + 1" :key="n" :value="n - 1">{{ n - 1 }} / {{ rowCount }}行</option></select></label></div>
      <div class="two-column">
        <div><b>原始声音帧 × 码本</b><div class="scroll-table" tabindex="0" aria-label="选择原表目标"><table class="codec-table"><thead><tr><th>t / q</th><th v-for="q in 3" :key="q">{{ q - 1 }}</th></tr></thead><tbody><tr v-for="(row, t) in saved.codec.table" :key="t"><th>{{ t }}</th><td v-for="(value, q) in row" :key="q"><button type="button" :aria-label="'选择原坐标' + t + ',' + q + '，编号' + value" :aria-pressed="target[0] === t && target[1] === q" @click="target = [t,q]">{{ value }}</button></td></tr></tbody></table></div></div>
        <div><b>完整生成表</b><div class="scroll-table" tabindex="0" aria-label="生成行、有效坐标与未完成行"><table class="codec-table"><thead><tr><th>s / q</th><th v-for="q in 3" :key="q">{{ q - 1 }}</th></tr></thead><tbody><tr v-for="(row, s) in codec.grid" :key="s" :class="{ unfinished: s >= completedRows }"><th>{{ s }}{{ s >= completedRows ? ' · 未到' : '' }}</th><td v-for="(cell, q) in row" :key="q" :class="{ chosen: isTarget(cell), history: isHistory(cell) }"><b>{{ cell ? cell.value : '∅' }}</b><small>{{ cell ? '(' + cell.t + ',' + cell.q + ')' : '占位' }}</small><small v-if="isTarget(cell)">当前目标</small><small v-else-if="isHistory(cell)">先于目标</small></td></tr></tbody></table></div></div>
      </div>
      <p class="callout">目标A[{{ target.join(',') }}]的完整排列历史：<span class="mono">{{ codec.history.length ? codec.history.map(p => '(' + p.join(',') + ')').join(' → ') : '空历史' }}</span>。这个列表描述依赖顺序，不表示未到的行已被实际生成。</p>
      <div class="stats" aria-live="polite"><div><small>全表有效目标 / 存储格</small><strong>{{ codec.valid }} / {{ codec.stored }}</strong></div><div><small>当前齐全的声音帧</small><strong>{{ codec.completeFrames.length }} / 4</strong></div><div><small>仍缺编号</small><strong>{{ codec.missing.length }}</strong></div></div>
      <p>可交付帧：<span class="mono">{{ codec.completeFrames.length ? codec.completeFrames.map(f => f.t + ':' + vector(f.values)).join(' · ') : '暂无完整帧' }}</span></p>
      <p>缺失原坐标：<span class="mono">{{ codec.missing.length ? codec.missing.map(p => '(' + p.join(',') + ')').join(' ') : '无，全部还原' }}</span></p>
      <p>四帧名义齐备时刻：{{ codec.readyMs.join('、') }}ms。每生成行按80ms、行末可用记账；这不是模型计算或设备时延。</p>
    </template>

    <template v-else-if="mode === 'playback' || mode === 'cancel'">
      <p>切换Lab106保存的作者事件轨迹。时间条显示整条记录；游标只改变查看位置，不播放真实声音。</p>
      <p v-if="mode === 'cancel'">这是两条独立轨迹：旧代计划长度和新代到达时刻也不同。切换后按各自清单对账，不能将全部结果差异归因于取消时刻。</p>
      <label v-if="mode === 'playback'" :for="uid + '-scene'">场景<select :id="uid + '-scene'" v-model="playbackKey"><option v-for="(name, key) in sceneNames" :key="key" :value="key">{{ name }}</option></select></label>
      <label v-else :for="uid + '-cancel'">取消边界<select :id="uid + '-cancel'" v-model="cancelKey"><option value="P05">110ms：量子中途取消</option><option value="P06">100ms：提交前边界取消</option></select></label>
      <p class="setting-line">24kHz · 20ms设备量子 · {{ scene.config.prefill_samples / 24 }}ms预缓冲 · {{ scene.config.capacity_samples }}样本应用容量</p>
      <label :for="uid + '-cursor'">查看到 {{ cursor }}ms<input :id="uid + '-cursor'" v-model.number="cursor" type="range" min="0" :max="scene.config.horizon_ms" step="10"></label>
      <div class="timeline">
        <div class="axis-labels"><span>请求时轴 0ms</span><span>{{ scene.config.horizon_ms }}ms</span></div>
        <div v-for="result in scene.actual" :key="result.generation" class="timeline-row">
          <b>回答{{ result.generation }} · {{ statuses[result.status] ?? result.status }}</b>
          <div class="time-track">
            <span v-for="(span, i) in spans(result, 'content_spans_ms')" :key="'play' + i" class="played" :style="spanStyle(...span)" :title="'有效播放 ' + span.join('—') + 'ms'"></span>
            <span v-for="(span, i) in spans(result, 'closed_stall_intervals_ms')" :key="'stall' + i" class="stalled" :style="spanStyle(...span)" :title="'中途卡顿 ' + span.join('—') + 'ms'"></span>
            <span v-for="(span, i) in spans(result, 'terminal_wait_intervals_ms')" :key="'wait' + i" class="waiting" :style="spanStyle(...span)" :title="'尾部确认等待 ' + span.join('—') + 'ms'"></span>
            <span v-if="result.device_padding_samples" class="padding" :style="spanStyle(result.last_valid_end_ms, result.last_valid_end_ms + result.device_padding_samples / 24)" title="设备补齐，不是有效内容"></span>
            <i class="cursor" :style="{ left: cursor / scene.config.horizon_ms * 100 + '%' }"></i>
          </div>
          <small>有效播放 {{ result.content_spans_ms.length ? result.content_spans_ms.map(p => p.join('—')).join('、') : '无' }}ms；截至游标已播{{ asOf.find(r => r.generation === result.generation).playedSamples }}样本。</small>
        </div>
        <div class="legend"><span><i class="played"></i>有效播放</span><span><i class="stalled"></i>中途卡顿</span><span><i class="waiting"></i>等结束确认</span><span><i class="padding"></i>设备补齐</span></div>
      </div>
      <template v-if="mode === 'cancel'">
        <p class="callout">在{{ parts.cancelledAt }}ms取消已生效的切点，按旧代原计划{{ parts.planned }}样本分账：</p>
        <div class="partition" aria-label="旧代四类样本"><div v-for="([name, value], i) in partRows" :key="name" :class="'part-' + i"><small>{{ name }}</small><strong>{{ value }}</strong><small>{{ fmt(value / 24) }}ms</small></div></div>
        <p>四项合计{{ partRows.reduce((total, row) => total + row[1], 0) }}。设备残留{{ fmt(parts.residual / 24) }}ms；晚到旧代事件{{ parts.staleEvents }}条。残留从<strong>取消生效</strong>开始计，不包含用户起音到判断的时间。</p>
      </template>
      <p class="scroll-help">宽表可左右滑动；聚焦后也可用左右方向键查看。</p>
      <div class="scroll-table" tabindex="0" aria-label="完整轨迹的结果汇总"><table><thead><tr><th>回答</th><th>首播 / TTFA</th><th>有效终点</th><th>卡顿 / 尾等</th><th>重复 / 拒收</th><th>设备补齐</th></tr></thead><tbody><tr v-for="r in scene.actual" :key="r.generation"><th>{{ r.generation }}</th><td>{{ fmt(r.first_valid_start_ms) }} / {{ fmt(r.ttfa_ms) }}ms</td><td>{{ fmt(r.last_valid_end_ms) }}ms</td><td>{{ r.closed_stall_ms }} / {{ r.terminal_wait_ms }}ms</td><td>{{ r.duplicate_events }} / {{ r.overflow_events }}</td><td>{{ r.device_padding_samples }}样本</td></tr></tbody></table></div>
      <p v-if="sceneKey === 'P01' || sceneKey === 'P02'">同一生产时间80ms / 内容320ms = 0.25；全部PCM就绪280ms / 320ms = 0.875。较大预缓冲把首播推迟200ms，只减少120ms中途卡顿，最终结束反而晚80ms。</p>
      <details><summary>查看游标前的输入事件（{{ events.length }}条）</summary><div class="scroll-table" tabindex="0" aria-label="游标前输入事件"><table><thead><tr><th>时刻</th><th>事件 / 代际</th><th>序号 / 采样范围</th></tr></thead><tbody><tr v-for="(event, i) in events" :key="i"><th>{{ event.at_ms }}ms</th><td>{{ eventNames[event.kind] }} / {{ event.generation }}</td><td>{{ event.kind === 'pcm' ? event.seq + ' / [' + event.start_sample + ',' + event.end_sample + ')' : '—' }}</td></tr><tr v-if="!events.length"><td colspan="3">尚无输入事件</td></tr></tbody></table></div><p>同刻按作者合同显示为取消→请求→PCM→结束；原输入顺序保留在完整记录中。PCM事件不自动表示已经入队，拒收与丢弃结果需读完整轨迹。</p></details>
    </template>

    <template v-else-if="mode === 'quality'">
      <p>16个预定评分槽属于两条材料、两个系统和四位听者。以下分数是作者构造值，未返回的评价保持“缺”。</p>
      <div class="scroll-table" tabindex="0" aria-label="十六个计划评分槽"><table class="rating-table"><thead><tr><th>材料 / 系统</th><th v-for="n in 4" :key="n">R{{ n }}</th></tr></thead><tbody><template v-for="material in ratingMaterials" :key="material"><tr v-for="system in ['A','B']" :key="system"><th>{{ material }} / {{ system }}</th><td v-for="n in 4" :key="n">{{ scoreMap.get(material + '-' + system + '-R' + n) ?? '缺' }}</td></tr></template></tbody></table></div>
      <label :for="uid + '-weights'">评分口径<select :id="uid + '-weights'" v-model="weightPolicy"><option value="row">已有评价行等权</option><option value="item">已有评分材料等权</option><option value="planned">完整计划槽位的未知值边界</option></select></label>
      <div class="stats" aria-live="polite"><div v-for="system in ['A','B']" :key="system"><small>系统{{ system }}</small><strong>{{ ratingDisplay(system) }}</strong><small>已填{{ ratings.systems[system].observed }} / {{ ratings.systems[system].planned }}槽</small></div></div>
      <p v-if="weightPolicy === 'planned'" class="callout">B−A可能位于{{ ratings.differenceBounds.map(fmt).join(' 至 ') }}。这是可评分输出的缺失反馈边界，不是置信区间；没有给缺失槽补值。</p>
      <p v-else>相同材料/听者/问题/尝试匹配的三个差值为{{ ratings.pairedDifferences.join('、') }}，按对均值{{ fmt(ratings.pairedMean) }}。它们只来自两条材料、两位共同听者。</p>
      <hr>
      <label :for="uid + '-retry'">另看完整TTS覆盖<select :id="uid + '-retry'" v-model="retryPolicy"><option value="first">首轮尝试</option><option value="retry">预定最多两次，取第一次完整输出</option></select></label>
      <div class="stats" aria-live="polite"><div><small>完整TTS / 计划TTS</small><strong>{{ coverage.complete }} / {{ coverage.planned }}</strong></div><div><small>首轮错误记录仍保留</small><strong>2条</strong></div><div><small>独立首音表覆盖</small><strong>4 / 6</strong><small>P50 / P95：60 / 200ms</small></div></div>
      <p>22个TTS槽和2个打断槽分别计数。评分只覆盖两条材料，首音又是独立六项表；它们不能合并成“全量实时、质量更好”的单分数。</p>
    </template>

    <template v-else-if="mode === 'training'">
      <label :for="uid + '-training'">检查哪一层<select :id="uid + '-training'" v-model="trainingView"><option value="labels">残差标签：谁在预测谁</option><option value="denominator">两rank：每个有效目标等权</option></select></label>
      <template v-if="trainingView === 'labels'">
        <p>以下是已保存的四帧作者声码与人为logit检查。每帧15个残差输出已经逐组对齐，默认因果损失再左移标签会怎样？</p>
        <div class="controls"><label :for="uid + '-frame'">查看帧<select :id="uid + '-frame'" v-model.number="frame"><option v-for="n in 4" :key="n" :value="n - 1">作者帧{{ n - 1 }}</option></select></label><label class="check-label"><input v-model="shift" type="checkbox">再左移一次标签</label></div>
        <div class="scroll-table" tabindex="0" aria-label="十五个输出位置的目标对应"><table class="training-table"><thead><tr><th>输出位置</th><th>本应预测的残差组 / 编号</th><th>当前标签组 / 编号</th></tr></thead><tbody><tr v-for="(value, i) in residual" :key="i" :class="{ mismatch: shift }"><th>{{ i + 1 }}</th><td>{{ i + 1 }} / {{ saved.training.residual_targets[frame][i] }}</td><td>{{ value === -100 ? '忽略标记 −100' : (shift ? i + 2 : i + 1) + ' / ' + value }}</td></tr></tbody></table></div>
        <div class="stats" aria-live="polite"><div><small>四帧合计有效目标</small><strong>{{ shift ? saved.training.wrong_shifted_residual_count : saved.training.residual_count }}</strong></div><div><small>四帧保存的平均CE</small><strong>{{ fmt(shift ? saved.training.source_default_residual_ce : saved.training.direct_residual_ce) }}</strong></div></div>
        <p class="callout">{{ shift ? '每帧第1个残差目标失去监督，输出1—14改为预测目标2—15，最后输出被忽略。丢首目标与末输出ignore不是同一位置。' : '15个输出各对应一个目标；普通编号0仍然是有效类别。' }}</p>
        <p>选择帧只改变对应表，CE仍为原四帧合计；这不是实际Qwen损失或重新执行的训练。</p>
      </template>
      <template v-else>
        <p>固定rank0的局部均值为2、rank1为4。只改变有效目标个数，看局部均值平均与全局目标均值。</p>
        <div class="duration-controls"><label v-for="i in 2" :key="i" :for="uid + '-rank' + i">rank{{ i - 1 }}有效目标<select :id="uid + '-rank' + i" v-model.number="rankCounts[i - 1]"><option v-for="n in 9" :key="n" :value="n - 1">{{ n - 1 }}</option></select></label></div>
        <div class="stats" aria-live="polite"><div><small>损失和 / 有效总数</small><strong>{{ objective.sums.reduce((a,b) => a+b,0) }} / {{ objective.total }}</strong></div><div><small>全局有效目标均值</small><strong>{{ fmt(objective.pooled) }}</strong></div><div><small>两个局部均值再平均</small><strong>{{ fmt(objective.naiveRankMean) }}</strong></div></div>
        <p v-if="objective.skipUpdate" class="callout">全局分母为0：两rank一致跳过优化器更新，不做0/0，也不把零梯度step当作保证不动。</p>
        <p v-else class="callout">原生DDP会平均两rank梯度，因此对应的反传标量为{{ objective.backwardScalars.map(fmt).join('、') }}，其平均为{{ fmt(objective.pooled) }}。某rank无有效目标时仍需遵守共同同步协议；局部均值在该rank未定义。</p>
        <p>这是全局分母的算术，不执行分布式通信、梯度同步或恢复检查。</p>
      </template>
    </template>

    <footer><span>{{ ['playback','cancel','training'].includes(mode) ? '保存结果与有限算术' : '作者小表与有限算术' }} · 不调用语音模型或音频设备</span><button type="button" @click="copyRecord">复制当前记录</button><span role="status">{{ copied }}</span></footer>
    <details class="raw-record"><summary>查看当前完整记录</summary><p>派生计算保留14位有效数字；saved中的原保存结果保持原值。</p><pre tabindex="0" aria-label="当前JSON记录">{{ currentRecord }}</pre></details>
  </section>
</template>

<style scoped>
.generation-lab{--ink:var(--vp-c-brand-1);--wash:var(--vp-c-brand-soft);--warm:#9b651e;--warm-wash:rgba(171,114,31,.13);margin:30px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:4px 4px 12px 12px;background:var(--vp-c-bg-soft);min-width:0}
header{display:flex;justify-content:space-between;gap:12px;align-items:center}.lab-kicker{font:600 12px var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.lab-tag{font-size:11px;color:var(--vp-c-text-2);border:1px solid var(--vp-c-divider);border-radius:4px;padding:2px 7px}
.generation-lab h3{margin:12px 0 20px;font-size:23px;line-height:1.5;letter-spacing:-.02em}.generation-lab p{line-height:1.85;font-size:14px}.generation-lab small{font-size:calc(var(--ev-table-unit) * 12);line-height:1.6;color:var(--vp-c-text-2)}
label{display:flex;flex-direction:column;gap:9px;font-size:14px;font-weight:600;margin:14px 0}input[type=range]{width:100%;min-height:34px;accent-color:var(--ink)}select,button{font:inherit;min-height:44px;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);padding:8px 12px}select{width:100%;min-width:0}button{cursor:pointer;font-size:calc(var(--ev-table-unit) * 13)}button:hover{border-color:var(--ink);background:var(--wash)}:is(button,select,input,summary,[tabindex]):focus-visible{outline:3px solid var(--ink);outline-offset:3px}
.controls,.duration-controls{display:flex;gap:14px;flex-wrap:wrap;align-items:center}.controls>label{flex:1 1 180px}.duration-controls>label{flex:1 1 100px}.check-label{flex-direction:row;align-items:center;font-weight:500}.check-label input{width:18px;height:18px;accent-color:var(--ink);flex:none}.button-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 20px}
.mono{font-family:var(--vp-font-family-mono)}.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:16px;margin:22px 0}.stats>div{display:flex;flex-direction:column;gap:7px;padding-left:12px;border-left:3px solid var(--ink)}.stats strong{font:600 21px/1.5 var(--vp-font-family-mono);overflow-wrap:anywhere}.callout{background:var(--vp-c-bg);border-left:3px solid var(--ink);padding:12px 14px}.setting-line{color:var(--vp-c-text-2);font:12px/1.8 var(--vp-font-family-mono)}
.condition-axis{display:block;width:100%;height:auto;max-height:130px;margin:20px 0}.axis-line{stroke:var(--vp-c-divider);stroke-width:2}.fixed-dot{fill:var(--vp-c-text-2)}.mean-dot{fill:var(--ink);stroke:var(--vp-c-bg);stroke-width:3}.condition-axis text{fill:var(--vp-c-text-1);font:12px var(--vp-font-family-mono)}
.loss-list>div{display:grid;grid-template-columns:135px 1fr 45px;gap:10px;align-items:center;margin:14px 0;font-size:13px}.loss-list strong{font-family:var(--vp-font-family-mono);text-align:right}.meter{height:12px;background:var(--vp-c-divider)}.meter i{display:block;height:100%;background:var(--ink)}
.frame-strip{display:flex;flex-wrap:wrap;gap:7px;margin:20px 0}.frame-strip>span{display:flex;flex-direction:column;align-items:center;gap:3px;padding:8px;min-width:68px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:4px}.frame-strip .source-1{border-top-color:var(--warm)}.frame-strip .source-2{border-top-style:double}.frame-strip .source-3{border-top-style:dashed}
.scroll-table{max-width:100%;overflow-x:auto;min-width:0;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);margin:16px 0}.scroll-table table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 13);border-collapse:collapse}.scroll-table :is(td,th){padding:10px 12px;border:0;border-bottom:1px solid var(--vp-c-divider);text-align:left;font-variant-numeric:tabular-nums}.scroll-table th{font-weight:600}.scroll-table small{display:block;white-space:nowrap}.two-column{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:16px;align-items:start}.two-column>div{min-width:0}
.codec-table td{text-align:center}.codec-table button{min-width:44px;padding:5px 10px;font:600 calc(var(--ev-table-unit) * 18) var(--vp-font-family-mono)}.codec-table button[aria-pressed=true],.codec-table .chosen{outline:2px solid var(--ink);outline-offset:-2px;background:var(--wash)}.codec-table .history{background:var(--warm-wash)}.codec-table .chosen{background:var(--wash)}.codec-table .unfinished{color:var(--vp-c-text-2)}.codec-table b{font:600 calc(var(--ev-table-unit) * 17) var(--vp-font-family-mono)}.codec-table th{font-size:calc(var(--ev-table-unit) * 12)}.codec-table td{padding:8px}
.codec-table,.rating-table,.training-table,.history-table{table-layout:fixed}
.codec-table :is(th,td),.rating-table :is(th,td),.training-table :is(th,td),.history-table :is(th,td){min-width:0}
.rating-table th:first-child{width:32%}.training-table th:first-child,.history-table th:first-child{width:25%}
.rating-table th,.training-table th,.history-table th{white-space:normal;overflow-wrap:anywhere}
.generation-lab .scroll-help{display:none;color:var(--vp-c-text-2);font-size:12px;margin:14px 0 -6px}
.timeline{padding:14px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:6px;margin:16px 0}.axis-labels{display:flex;justify-content:space-between;font:12px var(--vp-font-family-mono)}.timeline-row{margin:18px 0}.timeline-row>b{font-size:calc(var(--ev-table-unit) * 13)}.time-track{height:28px;background:var(--vp-c-bg-soft);position:relative;margin:8px 0;outline:1px solid var(--vp-c-divider)}.time-track>span{position:absolute;top:5px;height:18px}.played{background:var(--ink)}.stalled{background:var(--warm)}.waiting{background:var(--vp-c-text-3)}.padding{background:repeating-linear-gradient(45deg,var(--vp-c-divider),var(--vp-c-divider) 3px,var(--vp-c-bg) 3px,var(--vp-c-bg) 6px)}.time-track .cursor{position:absolute;top:-4px;height:36px;border-left:2px solid var(--vp-c-text-1);pointer-events:none}.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:11px}.legend>span{display:flex;gap:5px;align-items:center}.legend i{width:15px;height:8px;display:inline-block}
.partition{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.partition>div{display:flex;flex-direction:column;gap:6px;border:1px solid var(--vp-c-divider);border-left:4px solid var(--ink);padding:12px;background:var(--vp-c-bg)}.partition .part-1{border-left-color:var(--warm)}.partition .part-2,.partition .part-3{border-left-color:var(--vp-c-text-3)}.partition strong{font:600 24px var(--vp-font-family-mono)}.mismatch td:last-child{background:var(--warm-wash)}
footer{display:flex;gap:12px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--vp-c-divider);padding-top:16px;margin-top:24px;font-size:12px;color:var(--vp-c-text-2)}footer>span:first-child{flex:1 1 220px}details{margin-top:16px;font-size:13px}summary{cursor:pointer;min-height:44px;padding:12px 0}.raw-record pre{max-height:300px;overflow:auto;white-space:pre;font:12px/1.7 var(--vp-font-family-mono);padding:14px;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg)}
:global(.dark) .generation-lab{--warm:#d6a660;--warm-wash:rgba(214,166,96,.13)}
@media(max-width:640px){.generation-lab{padding:18px 12px}.generation-lab h3{font-size:20px}.two-column{grid-template-columns:1fr}.stats{grid-template-columns:1fr}.loss-list>div{grid-template-columns:115px 1fr 40px}.controls{align-items:stretch}.controls>label{flex:1 1 100%}.duration-controls{gap:9px}.duration-controls>label{flex:1 1 40%}.scroll-table :is(td,th){padding:9px}.partition{grid-template-columns:1fr}.lab-tag{max-width:110px}.condition-axis text{font-size:24px}.generation-lab .scroll-help{display:block}.codec-table :is(th,td){padding:7px 5px}}
</style>
