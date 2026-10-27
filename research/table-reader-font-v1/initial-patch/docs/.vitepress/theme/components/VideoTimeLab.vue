<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/video-time-examples.json'
import { fractionNumber, normalizeTimeline, sampleTimeline, alignClocks, videoLayout, videoBudget,
  intervalMetric, recallAtK, nmsCounterexample, denominatorScores, strictChoice, accumulatedGradient, recordJson } from '../utils/video-time.mjs'

const props = defineProps({ mode: { type: String, default: 'sampling' } })
const uid = useId()
const titles = {
  sampling: ['01 / 观察', '取到了图片，取到闪灯了吗？'],
  alignment: ['02 / 对齐', '两轨各自归零，为什么会错开？'],
  layout: ['03 / 排列', '同一段输入，在三种模型里怎样分组'],
  budget: ['04 / 预算', '加帧，还是放大每一帧？'],
  denominator: ['05 / 分母', '答对数量没变，百分数为什么变了'],
  metrics: ['06 / 定位', '区间、排名与去重，是三道检查'],
  training: ['07 / 更新', '先加起来，再除真正的有效数'],
}
const mode = computed(() => Object.hasOwn(titles, props.mode) ? props.mode : 'sampling')
const title = computed(() => titles[mode.value])
const decimal = (x, digits = 4) => x === null || x === undefined ? '未定义' : Number(fractionNumber(x).toFixed(digits)).toString()
const ms = x => x === null ? '未知' : Number((fractionNumber(x) * 1000).toFixed(3)).toString()
const percent = x => x === null ? '未定义' : Number((fractionNumber(x) * 100).toFixed(2)) + '%'
const cardNames = { left: '框左侧', slot: '框内', right: '框右侧' }
const cardX = { left: 8, slot: 38, right: 68 }
const statuses = { selected: '选中', too_far: '超出容差', out_of_segment: '片段外', no_frame: '没有源帧',
  no_past_frame: '没有过去帧', unknown_duration: '持续时间未知', uncovered: '已知覆盖缺口' }

const slots = ref(4), policy = ref('nearest_pts'), tolerance = ref('none'), profile = ref('complete')
const queryMs = ref(250), noRequests = ref(false)
const source = computed(() => {
  const s = JSON.parse(JSON.stringify(saved.timeline.source))
  if (profile.value === 'gap') s.frames[3].duration_tick = '40'
  if (profile.value === 'unknown') s.frames.at(-1).duration_tick = null
  return s
})
const line = computed(() => normalizeTimeline(source.value))
const maxError = computed(() => policy.value === 'hold_interval' || tolerance.value === 'none' ? null : `${tolerance.value}/1000`)
const samples = computed(() => sampleTimeline(source.value, { count: slots.value, queries: noRequests.value ? [] : null, policy: policy.value, maxError: maxError.value }))
const single = computed(() => sampleTimeline(source.value, { queries: [`${queryMs.value}/1000`], policy: policy.value, maxError: maxError.value }).records[0])
const selectedCount = id => samples.value.frames.filter(x => x === id).length
const timelineStyle = (frame, i) => ({ left: fractionNumber(frame.time) / fractionNumber(line.value.end) * 100 + '%',
  width: (frame.duration === null ? fractionNumber(line.value.frames[i + 1]?.time ?? line.value.end) - fractionNumber(frame.time) : fractionNumber(frame.duration)) / fractionNumber(line.value.end) * 100 + '%' })
function samplingPreset(k, tol = 'none') { slots.value = k; tolerance.value = tol; noRequests.value = false; policy.value = 'nearest_pts'; profile.value = 'complete' }

const audioStartMs = ref(950), originMs = ref(1000), clockPolicy = ref('shared')
const clock = computed(() => alignClocks({ audioStartMs: audioStartMs.value, originMs: originMs.value, policy: clockPolicy.value }))
const clockPlot = computed(() => {
  const values = [fractionNumber(clock.value.video), fractionNumber(clock.value.audio)], lower = Math.min(0, ...values) - .04, upper = Math.max(.25, ...values) + .04
  return { lower, upper, zero: (0-lower)/(upper-lower)*100, positions: values.map(x => (x-lower)/(upper-lower)*100) }
})
function clockPreset(kind) { audioStartMs.value = 950; clockPolicy.value = kind === 'independent' ? 'independent' : 'shared'; originMs.value = kind === 'crop' ? 1100 : 1000 }

const modelKind = ref('qwen'), layoutFrames = ref(4), maskPercent = ref(75), patch = ref(0)
const layout = computed(() => videoLayout({ kind: modelKind.value, frames: layoutFrames.value, maskPercent: maskPercent.value }))
const patchGroup = n => Math.floor(Math.floor(n / 6) / 2) * 3 + Math.floor((n % 6) / 2)
const isRelated = n => modelKind.value === 'qwen' ? patchGroup(n) === patchGroup(patch.value) : n === patch.value
const focusRows = computed(() => layout.value.packing.map((p, index) => ({ ...p, index }))
  .filter(p => modelKind.value === 'qwen' ? patchGroup(p.h * 6 + p.w) === patchGroup(patch.value) : p.h * 6 + p.w === patch.value))
const modelNames = { timesformer: 'TimeSformer', videomae: 'VideoMAE', qwen: 'Qwen3-VL' }

const budgetFrames = ref(2048), side = ref(448), textTokens = ref(2048), outputTokens = ref(512), batch = ref(1)
const budget = computed(() => videoBudget({ frames: budgetFrames.value, height: side.value, width: side.value,
  textTokens: textTokens.value, outputTokens: outputTokens.value, batch: batch.value,
  layers: saved.model_config.text.num_hidden_layers, kvHeads: saved.model_config.text.num_key_value_heads,
  headDim: saved.model_config.text.head_dim, context: saved.model_config.text.max_position_embeddings }))

const invalidCount = ref(0), allUnparsed = ref(false), response = ref('Best answer: D')
const score = computed(() => denominatorScores(900, allUnparsed.value ? 0 : 900 - invalidCount.value, allUnparsed.value ? 0 : 300))
const strictAnswer = computed(() => strictChoice(response.value))
const oldParse = computed(() => saved.parser_observations.find(p => p.response === response.value))
function scorePreset(kind) { allUnparsed.value = kind === 'empty'; invalidCount.value = kind === 'partial' ? 600 : 0 }

const startMs = ref(3000), endMs = ref(7000), thresholdPercent = ref(50), topK = ref(1), strictThreshold = ref(false), coupled = ref(true)
const metric = computed(() => intervalMetric([2, 6], [`${startMs.value}/1000`, `${endMs.value}/1000`], 12))
const recall = computed(() => recallAtK(saved.metrics.queries, topK.value, `${thresholdPercent.value}/100`, strictThreshold.value))
const nms = computed(() => nmsCounterexample(saved.metrics.coupled_nms, `${thresholdPercent.value}/100`, coupled.value))
const intervalStyle = (a, b) => ({ left: a / 12 * 100 + '%', width: Math.max(0, b-a) / 12 * 100 + '%' })
const intersectionStyle = computed(() => intervalStyle(Math.max(2,startMs.value/1000), Math.min(6,endMs.value/1000)))

const counts = ref([[1, 3], [2, 4]])
const means = [[2, 2], [-1, 2]]
const ranks = computed(() => counts.value.map((row, i) => row.map((count, j) => ({ count, meanGradient: means[i][j] }))))
const gradient = computed(() => accumulatedGradient(ranks.value))
function trainingPreset(kind) { counts.value = kind === 'empty' ? [[0,0],[0,0]] : kind === 'equal' ? [[2,2],[2,2]] : [[1,3],[2,4]] }

const currentRecord = computed(() => {
  let input, result
  if (mode.value === 'sampling') { input = { source: source.value, slots: slots.value, noRequests: noRequests.value, policy: policy.value, maxError: maxError.value, query_ms: queryMs.value }; result = { batch: samples.value, single: single.value } }
  else if (mode.value === 'alignment') { input = { videoStartMs:1000,audioStartMs:audioStartMs.value,frame:3,fps:25,sample:8160,sampleRate:48000,originMs:originMs.value,policy:clockPolicy.value }; result = clock.value }
  else if (mode.value === 'layout') { input = { kind:modelKind.value,frames:layoutFrames.value,height:64,width:96,maskPercent:maskPercent.value,selected_patch:patch.value }; result = layout.value }
  else if (mode.value === 'budget') { input = { frames:budgetFrames.value,height:side.value,width:side.value,textTokens:textTokens.value,outputTokens:outputTokens.value,batch:batch.value,config:saved.model_config }; result = budget.value }
  else if (mode.value === 'denominator') { input = { invalid_count:invalidCount.value,all_unparsed:allUnparsed.value,raw_response:response.value }; result = { score:score.value,strict_answer:strictAnswer.value,saved_legacy_observation:oldParse.value ?? null } }
  else if (mode.value === 'metrics') { input = { gold:[2,6],prediction:[`${startMs.value}/1000`,`${endMs.value}/1000`],threshold:`${thresholdPercent.value}/100`,K:topK.value,strict:strictThreshold.value,coupledNMS:coupled.value }; result = { interval:metric.value,recall:recall.value,nms:nms.value } }
  else { input = { ranks:ranks.value,learning_rate:'1/10',weight:'0',momentum:false,clipping:false }; result = gradient.value }
  return recordJson(mode.value, input, result, saved.sources)
})
const copied = ref('')
watch(currentRecord, () => { copied.value = '' })
async function copyRecord() {
  const snapshot = currentRecord.value
  try { await navigator.clipboard.writeText(snapshot); copied.value = currentRecord.value === snapshot ? '已复制当前记录' : '已复制点击时的记录，条件已改变' }
  catch { copied.value = '无法访问剪贴板，请展开记录后手动复制' }
}
</script>

<template>
  <section class="video-lab" :data-video-mode="mode" :aria-labelledby="uid + '-title'">
    <header><span class="kicker">{{ title[0] }}</span><span class="scope-tag">可核对的教学算例</span></header>
    <h3 :id="uid + '-title'">{{ title[1] }}</h3>

    <template v-if="mode === 'sampling'">
      <p>这七张示意图对应作者时间表。点一张图可把单点请求移到它的PTS；边框中的槽数说明均匀抽样重复选了几次。</p>
      <p class="scroll-help">胶片和宽表可左右滑动，聚焦后也可用左右方向键查看。</p>
      <div class="scroll reel" tabindex="0" aria-label="七个源帧的示意图与选中次数">
        <div class="filmstrip">
          <button v-for="frame in line.frames" :key="frame.id" type="button" :class="{ sampled:selectedCount(frame.id)>0, pointed:single.frame_id===frame.id }"
            :aria-pressed="single.frame_id===frame.id" :aria-label="frame.id + '，' + ms(frame.time) + '毫秒，蓝卡在' + cardNames[frame.state.card] + '，灯' + (frame.state.lamp_on?'亮':'灭') + '；设为单点请求'" @click="queryMs = Math.round(fractionNumber(frame.time)*1000)">
            <span class="frame-head"><b>{{ frame.id }}</b><small>{{ selectedCount(frame.id) }}槽</small></span>
            <svg viewBox="0 0 96 64" aria-hidden="true" focusable="false"><rect x="1" y="1" width="94" height="62" rx="3" class="scene-bg"/><rect x="34" y="27" width="28" height="23" fill="none" class="scene-slot"/><circle cx="78" cy="13" r="6" :class="frame.state.lamp_on?'lamp-on':'lamp-off'"/><rect :x="cardX[frame.state.card]" y="32" width="20" height="13" rx="2" class="blue-card"/><path :d="'M'+(cardX[frame.state.card]+4)+' 36h12m-12 4h8'" class="card-lines"/></svg>
            <span>{{ ms(frame.time) }} ms</span><small>灯{{ frame.state.lamp_on ? '亮' : '灭' }} · {{ cardNames[frame.state.card] }}</small>
          </button>
        </div>
      </div>
      <div class="controls">
        <label :for="uid+'-policy'">选择政策<select :id="uid+'-policy'" v-model="policy"><option value="nearest_pts">最近PTS（允许较晚帧）</option><option value="causal_previous">最近已有PTS</option><option value="hold_interval">已知显示区间覆盖</option></select></label>
        <label :for="uid+'-profile'">时间资料<select :id="uid+'-profile'" v-model="profile"><option value="complete">原表：持续时间齐全</option><option value="gap">F3只持续40ms，留下缺口</option><option value="unknown">F6持续时间未知</option></select></label>
        <label :for="uid+'-tolerance'">最大时间误差<select :id="uid+'-tolerance'" v-model="tolerance" :disabled="policy==='hold_interval'"><option value="none">不限制</option><option value="40">40ms（含边界）</option><option value="50">50ms（含边界）</option><option value="80">80ms（含边界）</option></select></label>
      </div>
      <label :for="uid+'-slots'">均匀请求 {{ slots }} 个槽<input :id="uid+'-slots'" v-model.number="slots" type="range" min="1" max="16" step="1" :disabled="noRequests"></label>
      <div class="button-row"><button type="button" @click="samplingPreset(4)">原例4槽</button><button type="button" @click="samplingPreset(8)">增加到8槽</button><button type="button" @click="samplingPreset(8,'50')">8槽 · 50ms容差</button></div>
      <label class="check"><input v-model="noRequests" type="checkbox">不发出请求，观察空分母</label>
      <div class="stats" aria-live="polite"><div><small>成功槽 / 请求槽</small><strong>{{ samples.successes }} / {{ samples.query_count }}</strong><span>{{ percent(samples.success_fraction) }}</span></div><div><small>唯一源帧 / 唯一内容</small><strong>{{ samples.unique_frames }} / {{ samples.unique_contents }}</strong></div><div><small>所选帧中的闪灯</small><strong>{{ samples.lamp_evidence==='observed'?'有证据':'未观察到' }}</strong></div></div>
      <div class="scroll" tabindex="0" aria-label="每个请求槽的精确时间、帧与误差"><table><thead><tr><th>槽</th><th>请求 ms</th><th>选中帧</th><th>源PTS−请求 ms</th><th>结果</th></tr></thead><tbody><tr v-for="(row,i) in samples.records" :key="i"><th>{{ i }}</th><td>{{ ms(row.query) }}</td><td>{{ row.frame_id ?? '空' }}</td><td>{{ row.signed_error===null?'—':ms(row.signed_error) }}</td><td>{{ statuses[row.status] }}<span v-if="row.future" class="pill">晚于请求</span></td></tr><tr v-if="!samples.records.length"><td colspan="5">没有请求，成功比例未定义。</td></tr></tbody></table></div>
      <label :for="uid+'-query'">再单独查看 {{ queryMs }}ms<input :id="uid+'-query'" v-model.number="queryMs" type="range" min="0" max="520" step="5"></label>
      <div class="time-axis" aria-hidden="true"><span v-for="(frame,i) in line.frames" :key="frame.id" :class="{ 'lit-span':frame.state.lamp_on, uncertain:frame.duration===null }" :style="timelineStyle(frame,i)">{{ frame.id }}</span><i :style="{ left:Math.min(99.7,queryMs/520*100)+'%' }"></i></div>
      <p class="axis-caption">0ms <span>520ms · 右端不包含</span></p>
      <p class="callout" aria-live="polite">单点结果：<b>{{ statuses[single.status] }}</b><span v-if="single.frame_id">，{{ single.frame_id }}，有符号误差{{ ms(single.signed_error) }}ms。</span><span v-else-if="single.candidate">；候选{{ single.candidate.frame_id }}相差{{ ms(single.candidate.abs_error) }}ms，未送入所选帧。</span><span v-if="single.future">它在请求时间之后。</span></p>
      <p v-if="profile==='unknown'">斜线仅标出末帧起点之后的待查范围，不代表已知持续时间。保持区间政策不会把声明终点补成帧时长。</p>
      <p>未观察到闪灯不等于原视频没有闪灯。上述因果政策仅检查PTS，在线系统还需确认帧已经实际到达并可用。</p>
    </template>

    <template v-else-if="mode === 'alignment'">
      <p>视频从1秒开始，亮灯在第3帧（25fps）；声音信号位于第8160个样本（48kHz）。先改变音轨原点，再决定怎样归零。</p>
      <label :for="uid+'-audio-start'">音频原起点 {{ audioStartMs }}ms<input :id="uid+'-audio-start'" v-model.number="audioStartMs" type="range" min="900" max="1050" step="5"></label>
      <div class="controls"><label :for="uid+'-clock-policy'">参考系<select :id="uid+'-clock-policy'" v-model="clockPolicy"><option value="shared">两轨减同一个公共起点</option><option value="independent">分别减各自起点</option></select></label><label :for="uid+'-origin'">公共起点 {{ originMs }}ms<input :id="uid+'-origin'" v-model.number="originMs" type="range" min="950" max="1200" step="10" :disabled="clockPolicy==='independent'"></label></div>
      <div class="button-row"><button type="button" @click="clockPreset('shared')">共同减1秒</button><button type="button" @click="clockPreset('independent')">各自归零</button><button type="button" @click="clockPreset('crop')">共同减1.10秒</button></div>
      <div class="clock-chart" role="img" :aria-label="'换算后灯在'+ms(clock.video)+'毫秒，信号在'+ms(clock.audio)+'毫秒'">
        <div v-for="(label,i) in ['视频亮灯','声音信号']" :key="label" class="clock-row"><b>{{ label }}</b><div class="clock-track"><i class="zero-line" :style="{left:clockPlot.zero+'%'}"></i><span class="event-dot" :class="{ sound:i===1 }" :style="{left:clockPlot.positions[i]+'%'}"></span></div><strong>{{ ms(i?clock.audio:clock.video) }}ms</strong></div>
        <small>竖线是当前坐标0；各自归零时，这两条0对应不同原媒体时刻。</small>
      </div>
      <div class="stats" aria-live="polite"><div><small>原本信号−灯</small><strong>{{ ms(clock.original_difference) }}ms</strong></div><div><small>换算后信号−灯</small><strong>{{ ms(clock.difference) }}ms</strong></div><div><small>归零额外引入</small><strong>{{ ms(clock.introduced_shift) }}ms</strong></div></div>
      <div class="scroll" tabindex="0" aria-label="原媒体时刻与减掉的参考起点"><table><thead><tr><th>事件</th><th>原媒体秒</th><th>减去的秒</th><th>新坐标秒</th></tr></thead><tbody><tr><th>灯亮</th><td>{{ clock.video_media }}</td><td>{{ clock.video_reference }}</td><td>{{ clock.video }}</td></tr><tr><th>信号</th><td>{{ clock.audio_media }}</td><td>{{ clock.audio_reference }}</td><td>{{ clock.audio }}</td></tr></tbody></table></div>
      <p class="callout">公共平移保持原时间差，即使出现负坐标也不矛盾。分别归零可能引入新的差；音频起点950ms的两个预设对应B04/B05保存的事件坐标。</p>
      <p>这里换算时间，没有重新裁剪像素或声音。共同减1.10秒得到0.02秒，可与B06对应起点核对，不能据此推断未计算的末帧持续时间。</p>
    </template>

    <template v-else-if="mode === 'layout'">
      <p>固定每帧64×96、空间patch16。点选一个空间格，看它在不同时间组和序列索引中的位置；这里计算排列，不执行模型前向。</p>
      <div class="controls"><label :for="uid+'-model'">模型路线<select :id="uid+'-model'" v-model="modelKind"><option value="timesformer">TimeSformer：空间格后接时间</option><option value="videomae">VideoMAE：时间块后接空间</option><option value="qwen">Qwen3-VL：时间块内2×2合并</option></select></label><label :for="uid+'-frame-count'">输入帧数<select :id="uid+'-frame-count'" v-model.number="layoutFrames"><option v-for="n in [2,4,8,16]" :key="n" :value="n">{{ n }}帧</option></select></label></div>
      <label v-if="modelKind==='videomae'" :for="uid+'-mask'">tube mask设定<select :id="uid+'-mask'" v-model.number="maskPercent"><option v-for="n in [50,75,90,95,100]" :key="n" :value="n">{{ n }}%</option></select></label>
      <div class="layout-board"><div><span class="board-label">空间网格 · 4行 × 6列</span><div class="patch-grid"><button v-for="n in 24" :key="n" type="button" :class="{ related:isRelated(n-1),masked:layout.mask_spatial?.[n-1] }" :aria-pressed="patch===n-1" :aria-label="'空间格'+(n-1)+'，第'+Math.floor((n-1)/6)+'行、第'+((n-1)%6)+'列'+(layout.mask_spatial?.[n-1]?'，被遮挡':'')" @click="patch=n-1">{{ n-1 }}</button></div></div>
        <div class="layout-summary"><b>{{ modelNames[modelKind] }}</b><p>一个局部块覆盖{{ layout.temporal_patch }}张输入帧，含{{ layout.scalars_per_patch }}个RGB标量。</p><p v-if="modelKind==='timesformer'">视觉顺序是 n×T+t；CLS另占一个位置，不在下表的视觉索引里。</p><p v-else-if="modelKind==='videomae'">视觉顺序是时间块、高、宽。斜线mask沿时间重复；本图按编号排列，实际训练会随机打乱空间选择。</p><p v-else>选中格所在的2×2空间块共同合成一个语言视觉位置。两帧一组与空间四块合并分别计数。</p></div></div>
      <div class="stats" aria-live="polite"><div><small>投影后的原始视觉位置</small><strong>{{ layout.raw_tokens }}</strong></div><div v-if="modelKind==='qwen'"><small>语言视觉位置</small><strong>{{ layout.language_visual_tokens }}</strong></div><div v-else-if="modelKind==='timesformer'"><small>再加CLS后的序列</small><strong>{{ layout.raw_tokens+1 }}</strong></div><div v-else><small>可见 / 遮挡</small><strong>{{ layout.visible_tokens }} / {{ layout.masked_tokens }}</strong></div></div>
      <p v-if="modelKind==='videomae' && !layout.visible_tokens" class="callout">可见位置为0，是退化条件。排得出长度不代表原模型能完成有效训练。</p>
      <div class="scroll" tabindex="0" aria-label="选中空间格或合并组在各时间位置的索引"><table><thead><tr><th>视觉序列索引</th><th>输入帧/时间块</th><th>行、列</th><th>去向</th></tr></thead><tbody><tr v-for="row in focusRows" :key="row.index"><td>{{ row.index }}</td><td>{{ row.t }}</td><td>{{ row.h }}, {{ row.w }}</td><td>{{ modelKind==='qwen'?'语言位置 '+row.group:modelKind==='timesformer'?'同空间格跨帧':layout.mask_spatial[row.h*6+row.w]?'重建目标':'编码器可见' }}</td></tr></tbody></table></div>
      <p>这些输入序号不包含原视频的秒数；隐藏宽度、时间文字和聊天token也没有计入这里的视觉位置数。</p>
    </template>

    <template v-else-if="mode === 'budget'">
      <p>采用固定2B配置：语言28层、8个KV头、头宽128。只算视觉位置与完整2字节KV，不计权重、激活或工作区。</p>
      <div class="controls"><label :for="uid+'-budget-frames'">采样帧数<select :id="uid+'-budget-frames'" v-model.number="budgetFrames"><option v-for="n in [7,8,32,128,512,2048,7200]" :key="n" :value="n">{{ n }}</option></select></label><label :for="uid+'-size'">每帧高 × 宽<select :id="uid+'-size'" v-model.number="side"><option v-for="n in [224,448,896]" :key="n" :value="n">{{ n }} × {{ n }}</option></select></label><label :for="uid+'-batch'">同长请求数<select :id="uid+'-batch'" v-model.number="batch"><option v-for="n in [1,2,4,8]" :key="n" :value="n">{{ n }}</option></select></label></div>
      <div class="controls"><label :for="uid+'-text-tokens'">文字与其他标记 {{ textTokens }} token<input :id="uid+'-text-tokens'" v-model.number="textTokens" type="range" min="0" max="8192" step="256"></label><label :for="uid+'-output-tokens'">生成预留 {{ outputTokens }} token<input :id="uid+'-output-tokens'" v-model.number="outputTokens" type="range" min="0" max="8192" step="256"></label></div>
      <div class="budget-line" :class="{over:!budget.fits_budget}" role="img" :aria-label="'单请求计划长度'+budget.planned_sequence+'，配置预算'+budget.context_budget"><span :style="{width:Math.min(100,budget.planned_sequence/budget.context_budget*100)+'%'}"></span></div>
      <div class="stats" aria-live="polite"><div><small>视觉位置</small><strong>{{ budget.visual_tokens.toLocaleString('zh-CN') }}</strong><span>{{ budget.time_groups }}时间组</span></div><div><small>单请求计划长度</small><strong>{{ budget.planned_sequence.toLocaleString('zh-CN') }}</strong><span>含生成预留</span></div><div><small>{{ batch }}请求的理论KV</small><strong>{{ decimal(budget.KV_GiB,3) }}GiB</strong></div></div>
      <p class="callout">{{ budget.fits_budget?'在所选配置预算内，还余'+budget.remaining+'个位置。':'超出所选配置预算'+(-budget.remaining)+'个位置。' }} 这不是已经测得的可运行长度或显存峰值。</p>
      <p v-if="budget.padded_frames!==budget.frames">奇数帧按末帧复制补至{{ budget.padded_frames }}，复制没有增加新的源画面。</p>
      <p>每请求每token的KV项为{{ budget.KV_bytes_per_token_per_request }}字节。实际文字长度须由处理器取得；此处滑块只是指定预算条件。batch增加总缓存，不扩大单请求的上下文范围。</p>
    </template>

    <template v-else-if="mode === 'denominator'">
      <p v-if="!allUnparsed">固定900题、300题正确，只把原来600条错误回答中的一部分改成无法解析。答对数量保持不变。</p><p v-else>另看一组全空解析结果：900题都没有可用选项，正确数也为0。</p>
      <div class="button-row"><button type="button" @click="scorePreset('complete')">900条可解析</button><button type="button" @click="scorePreset('partial')">600条不可解析</button><button type="button" @click="scorePreset('empty')">全部不可解析</button></div>
      <label v-if="!allUnparsed" :for="uid+'-invalid'">改为不可解析的错误回答 {{ invalidCount }}条<input :id="uid+'-invalid'" v-model.number="invalidCount" type="range" min="0" max="600" step="100"></label>
      <div class="denominator-strip" role="img" :aria-label="score.correct+'条正确、'+(score.parsed-score.correct)+'条解析后错误、'+score.unparseable_or_missing+'条不可解析'"><span class="correct-part" :style="{width:score.correct/9+'%'}"></span><span class="wrong-part" :style="{width:(score.parsed-score.correct)/9+'%'}"></span><span class="missing-part" :style="{width:score.unparseable_or_missing/9+'%'}"></span></div>
      <p class="legend">正确 {{ score.correct }} · 解析后错误 {{ score.parsed-score.correct }} · 不可解析 {{ score.unparseable_or_missing }}</p>
      <div class="stats" aria-live="polite"><div><small>全题正确率 C/N</small><strong>{{ percent(score.full_accuracy) }}</strong></div><div><small>解析覆盖率 P/N</small><strong>{{ percent(score.parse_coverage) }}</strong></div><div><small>可解析子集 C/P</small><strong>{{ percent(score.conditional_accuracy) }}</strong></div></div>
      <p class="callout">{{ allUnparsed?'空子集上的条件准确率未定义；旧脚本打印0.0%只是其处理分支。':'仅删除失败分母就能抬高C/P，但没有多答对一道题。' }}</p>
      <label :for="uid+'-response'">再看解析器读到什么<textarea :id="uid+'-response'" v-model="response" rows="2" maxlength="300"></textarea></label>
      <div class="button-row"><button v-for="text in ['A','Best answer: D','After reviewing, I choose D.','a']" :key="text" type="button" @click="response=text">{{ text }}</button></div>
      <div class="stats" aria-live="polite"><div><small>本书严格单选项规则</small><strong>{{ strictAnswer ?? '格式不符' }}</strong></div><div><small>旧脚本保存过的同条观察</small><strong>{{ oldParse ? oldParse.actual || '空结果' : '未收录' }}</strong></div></div>
      <p>旧脚本一栏只读取保存的九个字符串观察，未收录时不推测其输出。两个规则都不是在判断视频答案是否符合事实。</p>
    </template>

    <template v-else-if="mode === 'metrics'">
      <p>先固定真值[2,6)秒，移动预测边界。区间长度必须为正，零长或倒置不会被当成完美重合。</p>
      <div class="controls"><label :for="uid+'-start'">预测起点 {{ startMs/1000 }}秒<input :id="uid+'-start'" v-model.number="startMs" type="range" min="0" max="12000" step="250"></label><label :for="uid+'-end'">预测终点 {{ endMs/1000 }}秒<input :id="uid+'-end'" v-model.number="endMs" type="range" min="0" max="12000" step="250"></label></div>
      <div class="interval-chart" aria-hidden="true"><div><b>真值</b><div class="interval-track"><span class="gold-span" :style="intervalStyle(2,6)"></span></div></div><div><b>预测</b><div class="interval-track"><span class="prediction-span" :style="intervalStyle(startMs/1000,endMs/1000)"></span></div></div><div><b>交集</b><div class="interval-track"><span v-if="metric.status==='valid'" class="overlap-span" :style="intersectionStyle"></span></div></div></div>
      <p class="axis-caption">0秒 <span>12秒</span></p>
      <div class="stats" aria-live="polite"><div><small>时间交并比</small><strong>{{ metric.iou===null?'无效区间':decimal(metric.iou) }}</strong><span>{{ metric.iou ?? '不填写数值0' }}</span></div><div><small>起点 / 终点偏差</small><strong>{{ metric.status==='valid'?decimal(metric.start_error)+' / '+decimal(metric.end_error):'—' }}</strong><span>秒 · 正数为偏晚</span></div></div>
      <hr><p><b>再看三个独立查询。</b>排名已经固定，第三条没有候选，也保留在总分母3中。</p>
      <div class="controls"><label :for="uid+'-threshold'">评价门槛 {{ thresholdPercent }}%<input :id="uid+'-threshold'" v-model.number="thresholdPercent" type="range" min="10" max="90" step="5"></label><label :for="uid+'-k'">检查前K个<select :id="uid+'-k'" v-model.number="topK"><option :value="1">K=1</option><option :value="2">K=2</option></select></label></div>
      <label class="check"><input v-model="strictThreshold" type="checkbox">改用严格大于；默认达到门槛（≥）即命中</label>
      <div class="scroll" tabindex="0" aria-label="三个查询的候选重叠和命中结果"><table><thead><tr><th>查询</th><th>已检查候选的tIoU</th><th>命中</th></tr></thead><tbody><tr v-for="row in recall.queries" :key="row.id"><th>{{ row.id }}</th><td>{{ row.ious.length?row.ious.map(x=>x??'无效').join('、'):'无候选' }}</td><td>{{ row.hit?'是':'否' }}</td></tr></tbody></table></div>
      <p class="callout" aria-live="polite">R@{{ topK }} = {{ recall.correct }}/{{ recall.total }} = {{ percent(recall.recall) }}。一个查询有多个命中也只计一次。</p>
      <hr><p><b>另一个NMS反例：</b>真值[10,21)，候选0为[5,16)、分数0.9；候选1为[10,21)、分数0.8，两者重叠3/8。</p>
      <label class="check"><input v-model="coupled" type="checkbox">NMS门槛跟随评价门槛−0.05；取消后固定为0.35</label>
      <div class="button-row"><button type="button" @click="thresholdPercent=40;coupled=true">评价0.4 · NMS0.35</button><button type="button" @click="thresholdPercent=50;coupled=true">评价0.5 · NMS0.45</button></div>
      <p class="callout" aria-live="polite">NMS门槛 {{ decimal(nms.nms_threshold) }}，保留候选 {{ nms.keep.join('、') }}。这条查询按≥门槛的R@2检查：<b>{{ nms.hit?'命中':'未命中' }}</b>。</p>
      <p>提高评价门槛却更容易命中，发生在候选集合也改变的例子里。上面的严格比较开关只用于三查询表，不改这条固定≥合同。</p>
    </template>

    <template v-else>
      <p>给定两rank、各两个微批，每项平均梯度依次为2、2、−1、2。改变有效目标数，观察如何形成一次更新；这里无动量、无梯度裁剪。</p>
      <div class="button-row"><button type="button" @click="trainingPreset('original')">练习6原例</button><button type="button" @click="trainingPreset('equal')">每微批同样多</button><button type="button" @click="trainingPreset('empty')">全空窗口</button></div>
      <div class="scroll" tabindex="0" aria-label="各rank和微批的目标数量及给定梯度"><table><thead><tr><th>rank / 微批</th><th>有效目标数</th><th>每项平均梯度</th><th>梯度和</th></tr></thead><tbody><template v-for="(row,r) in counts" :key="r"><tr v-for="(_n,m) in row" :key="r+'-'+m"><th>{{ r }} / {{ m }}</th><td><select :id="uid+'-count-'+r+'-'+m" v-model.number="counts[r][m]" :aria-label="'rank'+r+'微批'+m+'的有效目标数'"><option v-for="n in 9" :key="n" :value="n-1">{{ n-1 }}</option></select></td><td>{{ means[r][m] }}</td><td>{{ gradient.ranks[r].micros[m].gradient_sum }}</td></tr></template></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>全局有效数 N</small><strong>{{ gradient.valid_count }}</strong></div><div><small>正确的全局平均梯度</small><strong>{{ decimal(gradient.global_mean) }}</strong><span>{{ gradient.gradient_sum }} / {{ gradient.valid_count }}</span></div><div><small>各非空rank等权平均</small><strong>{{ decimal(gradient.mean_of_nonempty_ranks) }}</strong></div></div>
      <p class="callout" aria-live="polite" v-if="gradient.action==='update'">每个微批的梯度和乘 R/N = 2/{{ gradient.valid_count }}；两rank累积后分别为[{{ gradient.rank_scaled_sums.join('、') }}]，再由DDP平均。若又除累积次数2，就错成{{ decimal(gradient.extra_division) }}。</p><p class="callout" v-else aria-live="polite">有效分母为0，平均梯度未定义，不进行参数更新。</p>
      <p>从w=0出发，学习率0.1，本次参数变为 <b>{{ gradient.weight_after===null?'不更新':decimal(gradient.weight_after) }}</b>。给定梯度的算术不验证真实模型反向、集合通信或恢复；空rank的参与也需要实际训练代码保证。</p>
    </template>

    <footer><span>可复制精确输入、当前计算和来源身份。</span><button type="button" @click="copyRecord">复制当前记录</button><span role="status">{{ copied }}</span></footer>
    <details class="raw-record"><summary>展开当前条件与完整记录</summary><pre tabindex="0" :aria-label="title[1]+'的JSON记录'">{{ currentRecord }}</pre></details>
  </section>
</template>

<style scoped>
.video-lab{--ink:var(--vp-c-brand-1);--wash:var(--vp-c-brand-soft);--amber:#98621d;--amber-wash:rgba(152,98,29,.10);border:1px solid var(--vp-c-divider);border-top:4px solid var(--ink);border-radius:8px;background:var(--vp-c-bg-soft);padding:26px;margin:34px 0;min-width:0;max-width:100%}
header{display:flex;align-items:center;justify-content:space-between;gap:12px}.kicker{font:600 12px/1.5 var(--vp-font-family-mono);letter-spacing:.06em;color:var(--ink)}.scope-tag{font-size:11px;color:var(--vp-c-text-2);text-align:right}.video-lab h3{margin:12px 0 18px;font-size:24px;line-height:1.5;border:0}.video-lab p{font-size:14px;line-height:1.9;margin:14px 0}.video-lab small{font-size:12px;color:var(--vp-c-text-2)}
label{display:flex;flex-direction:column;gap:8px;font-size:14px;font-weight:600;margin:14px 0}.controls{display:flex;flex-wrap:wrap;gap:14px;align-items:end}.controls>label{flex:1 1 180px;min-width:0}.check{flex-direction:row;align-items:center;font-weight:500;gap:9px}.check input{width:18px;height:18px;flex:none;accent-color:var(--ink)}input[type=range]{width:100%;min-height:34px;accent-color:var(--ink)}select,button,textarea{font:inherit;min-height:44px;border:1px solid var(--vp-c-divider);border-radius:5px;background:var(--vp-c-bg);color:var(--vp-c-text-1);padding:8px 11px}select,textarea{width:100%;min-width:0}textarea{resize:vertical;line-height:1.6}button{cursor:pointer;font-size:13px;transition:background-color .12s}button:hover{background:var(--wash);border-color:var(--ink)}:is(button,input,select,textarea,summary,[tabindex]):focus-visible{outline:3px solid var(--ink);outline-offset:3px}input:disabled,select:disabled{opacity:.55;cursor:not-allowed}.button-row{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:17px;margin:23px 0}.stats>div{display:flex;flex-direction:column;gap:6px;border-left:3px solid var(--ink);padding-left:12px;min-width:0}.stats strong{font:600 23px/1.4 var(--vp-font-family-mono);overflow-wrap:anywhere}.stats span{font:calc(var(--ev-table-unit) * 12)/1.6 var(--vp-font-family-mono);color:var(--vp-c-text-2)}.video-lab .callout{background:var(--vp-c-bg);border-left:3px solid var(--ink);padding:12px 14px;overflow-wrap:anywhere}.pill{display:inline-block;border:1px solid var(--amber);color:var(--amber);font-size:calc(var(--ev-table-unit) * 11);margin-left:7px;padding:1px 5px;border-radius:3px}
.scroll{overflow-x:auto;max-width:100%;min-width:0;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);border-radius:5px;margin:16px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 13);border-collapse:collapse}.scroll :is(td,th){padding:10px 12px;border:0;border-bottom:1px solid var(--vp-c-divider);text-align:left;font-variant-numeric:tabular-nums}.scroll th{font-weight:600}.scroll select{width:72px}.video-lab .scroll-help{font-size:12px;color:var(--vp-c-text-2);margin-bottom:-6px}
.reel{padding:12px 6px;border-top:3px double var(--vp-c-divider);border-bottom:3px double var(--vp-c-divider)}.filmstrip{display:flex;gap:8px;width:max-content;padding:2px}.filmstrip button{width:112px;display:flex;flex-direction:column;align-items:stretch;gap:6px;text-align:center;padding:8px 6px;border-width:2px}.filmstrip button.sampled{border-color:var(--ink)}.filmstrip button.pointed{outline:2px solid var(--vp-c-text-1);outline-offset:1px}.filmstrip svg{width:96px;height:64px;margin:auto}.frame-head{display:flex;align-items:center;justify-content:space-between;font-family:var(--vp-font-family-mono)}.scene-bg{fill:var(--vp-c-bg-soft);stroke:var(--vp-c-divider)}.scene-slot{stroke:var(--vp-c-text-2);stroke-width:1.5}.blue-card{fill:#287ad1}.card-lines{stroke:#d8ecff;stroke-width:1.2;fill:none}.lamp-on{fill:#55bc4e;stroke:#275f24;stroke-width:2}.lamp-off{fill:var(--vp-c-divider);stroke:var(--vp-c-text-3);stroke-width:2}
.time-axis{position:relative;height:30px;background:var(--vp-c-bg);outline:1px solid var(--vp-c-divider);margin-top:18px;overflow:hidden}.time-axis>span{position:absolute;top:4px;height:22px;background:var(--vp-c-divider);border-right:1px solid var(--vp-c-bg);text-align:center;font:calc(var(--ev-table-unit) * 11)/calc(var(--ev-table-unit) * 22) var(--vp-font-family-mono);color:var(--vp-c-text-1);overflow:hidden}.time-axis>.lit-span{background:var(--ink);color:var(--vp-c-bg)}.time-axis>.uncertain{background:repeating-linear-gradient(45deg,var(--vp-c-bg),var(--vp-c-bg) 3px,var(--vp-c-divider) 3px,var(--vp-c-divider) 6px)}.time-axis>i{position:absolute;top:0;height:30px;border-left:3px solid var(--amber);pointer-events:none}.video-lab .axis-caption{display:flex;justify-content:space-between;font:11px/1.7 var(--vp-font-family-mono);color:var(--vp-c-text-2);margin:7px 0}
.clock-chart,.interval-chart{padding:16px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:5px;margin:20px 0 8px}.clock-row{display:grid;grid-template-columns:72px 1fr 82px;gap:12px;align-items:center;margin:18px 0;font-size:13px}.clock-row strong{font-family:var(--vp-font-family-mono);text-align:right}.clock-track{height:25px;position:relative;background:var(--vp-c-bg-soft);border-bottom:1px solid var(--vp-c-divider)}.zero-line{position:absolute;height:28px;border-left:1px dashed var(--vp-c-text-2);top:-2px}.event-dot{position:absolute;transform:translateX(-50%);width:15px;height:15px;top:5px;background:var(--ink);border:2px solid var(--vp-c-bg);border-radius:50%}.event-dot.sound{border-radius:2px;background:var(--amber)}
.layout-board{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:22px;align-items:start;margin:20px 0}.board-label{display:block;font-size:12px;color:var(--vp-c-text-2);margin-bottom:12px}.patch-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:4px}.patch-grid button{padding:5px 0;min-width:0;min-height:44px;font:13px var(--vp-font-family-mono)}.patch-grid button.related{background:var(--wash);border-color:var(--ink)}.patch-grid button[aria-pressed=true]{outline:2px solid var(--ink);outline-offset:-4px;font-weight:700}.patch-grid button.masked{background-image:repeating-linear-gradient(45deg,transparent,transparent 5px,var(--vp-c-divider) 5px,var(--vp-c-divider) 6px)}.layout-summary{border-left:2px solid var(--vp-c-divider);padding-left:16px}.layout-summary>b{font-size:16px}.layout-summary p{font-size:13px;margin:8px 0}
.budget-line,.denominator-strip{display:flex;height:20px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);margin:24px 0 12px;overflow:hidden}.budget-line>span{display:block;background:var(--ink)}.budget-line.over>span{background:repeating-linear-gradient(45deg,var(--amber),var(--amber) 6px,var(--amber-wash) 6px,var(--amber-wash) 10px)}.denominator-strip>span{height:100%}.correct-part{background:var(--ink)}.wrong-part{background:var(--amber)}.missing-part{background:repeating-linear-gradient(45deg,var(--vp-c-divider),var(--vp-c-divider) 3px,var(--vp-c-bg) 3px,var(--vp-c-bg) 6px)}.video-lab .legend{font-size:12px;color:var(--vp-c-text-2)}
.interval-chart>div{display:grid;grid-template-columns:42px 1fr;gap:10px;align-items:center;margin:14px 0;font-size:12px}.interval-track{position:relative;height:22px;background:var(--vp-c-bg-soft);outline:1px solid var(--vp-c-divider)}.interval-track>span{position:absolute;height:22px;top:0}.gold-span{background:var(--vp-c-text-3)}.prediction-span{background:var(--amber)}.overlap-span{background:var(--ink)}hr{border:0;border-top:1px solid var(--vp-c-divider);margin:24px 0}
footer{display:flex;gap:12px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--vp-c-divider);padding-top:16px;margin-top:24px;font-size:12px;color:var(--vp-c-text-2)}footer>span:first-child{flex:1 1 210px}details{font-size:13px;margin-top:12px}summary{min-height:44px;padding:12px 0;cursor:pointer}.raw-record pre{white-space:pre;overflow:auto;max-height:300px;margin:10px 0 0;padding:14px;max-width:100%;font:12px/1.7 var(--vp-font-family-mono);background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:5px}
:global(.dark) .video-lab{--amber:#dcb273;--amber-wash:rgba(220,178,115,.14)}
@media(max-width:640px){.video-lab{padding:18px 12px}.video-lab h3{font-size:20px}.stats{grid-template-columns:1fr}.controls>label{flex-basis:100%}.layout-board{grid-template-columns:1fr}.layout-summary{border-left:0;border-top:2px solid var(--vp-c-divider);padding:12px 0 0}.clock-row{grid-template-columns:58px 1fr 68px;gap:7px;font-size:12px}.clock-chart{padding:10px}.scroll :is(td,th){padding:9px}.scope-tag{max-width:105px}.patch-grid button{min-height:44px}}
@media(prefers-reduced-motion:reduce){button{transition:none}}
</style>
