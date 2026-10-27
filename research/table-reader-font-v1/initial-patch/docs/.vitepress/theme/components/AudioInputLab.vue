<script setup>
import { computed, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import saved from '../data/audio-input-examples.json'
import { frameGeometry, windowBounds, windowValid, maskGeometry, toyMel, residualQuantize, fixedWidthRate, authoredAttention } from '../utils/audio-inputs.mjs'

const props = defineProps({ mode: { type: String, default: 'timing' } })
const headings = {
  timing: ['01 / 样本与时钟', '样本不变，时间标签换了'],
  resample: ['02 / 采样与折回', '同样是16 kHz，保留下来的声音不同'],
  channels: ['03 / 两个声道', '左右都有起伏，平均后可以是零'],
  windows: ['04 / 窗口在移动', '一个窗口有多宽，一秒又有几帧'],
  mel: ['05 / 从功率到特征', '把两行频带计算一步一步展开'],
  codec: ['06 / 码本、位置与字节', '整数编号怎样补上残差'],
  masks: ['07 / 哪些位置参与计算', '长度、key和分母分别决定什么'],
  trace: ['08 / 沿着记录回看', '同一个shape，仍要保留各自来处'],
}
const mode = computed(() => headings[props.mode] ? props.mode : 'timing')
const uid = useId()
const id = suffix => 'audio-' + uid + '-' + suffix
const fmt = (value, digits = 4) => Math.abs(value) > 0 && Math.abs(value) < 1e-4 ? value.toExponential(2) : Number(value.toFixed(digits)).toString()
const pair = values => '[' + values.map(v => fmt(v)).join(', ') + ']'
const wavePoints = values => values.map((value, i) => (40 + i / Math.max(1, values.length - 1) * 600) + ',' + (90 - value * 110)).join(' ')
const channel = (audio, n = 0) => audio.preview_samples.map(row => row[n])
const audioUrl = key => withBase(saved.audio[key].url)
const stopOtherAudio = event => {
  for (const audio of document.querySelectorAll('.audio-input-lab audio')) if (audio !== event.target) audio.pause()
}

const timingKey = ref('tone_1k_16k')
const timing = computed(() => saved.audio[timingKey.value])
const timingPeak = computed(() => saved.timing.peak_hz[timingKey.value === 'tone_1k_16k' ? 0 : 1])
const samePayload = saved.audio.tone_1k_16k.payload_sha256 === saved.audio.relabel_8k.payload_sha256
const resampleView = ref('filter'), resampleChoice = ref('naive'), aliasChoice = ref('alias_5k_8k')
const resampleKeys = { source: ['R03_source_48k', 'R03_input_48k'], naive: ['R03_naive_16k', 'R03_naive_16k'], filtered: ['R03_filtered_16k', 'R03_filtered_16k'] }
const selectedResample = computed(() => ({
  audioKey: resampleKeys[resampleChoice.value][0],
  clip: saved.resample.clips[resampleKeys[resampleChoice.value][1]],
}))
const channelPolicy = ref('stereo')
const stereo = saved.audio.stereo_opposed
const channelLines = computed(() => channelPolicy.value === 'stereo'
  ? [{ label: '左声道', kind: 'primary', values: channel(stereo, 0) }, { label: '右声道', kind: 'secondary', values: channel(stereo, 1) }]
  : [{ label: '左声道参照', kind: 'faint', values: channel(stereo, 0) }, { label: '右声道参照', kind: 'faint', values: channel(stereo, 1) },
    { label: '等权平均', kind: 'primary', values: stereo.preview_samples.map(row => (row[0] + row[1]) / 2) }])

const windowSamples = ref(16000), protocol = ref('whisper'), windowIndex = ref(99)
const geometry = computed(() => frameGeometry(windowSamples.value, protocol.value))
watch(geometry, g => { windowIndex.value = Math.min(windowIndex.value, g.frames - 1) })
const bounds = computed(() => windowBounds(windowIndex.value, geometry.value.centered))
const windowPlot = computed(() => {
  const b = bounds.value, lo = b.start - 200, hi = b.stop + 200
  const realStart = Math.max(0, lo), realStop = Math.min(windowSamples.value, hi)
  return { lo, hi, x: 40 + (realStart - lo) / 800 * 600, width: Math.max(0, realStop - realStart) / 800 * 600 }
})
const melPreset = ref('unit')
const melPresets = {
  unit: { label: '前两格0，后两格1', powers: [0, 0, 1, 1] },
  silence: { label: '四格全零', powers: [0, 0, 0, 0] },
  large: { label: '后两格改成100', powers: [0, 0, 100, 100] },
  exercise: { label: '练习里的强弱对照', powers: [1, 9, 0, 1e-12] },
}
const mel = computed(() => toyMel(melPresets[melPreset.value].powers))
const codecView = ref('rvq'), layers = ref(1), codecRate = ref(24000), codebooks = ref(2), containerKind = ref('24k')
const rvq = computed(() => residualQuantize(saved.codec.authored_target, saved.codec.authored_codebooks, layers.value))
const rateChoices = computed(() => codecRate.value === 24000 ? [2, 4, 8, 16, 32] : [2, 4, 8, 16])
watch(codecRate, () => { if (!rateChoices.value.includes(codebooks.value)) codebooks.value = 16 })
const rate = computed(() => fixedWidthRate(codecRate.value / 320, codebooks.value))
const container = computed(() => containerKind.value === '24k' ? saved.codec.container_24k : saved.codec.container_48k)
const coordinate = v => (40 + v[0] * 120) + ',' + (220 - v[1] * 80)
const rvqPath = computed(() => [[0, 0], ...rvq.value.steps.map(s => s.reconstruction)].map(coordinate).join(' '))
const masksView = ref('windows'), maskSamples = ref(16000), maskPolicy = ref('center'), maskIndex = ref(99)
const policyNames = { center: '中心在录音内', whole_window: '整个名义窗在录音内', overlap: '与录音有交集' }
const masks = computed(() => maskGeometry(maskSamples.value))
const maxMaskIndex = computed(() => Math.min(2999, Math.ceil(maskSamples.value / 160) + 4))
watch(maxMaskIndex, max => { maskIndex.value = Math.min(maskIndex.value, max) })
const maskBounds = computed(() => windowBounds(maskIndex.value))
const maskIndices = computed(() => Array.from({ length: 7 }, (_, i) => Math.max(0, maskIndex.value - 3) + i).filter(i => i < 3000))
const keyMask = ref(false), zeroQuery = ref(false), validDenominator = ref(false)
const attention = computed(() => authoredAttention({ keyMask: keyMask.value, zeroQuery: zeroQuery.value, validDenominator: validDenominator.value }))
const traceId = ref('R04_output_16001')
const trace = computed(() => saved.traces.find(t => t.id === traceId.value))
const traceNames = {
  R01_resampled_16k: '3 kHz音调：8k升到16k',
  R03_naive_16k: '混合音：直接抽点',
  R03_filtered_16k: '混合音：先滤波再降采样',
  R04_output_16001: '48001点：降采样后的尾端取整',
}
const sourceNotes = {
  timing: '实际保存的两个原创WAV；PCM载荷相同，文件采样率标签不同。折线连接开头64个样本。',
  resample: '图取已保存的浮点数组；播放器使用对应的PCM16文件。幅度拟合只覆盖输出320到15680之前的内部区间。',
  channels: '原创反相双声道与实际保存的等权下混；RMS来自完整材料，图只显示开头64点。',
  windows: '浏览器按本章400点窗、160点hop进行几何计数；这里不执行STFT或编码器。',
  mel: '作者2×4矩阵的浏览器算术，不能代替真实mel矩阵。真实Whisper资产的80/128两种矩阵已另行核对。',
  codec: 'RVQ是作者给定码本；码率按固定模型配置换算；容器字节来自作者整数的真实打包，不是神经codec输出。',
  masks: '窗口与卷积仅作几何标记；注意力使用作者标量。固定Whisper编码器没有接收这里任意mask的接口。',
  trace: '读取四份实际保存的重采样→前端结果及其身份；相同尺寸不证明相同信号或相同处理。',
}
const snapshot = computed(() => {
  if (mode.value === 'timing') return { kind: 'saved_WAV', ...timing.value, measured_peak_hz: timingPeak.value, same_pcm_payload: samePayload }
  if (mode.value === 'resample') return resampleView.value === 'alias'
    ? { kind: 'saved_alias_pair', selected: saved.audio[aliasChoice.value], measurements: saved.alias }
    : { kind: 'saved_resampling_output', selected: resampleChoice.value, clip: selectedResample.value.clip, measurements: saved.resample.observed }
  if (mode.value === 'channels') return { policy: channelPolicy.value, preview_lines: channelLines.value, saved_measurements: saved.channels }
  if (mode.value === 'windows') return { kind: 'authored_geometry', ...geometry.value, selected: bounds.value }
  if (mode.value === 'mel') return { kind: 'authored_two_band_projection', matrix: saved.mel.authored_matrix, ...mel.value }
  if (mode.value === 'codec') return codecView.value === 'rvq' ? { kind: 'authored_RVQ', ...rvq.value }
    : codecView.value === 'rate' ? { kind: 'fixed_width_index_rate_only', ...rate.value } : { kind: 'saved_authored_container', ...container.value }
  if (mode.value === 'masks') return masksView.value === 'windows'
    ? { kind: 'authored_support_geometry', ...masks.value, selected: maskBounds.value, selected_policy: maskPolicy.value }
    : { kind: 'authored_attention', ...attention.value }
  return trace.value
})
const copied = ref(''), rawOpen = ref(false)
watch(snapshot, () => { copied.value = '' })
async function copyData() {
  try {
    await navigator.clipboard.writeText(JSON.stringify(snapshot.value, null, 2))
    copied.value = '已复制当前数据'
  } catch {
    rawOpen.value = true
    copied.value = '请在展开的数据中手动选择并复制。'
  }
}
</script>

<template>
  <section class="audio-input-lab" :data-mode="mode" :aria-labelledby="id('title')">
    <p class="kicker">{{ headings[mode][0] }}</p>
    <h3 :id="id('title')" class="widget-title">{{ headings[mode][1] }}</h3>

    <template v-if="mode === 'timing'">
      <label :for="id('timing')">选择同一份样本的标签
        <select :id="id('timing')" v-model="timingKey"><option value="tone_1k_16k">16 kHz · 原标签</option><option value="relabel_8k">8 kHz · 只改标签</option></select>
      </label>
      <div class="stats"><div><span>有效时长</span><strong data-value="timing-duration">{{ timing.duration_seconds }} 秒</strong></div><div><span>按标签测得的主峰</span><strong data-value="timing-peak">{{ timingPeak }} Hz</strong></div><div><span>样本数</span><strong>{{ timing.sample_frames }}</strong></div><div><span>两文件PCM载荷</span><strong>{{ samePayload ? '完全相同' : '不同' }}</strong></div></div>
      <svg class="wave" viewBox="0 0 680 200" role="img" :aria-label="'相同64个样本，当前时间轴末端为'+fmt(63/timing.sample_rate_hz*1000,3)+'毫秒'">
        <path class="grid" d="M40 35H640 M40 90H640 M40 145H640"/><text x="4" y="41">0.5</text><text x="15" y="96">0</text><text x="0" y="151">−0.5</text>
        <polyline class="primary-line" :points="wavePoints(channel(timing))"/>
        <circle v-for="(row,i) in timing.preview_samples" :key="i" :cx="40+i/63*600" :cy="90-row[0]*110" r="2.4" class="sample-dot"/>
        <text x="40" y="186">0 ms</text><text x="640" y="186" text-anchor="end">{{ fmt(63/timing.sample_rate_hz*1000,3) }} ms</text>
      </svg>
      <p class="finding">每相邻样本相隔 {{ fmt(1000/timing.sample_rate_hz,4) }} ms；标签变小时，同一段起伏占用更长时间。</p>
      <audio :key="timingKey" controls preload="none" :src="audioUrl(timingKey)" :aria-label="timing.label" @play="stopOtherAudio"/>
    </template>

    <template v-else-if="mode === 'resample'">
      <div class="button-row" role="group" aria-label="采样对照"><button type="button" :aria-pressed="resampleView==='filter'" @click="resampleView='filter'">48k降到16k</button><button type="button" :aria-pressed="resampleView==='alias'" @click="resampleView='alias'">3k与5k为何相同</button></div>
      <template v-if="resampleView==='filter'">
        <label :for="id('resample')">查看保存的处理阶段<select :id="id('resample')" v-model="resampleChoice"><option value="source">原48 kHz混合音</option><option value="naive">直接每3点取1点</option><option value="filtered">固定滤波后降采样</option></select></label>
        <svg class="wave" viewBox="0 0 680 200" role="img" aria-label="保存波形20到28毫秒的内部片段"><path class="grid" d="M40 35H640 M40 90H640 M40 145H640"/><polyline class="primary-line" :points="wavePoints(selectedResample.clip.values)"/><text x="40" y="186">20 ms</text><text x="640" y="186" text-anchor="end">28 ms</text></svg>
        <div class="stats"><div><span>采样率</span><strong>{{ selectedResample.clip.sample_rate_hz }} Hz</strong></div><div><span>有效时长</span><strong>1 秒</strong></div>
          <div v-if="resampleChoice!=='source'"><span>4 kHz成分幅度</span><strong data-value="resample-4k">{{ fmt(resampleChoice==='naive'?saved.resample.observed.naive_4k_amplitude:saved.resample.observed.filtered_4k_amplitude,6) }}</strong></div>
          <div v-if="resampleChoice==='filtered'"><span>相对直接抽点的4 kHz幅度变化</span><strong data-value="resample-db">{{ fmt(saved.resample.observed.alias_change_db,2) }} dB</strong></div>
        </div>
        <p class="finding">{{ resampleChoice==='source'?'这份作者混合音含1 kHz与12 kHz成分。':resampleChoice==='naive'?'12 kHz在16 kHz采样网格上折回到4 kHz。':'先抑制超出新带宽的成分，再换采样网格；这里报告的是保存材料的测量。' }}</p>
        <audio :key="selectedResample.audioKey" controls preload="none" :src="audioUrl(selectedResample.audioKey)" :aria-label="saved.audio[selectedResample.audioKey].label" @play="stopOtherAudio"/>
      </template>
      <template v-else>
        <label :for="id('alias')">选择原来构造的余弦<select :id="id('alias')" v-model="aliasChoice"><option value="alias_3k_8k">3000 Hz，以8000 Hz采样</option><option value="alias_5k_8k">5000 Hz，以8000 Hz采样</option></select></label>
        <svg class="wave" viewBox="0 0 680 200" role="img" aria-label="这两份材料的采样值完全相同"><path class="grid" d="M40 35H640 M40 90H640 M40 145H640"/><polyline class="primary-line" :points="wavePoints(channel(saved.audio[aliasChoice]))"/><text x="40" y="186">0 ms</text><text x="640" y="186" text-anchor="end">7.875 ms</text></svg>
        <p class="finding" data-value="alias-same">PCM载荷{{ saved.audio.alias_3k_8k.payload_sha256===saved.audio.alias_5k_8k.payload_sha256?'完全相同':'不同' }}。同相位余弦满足 5000 = 8000 − 3000；只凭这组样本，无法区分两种来源。</p>
        <audio :key="aliasChoice" controls preload="none" :src="audioUrl(aliasChoice)" :aria-label="saved.audio[aliasChoice].label" @play="stopOtherAudio"/>
      </template>
    </template>

    <template v-else-if="mode === 'channels'">
      <label :for="id('channels')">声道处理<select :id="id('channels')" v-model="channelPolicy"><option value="stereo">保留左右两个声道</option><option value="mean">左右等权平均成单声道</option></select></label>
      <svg class="wave" viewBox="0 0 680 200" role="img" :aria-label="channelPolicy==='stereo'?'实线左声道、虚线右声道，幅度相反':'左右反相的波形作为参照，平均后的实线为零'"><path class="grid" d="M40 35H640 M40 90H640 M40 145H640"/><polyline v-for="line in channelLines" :key="line.label" :class="line.kind+'-line'" :points="wavePoints(line.values)"/><text x="40" y="186">0 ms</text><text x="640" y="186" text-anchor="end">3.938 ms</text></svg>
      <p class="legend">{{ channelPolicy==='stereo'?'实线：左声道　虚线：右声道':'淡线：原声道　实线：(左 + 右) / 2' }}</p>
      <div class="stats"><div><span>输出声道数</span><strong>{{ channelPolicy==='stereo'?2:1 }}</strong></div><div><span>完整材料RMS</span><strong data-value="channel-rms">{{ channelPolicy==='stereo'?saved.channels.input_channel_rms.map(v=>fmt(v,5)).join(' / '):'0' }}</strong></div></div>
      <p class="finding">{{ channelPolicy==='stereo'?'两个声道都不是全零；它们在同一时间位置取相反值。':'这个合并政策让两条非零波形相消。不能据此说原录音没有信号。' }}</p>
      <audio :key="channelPolicy" controls preload="none" :src="audioUrl(channelPolicy==='stereo'?'stereo_opposed':'mono_mean')" :aria-label="channelPolicy==='stereo'?'原创反相双声道':'等权下混后的零波形'" @play="stopOtherAudio"/>
    </template>

    <template v-else-if="mode === 'windows'">
      <div class="two"><label :for="id('window-n')">参与前端的波形点数<select :id="id('window-n')" v-model.number="windowSamples"><option :value="8000">8000点 · 0.5秒</option><option :value="16000">16000点 · 1秒</option><option :value="16001">16001点 · 多一个采样点</option><option :value="480000">480000点 · 30秒窗口</option></select></label><label :for="id('protocol')">窗口协议<select :id="id('protocol')" v-model="protocol"><option value="valid">不居中，只取完整窗</option><option value="center">居中，两端各补200点</option><option value="whisper">居中，再删除末时间帧</option></select></label></div>
      <div class="stats"><div><span>时间帧数</span><strong data-value="window-frames">{{ geometry.frames }}</strong></div><div><span>单边频率格</span><strong>{{ geometry.bins }}</strong></div><div><span>窗口宽度</span><strong>400点 / 25 ms</strong></div><div><span>移动步长</span><strong>160点 / 10 ms</strong></div></div>
      <label :for="id('window-index')">查看第 {{ windowIndex }} 帧（从0编号）<input :id="id('window-index')" v-model.number="windowIndex" type="range" min="0" :max="geometry.frames-1" step="1"/></label>
      <svg class="window-plot" viewBox="0 0 680 190" role="img" :aria-label="'第'+windowIndex+'帧名义区间为['+bounds.start+','+bounds.stop+')，蓝色范围属于当前波形'">
        <rect x="40" y="40" width="600" height="62" class="padding-fill"/><rect :x="windowPlot.x" y="40" :width="windowPlot.width" height="62" class="recording-fill"/>
        <rect x="190" y="25" width="300" height="92" class="window-outline"/><path d="M340 20V125" class="center-line"/>
        <text x="190" y="146">窗起点 {{ bounds.start }}</text><text x="490" y="169" text-anchor="end">窗终点 {{ bounds.stop }}（不含）</text>
      </svg>
      <p class="finding" data-value="window-bounds">区间 [{{ bounds.start }}, {{ bounds.stop }})；名义中心 {{ bounds.center }}。蓝色为已有波形范围，灰色为波形边界以外的补值位置。</p>
      <p class="hint">这是局部放大图，框始终宽400点。30秒输入的张量长度不说明原录音有效30秒。</p>
    </template>

    <template v-else-if="mode === 'mel'">
      <label :for="id('mel')">作者功率输入<select :id="id('mel')" v-model="melPreset"><option v-for="(preset,key) in melPresets" :key="key" :value="key">{{ preset.label }}</option></select></label>
      <p class="formula-line">P = {{ pair(mel.powers) }} → 前两格取平均，后两格取平均</p>
      <div class="scroll" role="region" tabindex="0" aria-label="两频带各步数值，可横向滚动"><table><thead><tr><th>频带</th><th>投影功率</th><th>绝对下界后</th><th>log10</th><th>相对截断后</th><th>加4再除4</th></tr></thead><tbody><tr v-for="i in [0,1]" :key="i"><th scope="row">{{ i }}</th><td>{{ fmt(mel.projected[i]) }}</td><td>{{ fmt(mel.floored[i]) }}</td><td>{{ fmt(mel.logs[i],6) }}</td><td>{{ fmt(mel.clipped[i],6) }}</td><td :data-value="'mel-'+i">{{ fmt(mel.normalized[i],6) }}</td></tr></tbody></table></div>
      <p class="finding">本次全局相对下界：{{ fmt(mel.relativeFloor,6) }}。最终结果 {{ pair(mel.normalized) }}；这组操作没有把值硬裁剪在 [−1, 1]。</p>
      <details><summary>看真实矩阵的另一个区别</summary><p>实际80通道矩阵为80×201，128通道矩阵为128×201。80通道资产第0行权重和约 {{ fmt(saved.mel.selected_filter_rows[0].sum,6) }}，并非概率分布。本交互的两行平均只用于手算。</p></details>
    </template>

    <template v-else-if="mode === 'codec'">
      <div class="button-row" role="group" aria-label="声码器观察角度"><button v-for="(label,key) in {rvq:'逐层补残差',rate:'每秒多少编号',container:'文件多出哪些字节'}" :key="key" type="button" :aria-pressed="codecView===key" @click="codecView=key">{{ label }}</button></div>
      <template v-if="codecView==='rvq'">
        <label :for="id('rvq')">使用前 {{ layers }} 层作者码本<input :id="id('rvq')" v-model.number="layers" type="range" min="1" max="3" step="1"/></label>
        <svg class="rvq-plot" viewBox="0 0 600 260" role="img" :aria-label="'目标[3.4,1.6]，当前重建'+pair(rvq.reconstruction)">
          <path class="grid" d="M40 20V220H540 M160 20V220 M280 20V220 M400 20V220 M520 20V220 M40 140H540 M40 60H540"/>
          <polyline :points="rvqPath" class="secondary-line"/>
          <circle v-for="(step,i) in rvq.steps" :key="i" :cx="40+step.reconstruction[0]*120" :cy="220-step.reconstruction[1]*80" r="6" class="sample-dot"/>
          <path d="M438 92H458 M448 82V102" class="target-cross"/>
          <text x="40" y="247">0</text><text x="520" y="247" text-anchor="middle">4</text><text x="20" y="65">2</text>
          <text x="322" y="28">十字：目标 (3.4, 1.6)</text>
        </svg>
        <div class="stats"><div><span>保存的编号</span><strong data-value="rvq-indices">{{ pair(rvq.indices) }}</strong></div><div><span>向量相加后的重建</span><strong>{{ pair(rvq.reconstruction) }}</strong></div><div><span>剩余残差</span><strong>{{ pair(rvq.residual) }}</strong></div><div><span>平方误差</span><strong data-value="rvq-error">{{ fmt(rvq.squaredError,6) }}</strong></div></div>
        <div class="scroll" role="region" tabindex="0" aria-label="每层选择的码向量，可横向滚动"><table><thead><tr><th>层</th><th>编号</th><th>取出的向量</th><th>当前重建</th></tr></thead><tbody><tr v-for="(step,i) in rvq.steps" :key="i"><th scope="row">{{ i+1 }}</th><td>{{ step.index }}</td><td>{{ pair(step.selected) }}</td><td>{{ pair(step.reconstruction) }}</td></tr></tbody></table></div>
      </template>
      <template v-else-if="codecView==='rate'">
        <div class="two"><label :for="id('codec-rate')">固定模型配置<select :id="id('codec-rate')" v-model.number="codecRate"><option :value="24000">24 kHz · 单声道</option><option :value="48000">48 kHz · 联合双声道</option></select></label><label :for="id('codebooks')">每位置码本数<select :id="id('codebooks')" v-model.number="codebooks"><option v-for="n in rateChoices" :key="n" :value="n">{{ n }}</option></select></label></div>
        <p class="formula-line">{{ rate.frameRate }} 位置/秒 × {{ rate.codebooks }} 码本 × {{ rate.bitsPerIndex }} bit/编号</p>
        <div class="stats"><div><span>每秒整数编号数</span><strong>{{ rate.indicesPerSecond }}</strong></div><div><span>裸索引码率</span><strong data-value="codec-rate">{{ rate.bitsPerSecond/1000 }} kbps</strong></div><div><span>一秒裸载荷向字节取整</span><strong>{{ rate.oneSecondPayloadBytes }} B</strong></div><div><span>每码本条目数</span><strong>1024</strong></div></div>
        <p class="finding">这里不含分段重叠、scale、文件头或熵编码。48 kHz配置已经联合编码双声道，码率不再乘2。</p>
      </template>
      <template v-else>
        <label :for="id('container')">作者整数容器<select :id="id('container')" v-model="containerKind"><option value="24k">一秒24k配置 · 2码本</option><option value="48k">两秒48k配置 · 4码本</option></select></label>
        <div class="scroll" role="region" tabindex="0" aria-label="实际保存的作者容器字节组成，可横向滚动"><table><thead><tr><th>部分</th><th>字节</th></tr></thead><tbody><tr><th scope="row">位打包载荷</th><td>{{ containerKind==='24k'?container.payload_bytes:container.segments.reduce((s,r)=>s+r.payload_bytes,0) }}</td></tr><tr><th scope="row">固定头与JSON</th><td>{{ containerKind==='24k'?container.fixed_header_bytes+container.json_bytes:container.header_bytes }}</td></tr><tr><th scope="row">每段scale</th><td>{{ containerKind==='24k'?0:12 }}</td></tr><tr><th scope="row">文件总字节</th><td data-value="container-bytes">{{ container.total_bytes }}</td></tr></tbody></table></div>
        <p class="finding">{{ containerKind==='24k'?'150个10bit编号要向上取成188B，另有66B头部。':'一秒段长、0.99秒步距给出150+150+3=303帧；三个scale共12B。' }} 这些文件来自作者编号，没有压缩自然语音。</p>
      </template>
    </template>

    <template v-else-if="mode === 'masks'">
      <div class="button-row" role="group" aria-label="有效位置观察层"><button type="button" :aria-pressed="masksView==='windows'" @click="masksView='windows'">窗口与卷积几何</button><button type="button" :aria-pressed="masksView==='attention'" @click="masksView='attention'">key、query与平均</button></div>
      <template v-if="masksView==='windows'">
        <div class="two"><label :for="id('mask-n')">有效采样点数<select :id="id('mask-n')" v-model.number="maskSamples"><option :value="8000">8000 · 半秒</option><option :value="16000">16000 · 一秒</option><option :value="16001">16001 · 多一个点</option></select></label><label :for="id('policy')">标记政策<select :id="id('policy')" v-model="maskPolicy"><option v-for="(label,key) in policyNames" :key="key" :value="key">{{ label }}</option></select></label></div>
        <div class="stats"><div><span>补齐特征位置总数</span><strong>3000</strong></div><div><span>当前政策选中</span><strong data-value="mask-count">{{ masks.counts[maskPolicy] }}</strong></div></div>
        <label :for="id('mask-index')">观察边界附近第 {{ maskIndex }} 帧<input :id="id('mask-index')" v-model.number="maskIndex" type="range" min="0" :max="maxMaskIndex" step="1"/></label>
        <p class="finding" data-value="mask-selected">[{{ maskBounds.start }}, {{ maskBounds.stop }}) → {{ windowValid(maskIndex,maskSamples,maskPolicy)?'选中':'不选中' }}。此处按名义窗口区间判断。</p>
        <div class="scroll" role="region" tabindex="0" aria-label="边界附近三种mask比较，可横向滚动"><table><thead><tr><th>政策 / 帧号</th><th v-for="i in maskIndices" :key="i">{{ i }}</th></tr></thead><tbody><tr v-for="(label,key) in policyNames" :key="key" :class="{selected:key===maskPolicy}"><th scope="row">{{ label }}</th><td v-for="i in maskIndices" :key="i">{{ windowValid(i,maskSamples,key)?'保留':'排除' }}</td></tr></tbody></table></div>
        <details><summary>继续经过两层卷积的局部支持</summary><p>几何输出共1500个位置。简单前缀长度 {{ masks.convolutionGeometry.prefixLength }}；按全部中心有效 {{ masks.convolutionGeometry.allCenter }}；按全部整窗有效 {{ masks.convolutionGeometry.allWhole }}；按任一中心有效 {{ masks.convolutionGeometry.anyCenter }}。</p><p class="hint">这些是不同选择规则。双向注意力后的依赖不能继续按局部五帧集合解释。</p></details>
      </template>
      <template v-else>
        <p>作者给定：key = [1, 2, 0, 0]，value = [10, 20, 0, 0]。前两个key有效；两个query为 [1, 0]，只有第一个有效。</p>
        <div class="checks"><label><input v-model="keyMask" type="checkbox"/> 屏蔽后两个key</label><label><input v-model="zeroQuery" type="checkbox"/> 把无效query输出清零</label><label><input v-model="validDenominator" type="checkbox"/> 只对有效query求平均</label></div>
        <div class="scroll" role="region" tabindex="0" aria-label="query与池化前数值，可横向滚动"><table><thead><tr><th>query位置</th><th>注意力输出</th><th>进入聚合的值</th></tr></thead><tbody><tr v-for="i in [0,1]" :key="i"><th scope="row">{{ i===0?'有效query':'无效query' }}</th><td :data-value="'attention-output-'+i">{{ fmt(attention.outputs[i],6) }}</td><td>{{ validDenominator&&i===1?'不参与平均':fmt(attention.usedOutputs[i],6) }}</td></tr></tbody></table></div>
        <div class="stats"><div><span>池化分母</span><strong data-value="attention-denominator">{{ attention.denominator }}</strong></div><div><span>最终平均</span><strong data-value="attention-pooled">{{ fmt(attention.pooled,6) }}</strong></div></div>
        <p class="finding">key mask改变能读取的来源；清零query输出仍不等于把它从平均分母排除。</p>
      </template>
    </template>

    <template v-else>
      <label :for="id('trace')">读取一条保存记录<select :id="id('trace')" v-model="traceId"><option v-for="record in saved.traces" :key="record.id" :value="record.id">{{ traceNames[record.id] }}</option></select></label>
      <ol class="trace-chain"><li><span>规范波形</span><strong data-value="trace-samples">{{ trace.prepared_waveform.sample_frames }} 点 / {{ trace.prepared_waveform.sample_rate_hz }} Hz</strong></li><li><span>有效时长</span><strong data-value="trace-duration">{{ fmt(trace.prepared_waveform.valid_duration_seconds,7) }} 秒</strong></li><li><span>未补齐特征</span><strong>{{ trace.features.raw_shape.join(' × ') }}</strong></li><li><span>先补波形后的特征</span><strong>{{ trace.features.padded_shape.join(' × ') }}</strong></li></ol>
      <p class="finding">这条记录保留 {{ trace.prepared_waveform.sample_frames }} 个有效点；3000个补齐特征位置不会把它变成30秒真实录音。</p>
      <details><summary>比较同shape的直接抽点与滤波路径</summary><p>两条路径都是16000点、16 kHz、float32，特征尺寸相同；保存的mel最大差为 {{ fmt(saved.frontend_mel_difference,6) }}。数值合同能通过，处理质量仍需要相应证据。</p></details>
      <p class="hint">展开下方数据，可检查波形、特征、来源报告与处理器指纹。它们用于身份追溯，不能代替任务正确性。</p>
    </template>

    <p class="source-note">{{ sourceNotes[mode] }}</p>
    <div class="copy-row"><button type="button" @click="copyData">复制此处数据</button><span role="status">{{ copied }}</span></div>
    <details class="raw" :open="rawOpen" @toggle="rawOpen=$event.target.open"><summary>展开本交互使用的数据</summary><pre tabindex="0" role="region" aria-label="当前数据，可滚动和手动复制">{{ JSON.stringify(snapshot,null,2) }}</pre></details>
  </section>
</template>

<style scoped>
.audio-input-lab{min-width:0;margin:32px 0;padding:22px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--vp-c-brand-1);border-radius:4px 4px 12px 12px;background:var(--vp-c-bg-soft);overflow-wrap:anywhere}
.kicker{font:12px var(--vp-font-family-mono);letter-spacing:.06em;color:var(--vp-c-brand-1)}.audio-input-lab .widget-title{margin:8px 0 18px;font:600 22px/1.55 Georgia,'Noto Serif SC','Songti SC',serif;letter-spacing:0}.audio-input-lab p{margin:10px 0}.audio-input-lab label{display:block;min-width:0;font-size:13px;line-height:1.8;margin:12px 0}
select{display:block;box-sizing:border-box;max-width:100%;width:100%;min-height:44px;margin-top:5px;padding:8px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}button{min-height:44px;padding:8px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:13px/1.5 var(--vp-font-family-base);cursor:pointer}button[aria-pressed=true]{outline:2px solid var(--vp-c-brand-1);outline-offset:1px}input[type=range]{display:block;width:100%;height:44px;accent-color:var(--vp-c-brand-1)}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,pre:focus-visible,.scroll:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}
.two,.stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.stats{margin:18px 0}.stats>div{min-width:0;padding:10px 0;border-bottom:1px solid var(--vp-c-divider)}.stats span{display:block;font-size:12px;color:var(--vp-c-text-2)}.stats strong{display:block;margin-top:5px;font:600 19px/1.7 var(--vp-font-family-mono);overflow-wrap:anywhere}.button-row,.copy-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0}.copy-row{font-size:12px}.finding{padding:12px 14px;border-left:3px solid var(--vp-c-brand-1);background:var(--vp-c-bg);font-size:13px;line-height:1.9}.hint,.legend,.source-note{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.source-note{border-top:1px solid var(--vp-c-divider);padding-top:12px}.formula-line{font:14px/1.9 var(--vp-font-family-mono)}audio{display:block;width:100%;max-width:100%;min-width:0;margin:14px 0}
svg{display:block;width:100%;height:auto;overflow:visible;margin:14px 0;background:var(--vp-c-bg);border-radius:4px}svg text{fill:var(--vp-c-text-2);font:16px var(--vp-font-family-mono)}.grid{fill:none;stroke:var(--vp-c-divider);stroke-width:1}.primary-line,.secondary-line,.faint-line{fill:none;stroke-width:2.3;stroke-linejoin:round}.primary-line{stroke:var(--vp-c-brand-1)}.secondary-line{stroke:var(--vp-c-warning-1);stroke-dasharray:7 4}.faint-line{stroke:var(--vp-c-text-3);stroke-width:1.5;stroke-dasharray:3 3}.sample-dot{fill:var(--vp-c-brand-1)}.target-cross{stroke:var(--vp-c-warning-1);stroke-width:3}.padding-fill{fill:var(--vp-c-divider)}.recording-fill{fill:var(--vp-c-brand-soft)}.window-outline{fill:none;stroke:var(--vp-c-brand-1);stroke-width:3}.center-line{stroke:var(--vp-c-text-2);stroke-width:1.5;stroke-dasharray:4 4}.rvq-plot{max-width:580px;margin-inline:auto}.checks{display:grid;gap:2px}.checks label{display:flex;align-items:center;gap:10px;min-height:44px;margin:3px 0}.checks input{width:18px;height:18px;accent-color:var(--vp-c-brand-1);flex-shrink:0}
.scroll{min-width:0;max-width:100%;overflow-x:auto;margin:14px 0;padding:5px}.scroll table{display:table;min-width:100%;width:max-content;margin:0;border-collapse:separate;border-spacing:2px;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.scroll th,.scroll td{border:1px solid var(--vp-c-divider);padding:8px;white-space:nowrap}.scroll tr{background:var(--vp-c-bg);border:0}.scroll th{font-weight:500}.scroll tr.selected th{border-color:var(--vp-c-brand-1);font-weight:700}.trace-chain{list-style:none;padding:0!important;margin:16px 0!important}.trace-chain li{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid var(--vp-c-divider);font-size:13px}.trace-chain strong{text-align:right;font:600 14px/1.8 var(--vp-font-family-mono)}
summary{min-height:44px;padding:12px 0;cursor:pointer;font-size:13px}.raw pre{max-height:300px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;padding:12px;font:11px/1.8 var(--vp-font-family-mono);background:var(--vp-c-bg)}.audio-input-lab details>p{font-size:13px}
@media(max-width:640px){.audio-input-lab{padding:16px 12px}.audio-input-lab .widget-title{font-size:20px}.two{grid-template-columns:1fr;gap:0}.stats{gap:10px}.stats strong{font-size:17px}.finding{padding:10px}.trace-chain li{font-size:12px}.trace-chain strong{font-size:12px}.button-row{gap:8px}}
</style>
