<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/speech-recognition-examples.json'
import { collapse, labelText, symbols, ctcExample, greedyPath, unionSeconds, timestampSeconds, recordJson } from '../utils/speech-recognition.mjs'

const props = defineProps({ mode: { type: String, default: 'collapse' } })
const uid = useId()
const headings = {
  collapse: ['01 / 路径', '两个“看”，需要怎样隔开？'],
  paths: ['02 / 求和', '把同一句的全部路径找出来'],
  posterior: ['03 / 条件', '知道整句之后，这一帧怎样重新分配？'],
  search: ['04 / 搜索', '留下一个前缀，丢掉多少质量？'],
  tokens: ['05 / 符号', '文字编号与时间编号，分别看'],
  windows: ['06 / 窗口', '读过的声音，不等于输出的时间段'],
  metrics: ['07 / 评分', '先看数什么，再看错多少'],
  coverage: ['08 / 清单', '一个漂亮的分数，覆盖了谁？'],
}
const heading = computed(() => headings[props.mode] ?? headings.collapse)
const path = ref([1, 0, 1])
const pathResult = computed(() => collapse(path.value))
const wrongOrder = computed(() => collapse(path.value.filter(k => k !== 0)).label)
const targets = [{ name: '看书', value: [1, 2] }, { name: '看看', value: [1, 1] }, { name: '看', value: [1] }, { name: '空目标 ∅', value: [] }]
const target = ref(0), steps = ref(3), time = ref(1)
const result = computed(() => ctcExample(saved.ctc.probabilities.slice(0, steps.value), targets[target.value].value))
watch(steps, n => { time.value = Math.min(time.value, n - 1) })
const searchKey = ref('greedy_misses'), searchWidth = ref('beam1')
const searchCase = computed(() => saved.search[searchKey.value])
watch(searchKey, () => { searchWidth.value = 'beam1' })
const searchTrace = computed(() => searchCase.value.traces[searchWidth.value])
const greedy = computed(() => greedyPath(searchCase.value.probabilities))
const exactBest = computed(() => {
  const labels = new Map()
  // Two frames allow at most two labels; repeated labels need a third blank frame.
  for (const target of [[], [1], [2], [1, 2], [2, 1], [1, 1], [2, 2]]) {
    if (target.some(k => k >= searchCase.value.probabilities[0].length)) continue
    const r = ctcExample(searchCase.value.probabilities, target)
    labels.set(labelText(target), r.mass)
  }
  return [...labels.entries()].sort((a, b) => b[1] - a[1])[0]
})
const tokenIndex = ref(0), offset = ref(30)
const tokenRecord = computed(() => saved.tokens.roundtrips[tokenIndex.value])
const ts = computed(() => {
  const tokens = saved.tokens.timestamps.tokens, base = saved.tokens.specials.zh_specials.timestamp_begin
  return { start: timestampSeconds(tokens[0], base, offset.value), end: timestampSeconds(tokens.at(-1), base, offset.value) }
})
const controlNames = {
  L06: '完整窗口：0 → 30 → 60秒', L07: '输出只到10秒，下一窗仍从30秒开始',
  L08: '未完成尾段：下一窗退到10秒', L09: '两段已结束：下一窗从30秒开始',
  L01: '同窗回退三次', L12a: '只选5—12秒与40—45秒',
  L15: '高温后跳过：保留下来的旧提示',
}
const controlKey = ref('L06')
const control = computed(() => saved.controls[controlKey.value])
const inputIntervals = computed(() => control.value.decode_calls.map(c =>
  [c.counter_window_start_frame / 100, (c.counter_window_start_frame + c.counter_valid_frames) / 100]))
const outputIntervals = computed(() => control.value.output.segments.map(s => [s.start, s.end]))
const timelineEnd = computed(() => Math.max(1, ...inputIntervals.value.flat(), ...outputIntervals.value.flat()))
const trackStyle = (start, end) => ({ marginLeft: (100 * start / timelineEnd.value) + '%', width: (100 * (end - start) / timelineEnd.value) + '%' })
const pairs = { ...saved.pairs, T12: { raw_codepoints: saved.over100 } }
const pairNames = {
  T01: '重复字和句号', T02: '缩写与数字', T03: '所有格与is', T04: '[noise]与空输出',
  T05: '空参考里的插入', T06: '大小写与数字', T07: '重音符号', T08: '同形字的两种编码',
  T09: 'emoji与连接符', T10: '中文里的空格', T11: '换行与空格', T12: '错误率超过100%',
}
const policyNames = {
  raw_codepoints: '原文 · Unicode码点', raw_whitespace_words: '原文 · 空白分词',
  whisper_basic_no_space_codepoints: 'Whisper Basic后去空白 · 码点',
  whisper_english_words: 'Whisper English · 空白分词',
  whisper_basic_no_diacritics_codepoints: 'Whisper Basic去重音 · 码点',
  nfc_no_space_codepoints: 'NFC后去空白 · 码点', nfc_no_space_graphemes: 'NFC后去空白 · 字素簇',
}
const pairKey = ref('T01'), policy = ref('raw_codepoints')
watch(pairKey, k => { policy.value = Object.keys(pairs[k])[0] })
const pair = computed(() => pairs[pairKey.value][policy.value] ?? Object.values(pairs[pairKey.value])[0])
const opName = { equal: '匹配', substitute: '替换', delete: '删除', insert: '插入' }
const corpusKey = ref('first_success')
const corpusNames = {
  first_success: '最早成功；E缺失', last_success: '最后成功；E缺失',
  explicit_failure_E: '最早成功；E有明确失败', actual_empty_E: '最早成功；E实际成功返回空串',
}
const corpus = computed(() => saved.corpora[corpusKey.value])
const states = { scored: '已评分', missing: '缺失', failed: '失败' }
const fmt = n => n === null ? '未定义' : Number(n.toFixed(6)).toString()
const pct = n => n === null ? '未定义' : (n * 100).toFixed(2) + '%'
const showText = s => s === null ? '无返回记录' : s === '' ? '∅（空串）' : s
const exportRecord = computed(() => {
  if (props.mode === 'collapse') return { input: path.value, ...pathResult.value, wrong_order: wrongOrder.value }
  if (['paths', 'posterior'].includes(props.mode)) return result.value
  if (props.mode === 'search') return { saved_case: searchKey.value, greedy: greedy.value, saved_search: searchTrace.value }
  if (props.mode === 'tokens') return { tokenizer: tokenRecord.value, timestamp_tokens: saved.tokens.timestamps, window_offset: offset.value, absolute_time: ts.value }
  if (props.mode === 'windows') return control.value
  if (props.mode === 'metrics') return pair.value
  return corpus.value
})
const copied = ref('')
const currentJson = computed(() => recordJson(exportRecord.value, ['paths', 'posterior'].includes(props.mode)))
watch(exportRecord, () => { copied.value = '' })
async function copyRecord() {
  try { await navigator.clipboard.writeText(currentJson.value); copied.value = '已复制当前记录' }
  catch { copied.value = '无法访问剪贴板，可展开下方记录手动复制' }
}
</script>

<template>
  <section class="speech-lab" :data-asr-mode="mode" :aria-labelledby="uid + '-title'">
    <div class="lab-kicker">{{ heading[0] }}</div>
    <h3 :id="uid + '-title'">{{ heading[1] }}</h3>

    <template v-if="mode === 'collapse'">
      <p>点选类别追加一帧。下方并排比较两种操作顺序；␠是普通空格，_是blank。</p>
      <div class="button-row">
        <button v-for="(symbol, k) in symbols" :key="k" :disabled="path.length >= 12" @click="path.push(k)">追加 {{ symbol }}</button>
        <button :disabled="!path.length" @click="path.pop()">撤回一帧</button>
        <button @click="path = []">清空</button>
        <button @click="path = [0, 1, 1, 0, 1, 2, 2]">载入练习甲</button>
      </div>
      <div class="path-strip" aria-label="当前路径"><span v-if="!path.length">空路径 ∅</span><span v-for="(k, i) in path" :key="i"><small>{{ i }}</small>{{ symbols[k] }}</span></div>
      <div class="two-column" aria-live="polite">
        <div class="result-card"><b>先合并相邻重复，再删blank</b><p class="sequence">{{ labelText(pathResult.merged) }} → {{ labelText(pathResult.label) }}</p><span>CTC的顺序</span></div>
        <div class="result-card"><b>先删blank，再合并重复</b><p class="sequence">{{ labelText(wrongOrder) }}</p><span>{{ labelText(wrongOrder) === labelText(pathResult.label) ? '本例碰巧相同；试试 看 _ 看。' : '结果不同：隔开重复标签的边界丢失了。' }}</span></div>
      </div>
    </template>

    <template v-else-if="mode === 'paths' || mode === 'posterior'">
      <p>固定三行作者概率表，切换目标与有效步数。这里直接枚举最多27条路径，另用前向表交叉计算总质量。</p>
      <div class="controls">
        <label :for="uid + '-target'">目标<select :id="uid + '-target'" v-model.number="target"><option v-for="(t, i) in targets" :key="i" :value="i">{{ t.name }}</option></select></label>
        <label :for="uid + '-steps'">有效步数<select :id="uid + '-steps'" v-model.number="steps"><option :value="2">2步</option><option :value="3">3步</option></select></label>
        <label v-if="mode === 'posterior'" :for="uid + '-time'">查看时间<select :id="uid + '-time'" v-model.number="time"><option v-for="t in steps" :key="t" :value="t - 1">t = {{ t - 1 }}</option></select></label>
      </div>
      <div class="stats" aria-live="polite"><div><small>目标质量</small><strong>{{ fmt(result.mass) }}</strong></div><div><small>有效路径 / 全部路径</small><strong>{{ result.paths.length }} / {{ result.totalPaths }}</strong></div><div><small>负对数损失</small><strong>{{ result.loss === null ? '+∞' : fmt(result.loss) }}</strong></div></div>
      <p v-if="result.mass === 0" class="callout">此目标没有正质量路径。损失为正无穷，条件后验与梯度在这里未定义。</p>
      <template v-if="mode === 'paths'">
        <div class="two-column">
          <div class="scroll-table" tabindex="0" aria-label="有效路径和质量"><table><thead><tr><th>路径</th><th>质量</th></tr></thead><tbody><tr v-for="p in result.paths" :key="p.path.join(',')"><td class="mono">{{ p.path.map(k => symbols[k]).join(' ') }}</td><td>{{ fmt(p.probability) }}</td></tr><tr v-if="!result.paths.length"><td colspan="2">没有有效路径</td></tr></tbody></table></div>
          <div class="scroll-table" tabindex="0" aria-label="前向质量表"><table><thead><tr><th>t / 状态</th><th v-for="(k, i) in result.states" :key="i">{{ i }}:{{ symbols[k] }}</th></tr></thead><tbody><tr v-for="(row, t) in result.alpha" :key="t"><th>{{ t }}</th><td v-for="(x, i) in row" :key="i">{{ fmt(x) }}</td></tr></tbody></table></div>
        </div>
        <p class="callout">前向表末端接收质量：{{ fmt(result.dpMass) }}。空目标只接收最后一个blank状态；非空目标接收最后两个状态。</p>
      </template>
      <template v-else>
        <div class="scroll-table" tabindex="0" aria-label="输出概率、目标后验与梯度"><table><thead><tr><th>类别</th><th>原概率 p</th><th>目标条件后验 q</th><th>logits梯度 p − q</th></tr></thead><tbody><tr v-for="(k, i) in symbols.slice(0, 3)" :key="i"><th>{{ k }}</th><td>{{ fmt(result.probabilities[time][i]) }}<div class="prob-track"><span :style="{ width: result.probabilities[time][i] * 100 + '%' }"></span></div></td><td>{{ result.posterior ? fmt(result.posterior[time][i]) : '未定义' }}<div v-if="result.posterior" class="prob-track posterior"><span :style="{ width: result.posterior[time][i] * 100 + '%' }"></span></div></td><td>{{ result.gradient ? fmt(result.gradient[time][i]) : '未定义' }}</td></tr></tbody></table></div>
        <p>后验由能完成<strong>整个目标</strong>的路径重新分配。非零原概率也可能对应零后验；它们回答的不是同一个问题。</p>
      </template>
    </template>

    <template v-else-if="mode === 'search'">
      <div class="controls">
        <label :for="uid + '-search'">两步算例<select :id="uid + '-search'" v-model="searchKey"><option value="greedy_misses">每步blank最多，整句“看”却最多</option><option value="beam1_differs">beam1与逐帧贪心也不同</option></select></label>
        <label :for="uid + '-width'">保存的搜索策略<select :id="uid + '-width'" v-model="searchWidth"><option v-for="(_, k) in searchCase.traces" :key="k" :value="k">{{ k === 'full' ? '完整前缀求和' : k === 'beam1' ? '宽度1' : '宽度2' }}</option></select></label>
      </div>
      <p class="mono">概率表：{{ searchCase.probabilities }}</p>
      <div class="stats" aria-live="polite"><div><small>逐帧贪心 / 路径质量</small><strong>{{ labelText(greedy.label) }} / {{ fmt(greedy.probability) }}</strong></div><div><small>完整求和最佳标签 / 质量</small><strong>{{ exactBest[0] }} / {{ fmt(exactBest[1]) }}</strong></div><div><small>所选搜索返回</small><strong>{{ labelText(searchTrace.best) }}</strong></div></div>
      <div class="scroll-table" tabindex="0" aria-label="每步保留的前缀质量"><table><thead><tr><th>时间</th><th>前缀</th><th>blank结束</th><th>非blank结束</th><th>两者之和</th></tr></thead><tbody><template v-for="step in searchTrace.trace" :key="step.time"><tr v-for="(state, i) in step.states" :key="i"><th>{{ step.time }}</th><td>{{ labelText(state.prefix) }}</td><td>{{ fmt(state.blank_mass) }}</td><td>{{ fmt(state.nonblank_mass) }}</td><td>{{ fmt(state.total_mass) }}</td></tr></template></tbody></table></div>
      <p class="callout">每步保留总质量：{{ searchTrace.trace.map(s => fmt(s.mass_after_pruning)).join(' → ') }}。剪枝后没有重新归一化；剩一个候选也不表示正确率为100%。</p>
    </template>

    <template v-else-if="mode === 'tokens'">
      <p>以下文字分组来自固定版真实分词器的保存结果：多语言、99种语言。切换的是已运行的文字样本。</p>
      <label :for="uid + '-tokens'">原文<select :id="uid + '-tokens'" v-model.number="tokenIndex"><option v-for="(t, i) in saved.tokens.roundtrips" :key="i" :value="i">{{ t.text }}</option></select></label>
      <div class="token-groups"><div v-for="(group, i) in tokenRecord.unicode_groups" :key="i"><b class="preserve">{{ group }}</b><small>{{ tokenRecord.token_groups[i].join(' + ') }}</small></div></div>
      <p>共{{ tokenRecord.tokens.length }}个token。分组能独立拼成文字，不代表每组只含一个token。</p>
      <hr>
      <p class="mono">时间序列：{{ saved.tokens.timestamps.tokens.join(' · ') }}</p>
      <p>普通decode：<b>{{ saved.tokens.timestamps.decode }}</b>；保留时间符号：<span class="mono">{{ saved.tokens.timestamps.decode_with_timestamps }}</span></p>
      <label :for="uid + '-offset'">窗口偏移：{{ offset }}秒<input :id="uid + '-offset'" v-model.number="offset" type="range" min="0" max="60" step="10"></label>
      <div class="stats" aria-live="polite"><div><small>窗口内边界</small><strong>1.08 → 2.00秒</strong></div><div><small>加偏移后的边界</small><strong>{{ fmt(ts.start) }} → {{ fmt(ts.end) }}秒</strong></div></div>
      <p>时间token按0.02秒换算。改变偏移只改变解释位置；这串作者编号没有提供声音证据来验证边界。</p>
    </template>

    <template v-else-if="mode === 'windows'">
      <p>保存的上游控制流程回放：声音前端由计数矩阵替代，解码器返回作者预设token。条带分别画出请求窗口与实际返回段。</p>
      <label :for="uid + '-control'">场景<select :id="uid + '-control'" v-model="controlKey"><option v-for="(name, k) in controlNames" :key="k" :value="k">{{ k }} · {{ name }}</option></select></label>
      <div class="timeline"><div class="axis"><span>0秒</span><span>{{ fmt(timelineEnd) }}秒</span></div><div v-for="(span, i) in inputIntervals" :key="'i' + i" class="track-row"><small>请求{{ i + 1 }}：{{ fmt(span[0]) }}—{{ fmt(span[1]) }}秒</small><div class="track"><span :style="trackStyle(...span)"></span></div></div><div v-for="(span, i) in outputIntervals" :key="'o' + i" class="track-row output"><small>输出{{ i + 1 }}：{{ fmt(span[0]) }}—{{ fmt(span[1]) }}秒 · {{ control.output.segments[i].text }}</small><div class="track"><span :style="trackStyle(...span)"></span></div></div></div>
      <div class="stats" aria-live="polite"><div><small>请求区间并集</small><strong>{{ fmt(unionSeconds(inputIntervals)) }}秒</strong></div><div><small>输出段并集</small><strong>{{ fmt(unionSeconds(outputIntervals)) }}秒</strong></div><div><small>回调次数</small><strong>{{ control.decode_calls.length }}</strong></div></div>
      <div class="scroll-table" tabindex="0" aria-label="回放温度和历史提示"><table><thead><tr><th>调用</th><th>起点 / 秒</th><th>温度</th><th>输入prompt编号</th></tr></thead><tbody><tr v-for="c in control.decode_calls" :key="c.call_index"><th>{{ c.call_index + 1 }}</th><td>{{ c.counter_window_start_frame / 100 }}</td><td>{{ c.options.temperature }}</td><td>{{ c.options.prompt.length ? c.options.prompt.join(', ') : '∅' }}</td></tr></tbody></table></div>
      <p>相同窗口重试不增加时间并集。输出段覆盖少，不等于其余声音没有进入处理；段落本身也不证明词边界准确。</p>
    </template>

    <template v-else-if="mode === 'metrics'">
      <div class="controls"><label :for="uid + '-pair'">作者文字对<select :id="uid + '-pair'" v-model="pairKey"><option v-for="(name, k) in pairNames" :key="k" :value="k">{{ k }} · {{ name }}</option></select></label><label :for="uid + '-policy'">已保存的评分政策<select :id="uid + '-policy'" v-model="policy"><option v-for="(_, k) in pairs[pairKey]" :key="k" :value="k">{{ policyNames[k] }}</option></select></label></div>
      <div class="two-column"><div class="result-card"><b>原参考</b><p class="preserve">{{ showText(pair.reference) }}</p><small>采用单位</small><p class="mono">{{ pair.reference_transformation.units.length ? pair.reference_transformation.units.map(x => JSON.stringify(x)).join(' · ') : '∅' }}</p></div><div class="result-card"><b>待评原文</b><p class="preserve">{{ showText(pair.hypothesis) }}</p><small>采用单位</small><p class="mono">{{ pair.hypothesis_transformation.units.length ? pair.hypothesis_transformation.units.map(x => JSON.stringify(x)).join(' · ') : '∅' }}</p></div></div>
      <div class="stats" aria-live="polite"><div><small>参考单位 N</small><strong>{{ pair.alignment.N }}</strong></div><div><small>替换 / 删除 / 插入</small><strong>{{ pair.alignment.S }} / {{ pair.alignment.D }} / {{ pair.alignment.I }}</strong></div><div><small>(S + D + I) / N</small><strong>{{ pct(pair.alignment.rate) }}</strong></div></div>
      <p v-if="!pair.alignment.N" class="callout">参考分母为0：比例未定义，{{ pair.alignment.I }}次插入仍然保留。</p>
      <div class="scroll-table" tabindex="0" aria-label="编辑对齐"><table><thead><tr><th>操作</th><th>参考单位 / 下标</th><th>输出单位 / 下标</th></tr></thead><tbody><tr v-for="(s, i) in pair.alignment.script" :key="i"><th>{{ opName[s.op] }}</th><td class="preserve">{{ s.reference_unit === null ? '—' : JSON.stringify(s.reference_unit) + ' / ' + s.reference_index }}</td><td class="preserve">{{ s.hypothesis_unit === null ? '—' : JSON.stringify(s.hypothesis_unit) + ' / ' + s.hypothesis_index }}</td></tr><tr v-if="!pair.alignment.script.length"><td colspan="3">两边采用单位都为空，没有编辑操作</td></tr></tbody></table></div>
      <p>这是采用相同标准化与分单位政策后的文字比较。标准化后相同，不证明原句语义相同；编辑距离最短的对齐也可能不唯一。</p>
    </template>

    <template v-else-if="mode === 'coverage'">
      <p>A—E及其时长和尝试均为作者清单。改变选择规则，或改变E的真实记录状态，观察分数与覆盖一起怎样变化。</p>
      <label :for="uid + '-corpus'">记录与选择政策<select :id="uid + '-corpus'" v-model="corpusKey"><option v-for="(name, k) in corpusNames" :key="k" :value="k">{{ name }}</option></select></label>
      <div class="stats" aria-live="polite"><div><small>子集公共分母错误率</small><strong>{{ pct(corpus.scored_subset.rate) }}</strong><small>{{ corpus.scored_subset.distance }}错 / {{ corpus.scored_subset.N }}单位</small></div><div><small>非空参考行宏平均</small><strong>{{ pct(corpus.scored_subset.macro_nonempty_reference_rate) }}</strong><small>{{ corpus.scored_subset.macro_denominator_rows }}行</small></div><div><small>正式全清单分数</small><strong>{{ corpus.full_manifest_score === null ? '未完成' : pct(corpus.full_manifest_score.rate) }}</strong></div></div>
      <div class="coverage-line">材料 {{ corpus.coverage.scored_items }}/{{ corpus.coverage.manifest_items }} · 时长 {{ corpus.coverage.scored_duration_ms / 1000 }}/{{ corpus.coverage.manifest_duration_ms / 1000 }}秒 · 参考单位 {{ corpus.coverage.scored_reference_units }}/{{ corpus.coverage.manifest_reference_units }}</div>
      <div class="scroll-table" tabindex="0" aria-label="完整材料清单"><table><thead><tr><th>ID / 状态</th><th>参考</th><th>所选尝试</th><th>输出</th></tr></thead><tbody><tr v-for="r in corpus.rows" :key="r.id"><th>{{ r.id }} / {{ states[r.state] ?? r.state }}</th><td>{{ showText(r.reference) }}</td><td>{{ r.selected_attempt ?? '—' }}</td><td>{{ showText(r.hypothesis) }}</td></tr></tbody></table></div>
      <p class="callout">空参考插入仍有{{ corpus.scored_subset.empty_reference_insertions }}次，进入子集错误总数。所有{{ corpus.all_attempts.length }}次尝试都保存在下方记录，未采用的成功与失败没有被抹去。</p>
    </template>

    <footer><span>{{ ['collapse', 'paths', 'posterior'].includes(mode) ? '作者小表 · 浏览器即时算术' : 'Lab105 · 固定保存结果与明确的算术换算' }}。不运行声学模型。</span><button @click="copyRecord">复制当前记录</button><span role="status">{{ copied }}</span></footer>
    <details class="raw-record"><summary>查看当前完整记录</summary><p v-if="mode === 'paths' || mode === 'posterior'">当前计算记录保留14位有效数字；原始实验文件保留其完整数值。</p><pre tabindex="0" aria-label="当前JSON记录">{{ currentJson }}</pre></details>
  </section>
</template>

<style scoped>
.speech-lab{border:1px solid var(--vp-c-divider);border-top:4px solid var(--vp-c-brand-1);border-radius:4px 4px 12px 12px;padding:22px;margin:32px 0;background:var(--vp-c-bg-soft);min-width:0;overflow-wrap:anywhere}
.lab-kicker{font:600 12px var(--vp-font-family-mono);color:var(--vp-c-brand-1);letter-spacing:.07em}
.speech-lab h3{font-family:Georgia,'Noto Serif SC','Songti SC',serif;font-size:22px;line-height:1.5;margin:8px 0 16px;padding:0;border:0}
.speech-lab p{font-size:14px;line-height:1.8}.speech-lab small{font-size:12px;color:var(--vp-c-text-2)}
.controls,.button-row{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}.controls>label{flex:1 1 180px}
label{display:flex;flex-direction:column;gap:7px;font-size:13px;font-weight:600;min-width:0}
select,button{min-height:44px;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);padding:9px 12px;font-size:13px;max-width:100%}
select{width:100%}button{cursor:pointer}button:hover:not(:disabled){border-color:var(--vp-c-brand-1);color:var(--vp-c-brand-1)}button:disabled{opacity:.45;cursor:default}
button:focus-visible,select:focus-visible,input:focus-visible,[tabindex]:focus-visible,summary:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}
input[type=range]{width:100%;min-height:44px;accent-color:var(--vp-c-brand-1)}
.two-column{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:16px 0}.result-card{padding:15px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);border-radius:8px;min-width:0;font-size:13px}
.result-card p{margin:10px 0}.sequence{font:600 22px var(--vp-font-family-mono);color:var(--vp-c-brand-1)}
.path-strip,.token-groups{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}.path-strip>span,.token-groups>div{display:flex;flex-direction:column;gap:5px;align-items:center;min-width:44px;padding:9px;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg)}
.token-groups small{font-family:var(--vp-font-family-mono)}.path-strip>span{font-size:calc(var(--ev-table-unit) * 19)}.path-strip small{font:11px var(--vp-font-family-mono)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:20px 0}.stats>div{border-left:3px solid var(--vp-c-brand-1);padding:3px 12px;display:flex;flex-direction:column;gap:8px}.stats strong{font:600 21px var(--vp-font-family-mono);line-height:1.4}
.scroll-table{max-width:100%;overflow-x:auto;border:1px solid var(--vp-c-divider);border-radius:7px;background:var(--vp-c-bg);margin:14px 0;min-width:0}.scroll-table table{display:table;margin:0;border-collapse:collapse;width:100%;font-size:calc(var(--ev-table-unit) * 13);white-space:nowrap}.scroll-table th,.scroll-table td{padding:10px 12px;border:0;border-bottom:1px solid var(--vp-c-divider);text-align:left}.scroll-table th{font-weight:600}.scroll-table td{font-variant-numeric:tabular-nums}.two-column .scroll-table{margin:0}
.mono{font-family:var(--vp-font-family-mono);font-size:calc(var(--ev-table-unit) * 13)}.preserve{white-space:pre-wrap}.callout,.coverage-line{border-left:3px solid var(--vp-c-brand-1);padding:10px 14px;background:var(--vp-c-bg);font-size:14px}
.prob-track{height:6px;background:var(--vp-c-divider);margin-top:6px;min-width:90px}.prob-track span{display:block;height:100%;background:var(--vp-c-brand-1)}.posterior span{background:var(--vp-c-text-2)}
.timeline{padding:14px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:16px 0;border-radius:8px}.axis{display:flex;justify-content:space-between;font:12px var(--vp-font-family-mono);margin-bottom:10px}.track-row{margin:12px 0}.track-row small{display:block;margin-bottom:5px}.track{height:12px;background:var(--vp-c-divider);border-radius:2px}.track span{display:block;height:100%;background:var(--vp-c-brand-1)}.output .track span{background:var(--vp-c-text-2)}
footer{display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--vp-c-divider);padding-top:16px;margin-top:22px;font-size:12px;color:var(--vp-c-text-2)}footer>span:first-child{flex:1 1 200px}
.raw-record{margin-top:14px;font-size:12px}.raw-record summary{cursor:pointer;min-height:44px;padding:12px 0}.raw-record pre{max-height:300px;overflow:auto;white-space:pre;font:12px/1.7 var(--vp-font-family-mono);padding:14px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:6px}
@media(max-width:640px){.speech-lab{padding:16px 12px}.speech-lab h3{font-size:20px}.two-column{grid-template-columns:1fr}.stats{grid-template-columns:1fr}.controls{flex-direction:column}.controls>label{flex:auto}.scroll-table th,.scroll-table td{padding:9px}.stats strong{font-size:20px}}
</style>
