<script setup>
import { computed, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import saved from '../data/instruction-examples.json'

const props = defineProps({ mode: { type: String, default: 'evidence' } })
const uid = useId()
const headings = {
  evidence: ['01 / 原件与证据', '同一幅图，问题改变了什么'],
  graph: ['02 / 来源关系', '比较题会把哪些资料连起来'],
  mixture: ['03 / 配比的单位', '记录占比与目标占比一起看'],
  labels: ['04 / 监督位置', '输入没变，训练目标可以改变'],
  batch: ['05 / 批次归属', '一行文字，可能对应零张或多张图'],
  preference: ['06 / 明确修订', '从原始码点找到实际目标token'],
  scoring: ['07 / 分开评价', '数字对了，页码也对了吗'],
}
const mode = computed(() => headings[props.mode] ? props.mode : 'evidence')
const evidenceId = ref('G01-R1')
const evidence = computed(() => saved.evidence.find(x => x.id === evidenceId.value))
const image = key => saved.images[key]
const imageUrl = key => withBase(image(key).url)
const connected = ref(false), bSplit = ref('dev')
const components = computed(() => {
  const nodes = saved.graph.nodes.map(n => ({ ...n, split: n.id === 'B' ? bSplit.value : n.split }))
  const owner = Object.fromEntries(nodes.map(n => [n.id, n.id]))
  function root(id) { while (owner[id] !== id) id = owner[id]; return id }
  const edges = [...saved.graph.fixed_edges, ...(connected.value ? [saved.graph.optional_edge] : [])]
  for (const [a, b] of edges) owner[root(b)] = root(a)
  const groups = {}
  for (const node of nodes) (groups[root(node.id)] ||= []).push(node)
  return Object.values(groups).map(items => ({ items, conflict: new Set(items.map(n => n.split)).size > 1 }))
})
const graphConflict = computed(() => components.value.some(c => c.conflict))
const shortCount = ref(1), longCount = ref(1)
const count = n => Math.max(1, Math.min(12, Math.round(Number(n) || 1)))
const mixture = computed(() => {
  const short = count(shortCount.value), long = count(longCount.value), m = saved.mixture
  const shortTargets = short * m.short_targets, longTargets = long * m.long_targets
  return { short, long, records: short + long, shortTargets, longTargets, targets: shortTargets + longTargets,
    recordShare: long / (short + long), targetShare: longTargets / (shortTargets + longTargets),
    tokenMean: (shortTargets * m.short_mean_loss + longTargets * m.long_mean_loss) / (shortTargets + longTargets),
    recordMean: (short * m.short_mean_loss + long * m.long_mean_loss) / (short + long) }
})
const labelId = ref('G01-R3'), policy = ref('last_assistant'), position = ref(121)
const labelRecord = computed(() => saved.labels[labelId.value])
const labelValue = computed(() => labelRecord.value.labels[policy.value][position.value])
const targetPositions = computed(() => labelRecord.value.labels[policy.value].flatMap((n, i) => n === -100 ? [] : [i]))
const tokenWindow = computed(() => {
  const start = Math.max(0, Math.min(labelRecord.value.length - 7, position.value - 3))
  return Array.from({ length: Math.min(7, labelRecord.value.length) }, (_, i) => i + start)
})
function labelRole(index) {
  const r = labelRecord.value, span = r.spans.find(s => s.start <= index && index < s.end_exclusive)
  if (span) return (span === r.spans.at(-1) ? '最后助手' : '历史助手') + (index === span.end_exclusive - 1 ? ' / im_end' : ' / 答案')
  return ({ 151655: '视觉位置', 151652: '图像开始', 151653: '图像结束', 151644: '轮次开始', 151645: '条件轮结束' })[r.input_ids[index]] || '条件文字 / 角色 / 换行'
}
function nextTarget(direction) {
  position.value = direction > 0 ? targetPositions.value.find(i => i > position.value) ?? targetPositions.value[0]
    : targetPositions.value.findLast(i => i < position.value) ?? targetPositions.value.at(-1)
}
watch(labelId, () => { position.value = labelRecord.value.spans[0].start })
const padding = ref('right')
const batch = computed(() => saved.batch[padding.value])
const prefId = ref('P01'), scoreId = ref('Q13')
const preference = computed(() => saved.preferences[prefId.value])
const score = computed(() => saved.scoring[scoreId.value].score)
const formatNumber = n => Number.isInteger(n) ? String(n) : n.toFixed(4)
const percent = n => `${(n * 100).toFixed(1)}%`
const judgment = value => value === null ? '未自动判断' : value ? '是' : '否'
const range = values => `[${values[0]}, ${values[1]})`
const branchName = name => name === 'chosen' ? 'chosen · 偏好的回答' : 'rejected · 对照回答'
const modeName = name => name === 'response_preference' ? '完整回答偏好' : '明确片段修订'
const codepoint = char => `U+${char.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}`
const scoreLabel = (key, item) => `${key} · ${item.score.id} · ${(item.score.raw_prediction ?? '错误，无文本').replace(/\n/g, '↵').slice(0, 24)}`
const snapshot = computed(() => {
  if (mode.value === 'evidence') return { ...evidence.value, image: { id: evidence.value.image, ...image(evidence.value.image) } }
  if (mode.value === 'graph') return { kind: 'authored graph', ...saved.graph, comparison_edge_enabled: connected.value, b_split: bSplit.value, components: components.value }
  if (mode.value === 'mixture') return { ...saved.mixture, ...mixture.value }
  if (mode.value === 'labels') return { ...labelRecord.value, selected_policy: policy.value, selected_position: position.value }
  if (mode.value === 'batch') return { padding: padding.value, ...batch.value }
  if (mode.value === 'preference') return preference.value
  return { kind: 'authored scoring fixture, not a model answer', ...saved.scoring[scoreId.value], aggregate_authored_example: saved.aggregate }
})
const copied = ref(''); let copyEpoch = 0
watch([evidenceId, connected, bSplit, shortCount, longCount, labelId, policy, position, padding, prefId, scoreId], () => { copied.value = ''; copyEpoch++ })
async function copy() {
  const epoch = ++copyEpoch
  try { await navigator.clipboard.writeText(JSON.stringify(snapshot.value, null, 2)); if (epoch === copyEpoch) copied.value = '已复制当前完整记录' }
  catch { if (epoch === copyEpoch) copied.value = '复制未完成；可展开原始记录手动复制' }
}
</script>

<template>
  <section class="instruction-lab" :data-mode="mode" :aria-label="headings[mode][1]">
    <header><p class="kicker">{{ headings[mode][0] }}</p><p class="widget-title">{{ headings[mode][1] }}</p></header>

    <template v-if="mode === 'evidence'">
      <label :for="`evidence-${uid}`">查看问题<select :id="`evidence-${uid}`" v-model="evidenceId"><option v-for="item in saved.evidence" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option></select></label>
      <div class="evidence-grid"><figure><img class="no-viewer main-image" :src="imageUrl(evidence.image)" :alt="`${evidence.image}：这道题实际可见的原创图片`"><figcaption>实际可见：{{ evidence.image }} · {{ image(evidence.image).width }}×{{ image(evidence.image).height }}<br><a :href="imageUrl(evidence.image)" target="_blank" rel="noopener">查看原始像素</a></figcaption></figure><div><p class="field-label">用户问题</p><p>{{ evidence.question }}</p><p class="field-label">经证据审核的作者答案</p><p class="answer" data-value="evidence-answer">{{ evidence.answer }}</p><p class="hint">ID用于追溯资料，不作为模型提示中的文件名文字。</p></div></div>
      <template v-if="evidence.witnesses.length"><p class="field-label">两份审核见证：隐藏值不同，送入模型的裁剪相同</p><div class="witnesses"><figure v-for="w in evidence.witnesses" :key="w.id"><img class="no-viewer" :src="imageUrl(w.id)" :alt="`审核原件：隐藏VALUE为${w.hidden_value}`"><figcaption>隐藏VALUE={{ w.hidden_value }}<br>审核原件，不交给模型</figcaption></figure></div></template>
      <p class="source-note">图像按原文件字节复制；这里没有OCR或模型生成。</p>
    </template>

    <template v-else-if="mode === 'graph'">
      <label class="check-control"><input v-model="connected" type="checkbox">加入同时比较A与B的题</label>
      <label :for="`split-${uid}`">B原件的划分<select :id="`split-${uid}`" v-model="bSplit"><option value="dev">dev：开发集</option><option value="train">train：训练集</option></select></label>
      <svg class="graph" viewBox="0 0 500 220" role="img" :aria-label="`资料关系图，${components.length}个连通分量`"><path d="M80 80 L250 30 M80 80 L250 140"/><path v-if="connected" class="comparison-edge" d="M80 80 L420 80"/><g v-for="node in [{x:80,y:80,t:'A原图'},{x:250,y:30,t:'A裁剪'},{x:250,y:140,t:'A重编码'},{x:420,y:80,t:'B原图'},{x:420,y:185,t:'C原图'}]" :key="node.t"><rect :x="node.x-65" :y="node.y-23" width="130" height="46" rx="4"/><text :x="node.x" :y="node.y+7">{{ node.t }}</text></g></svg>
      <p class="result" data-value="component-count">{{ components.length }}个连通分量 · {{ graphConflict ? '发现跨划分分量' : '没有分量跨越不同划分' }}</p>
      <ul class="component-list"><li v-for="(component, i) in components" :key="i" :class="{ conflict: component.conflict }"><strong>分量{{ i+1 }}</strong><span>{{ component.items.map(n => `${n.label}（${n.split}）`).join('、') }}</span><b v-if="component.conflict">跨train/dev：应拒绝当前划分</b></li></ul>
      <p class="hint">这是作者给定的简化关系图，不修改冻结数据。改变B的划分意味着重新设计开发范围；C与A共享模板，不自动连为同一原件。</p>
    </template>

    <template v-else-if="mode === 'mixture'">
      <div class="controls"><label :for="`short-${uid}`">短记录数量（每条2目标，均值loss=1）<input :id="`short-${uid}`" v-model.number="shortCount" type="number" min="1" max="12" step="1" @change="shortCount=count(shortCount)"></label><label :for="`long-${uid}`">长记录数量（每条6目标，均值loss=3）<input :id="`long-${uid}`" v-model.number="longCount" type="number" min="1" max="12" step="1" @change="longCount=count(longCount)"></label></div>
      <div class="mix-bar" role="img" :aria-label="`长记录占记录${percent(mixture.recordShare)}，占目标${percent(mixture.targetShare)}`"><p>按记录数看 <strong>{{ percent(mixture.recordShare) }}</strong> 是长记录</p><div class="bar"><span :style="{ width: percent(1-mixture.recordShare) }">短</span><span class="long" :style="{ width: percent(mixture.recordShare) }">长</span></div><p>按目标数看 <strong>{{ percent(mixture.targetShare) }}</strong> 来自长记录</p><div class="bar"><span :style="{ width: percent(1-mixture.targetShare) }">短</span><span class="long" :style="{ width: percent(mixture.targetShare) }">长</span></div></div>
      <dl class="metrics"><div><dt>目标等权 · 分母{{ mixture.targets }}</dt><dd data-value="token-mean">{{ formatNumber(mixture.tokenMean) }}</dd></div><div><dt>记录等权 · 分母{{ mixture.records }}</dt><dd data-value="record-mean">{{ formatNumber(mixture.recordMean) }}</dd></div></dl>
      <p class="hint">同一个固定更新窗的两种目标；这些loss是作者给定算术。它没有模拟随机采样的长期期望，也没有运行训练。</p>
    </template>

    <template v-else-if="mode === 'labels'">
      <div class="controls"><label :for="`label-case-${uid}`">实际记录<select :id="`label-case-${uid}`" v-model="labelId"><option value="G01-R3">G01-R3 · 三轮历史</option><option value="G01-R1">G01-R1 · 单图字段</option><option value="T01-R1">T01-R1 · 纯文字</option></select></label><label :for="`policy-${uid}`">监督策略<select :id="`policy-${uid}`" v-model="policy"><option value="last_assistant">只监督最后助手</option><option value="all_assistant">监督全部助手轮</option></select></label></div>
      <p class="result" data-value="target-count">{{ labelRecord.length }}个输入位置 · {{ labelRecord.targets[policy] }}个有效目标</p>
      <label :for="`position-${uid}`">检查位置{{ position }}<input :id="`position-${uid}`" v-model.number="position" type="range" min="0" :max="labelRecord.length-1" step="1"></label>
      <div class="button-row"><button type="button" @click="position=labelRecord.spans[0].start">第一个助手答案</button><button type="button" @click="position=labelRecord.spans.at(-1).start">最后助手答案</button><button v-if="labelRecord.images.length" type="button" @click="position=labelRecord.images[0].token_interval[0]">第一个视觉位置</button><button type="button" @click="nextTarget(-1)">上一目标</button><button type="button" @click="nextTarget(1)">下一目标</button></div>
      <div class="scroll" role="region" tabindex="0" aria-label="标签局部窗口，可横向滚动"><table><caption>当前位置附近的7个位置</caption><thead><tr><th>位置</th><th>input ID</th><th>所在区域</th><th>label</th></tr></thead><tbody><tr v-for="i in tokenWindow" :key="i" :class="{ active:i===position }"><th scope="row">{{ i }}</th><td>{{ labelRecord.input_ids[i] }}</td><td>{{ labelRole(i) }}</td><td>{{ labelRecord.labels[policy][i] }}</td></tr></tbody></table></div>
      <p class="detail" aria-live="polite" data-value="prediction-position">{{ labelValue === -100 ? `位置${position}不是预测目标，仍可作为输入条件。` : `logit位置${position-1} → 目标位置${position}，目标ID为${labelValue}。` }}</p>
    </template>

    <template v-else-if="mode === 'batch'">
      <div class="button-row" role="group" aria-label="填充方向"><button type="button" :aria-pressed="padding==='right'" @click="padding='right'">右padding</button><button type="button" :aria-pressed="padding==='left'" @click="padding='left'">左padding</button></div>
      <p class="result" data-value="batch-counts">{{ batch.shape.join('×') }}的序列数组 · {{ batch.targets }}个ALL目标 · {{ batch.patches }}行patch</p>
      <div class="scroll" role="region" tabindex="0" aria-label="批次行与图像区间，可横向滚动"><table><caption>区间均为左闭右开；显示已保存CPU机制批次</caption><thead><tr><th>行 / 记录</th><th>有效区间</th><th>padding</th><th>图像顺序</th><th>patch区间</th><th>目标数</th><th>目标位置</th></tr></thead><tbody><tr v-for="row in batch.rows" :key="row.id"><th scope="row">{{ row.row }} / {{ row.id }}</th><td>{{ range(row.valid_interval) }}</td><td>{{ row.padding }}</td><td>{{ row.images.join(' → ') || '没有图片' }}</td><td>{{ range(row.patch_interval) }}</td><td>{{ row.targets }}</td><td>{{ row.target_positions.join(', ') }}</td></tr></tbody></table></div>
      <p class="hint">只看形状无法发现两图patch被交换。纯文字行没有虚拟图像；当前表展示存放位置，原词表ID见监督交互。</p>
    </template>

    <template v-else-if="mode === 'preference'">
      <label :for="`preference-${uid}`">修订或回答偏好<select :id="`preference-${uid}`" v-model="prefId"><option v-for="item in saved.preferences" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option></select></label>
      <p>{{ preference.question }}</p><p class="hint">{{ preference.split === 'mechanism' ? '字符机制算例，不用于视觉偏好训练' : `来源组用途：${preference.split}；图序：${preference.image_order.join(' → ')}` }}</p>
      <div class="branches"><article v-for="(branch,name) in preference.branches" :key="name"><h4>{{ branchName(name) }}</h4><p class="marked-answer"><template v-for="(char,i) in Array.from(branch.raw_answer)" :key="i"><mark v-if="branch.changed_codepoints.includes(i)" :title="`原码点${i} · ${codepoint(char)}`">{{ char }}</mark><span v-else>{{ char }}</span></template></p><p class="numeric">{{ branch.target_count }}目标 · 权重和{{ branch.weight_sum }}<br>{{ modeName(branch.mode) }}</p><p v-if="branch.raw_answer!==branch.nfc_answer" class="hint">NFC显示：{{ branch.nfc_answer }}；原码点仍单独保留。</p></article></div>
      <div v-for="(branch,name) in preference.branches" :key="name" class="scroll" role="region" tabindex="0" :aria-label="`${branchName(name)}实际token与原码点，可横向滚动`"><table><caption>{{ branchName(name) }}：与修订交叠的整个token权重5，其余目标1</caption><thead><tr><th>完整序列位置</th><th>token ID</th><th>原文覆盖</th><th>原码点</th><th>权重</th></tr></thead><tbody><tr v-for="token in branch.tokens" :key="token.position" :class="{ active:token.weight>1 }"><th scope="row">{{ token.position }}</th><td>{{ token.id }}</td><td>{{ token.source_text }}</td><td>{{ token.original_codepoints.join(', ') || '终止标记，无原文字符' }}</td><td>{{ token.weight }}</td></tr></tbody></table></div>
      <p class="hint">高亮表示原始修订码点；表格显示实际token覆盖，可能包括未改字符。完整回答偏好不自动推断人工片段；这里没有新模型分数。</p>
    </template>

    <template v-else-if="mode === 'scoring'">
      <label :for="`score-${uid}`">作者给定的评分反例<select :id="`score-${uid}`" v-model="scoreId"><option v-for="(item,key) in saved.scoring" :key="key" :value="key">{{ scoreLabel(key,item) }}</option></select></label>
      <p class="field-label">本题问题</p><p>{{ saved.scoring[scoreId].target.question }}</p>
      <p class="numeric" data-value="reference-fields">参考字段：{{ Object.entries(saved.scoring[scoreId].target.fields).map(([key,value]) => `${key}=${value}`).join(' · ') }}</p>
      <p class="field-label">原始回答（不自动清理）</p><pre class="prediction">{{ score.raw_prediction ?? '（没有文本）' }}</pre>
      <dl class="score-metrics"><div><dt>正常EOS结束</dt><dd>{{ judgment(score.normal_completion) }}</dd></div><div><dt>原文字面相等</dt><dd>{{ judgment(score.raw_exact) }}</dd></div><div><dt>格式合法</dt><dd>{{ judgment(score.format_valid) }}</dd></div><div><dt>约定字段全对</dt><dd>{{ judgment(score.factual_all) }}</dd></div><div><dt>满足交付条件</dt><dd data-value="score-success">{{ judgment(score.success) }}</dd></div></dl>
      <div v-if="score.supported_fields" class="field-results"><span v-for="(ok,key) in score.supported_fields" :key="key" :class="{ incorrect:!ok }">{{ key }}：{{ ok ? '✓ 符合证据' : '× 不符' }}</span></div>
      <p v-if="score.manual_review" class="detail">需人工复核；当前规则不能自动接受这份表述。</p><p v-if="score.false_abstention" class="detail">这是可回答题上的明确弃答，单独计为误弃答。</p>
      <p class="result" data-value="denominators">另一个完整作者汇总例：{{ saved.aggregate.successful }}/{{ saved.aggregate.registered }}总体通过，{{ saved.aggregate.successful }}/{{ saved.aggregate.normal_completions }}为正常结束条件下通过；错误和缺失仍在完整分母中。</p>
      <p class="hint">这些是作者构造的评分输入，不是模型回答或准确率。null表示未自动取得可比较字段，不等于一般语义判断为假。</p>
    </template>

    <div class="copy-row"><button type="button" @click="copy">复制当前记录</button><span role="status">{{ copied }}</span></div>
    <details class="raw"><summary>展开当前完整记录</summary><pre>{{ JSON.stringify(snapshot,null,2) }}</pre></details>
    <p class="source-note">Lab102保存的原件、处理器与评分记录；关系图和配比是明确的作者算例。页面操作不运行模型。</p>
  </section>
</template>

<style scoped>
.instruction-lab{min-width:0;margin:30px 0;padding:22px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--vp-c-brand-1);border-radius:4px 4px 12px 12px;background:var(--vp-c-bg-soft)}
.instruction-lab p{margin:10px 0}.kicker{font:12px var(--vp-font-family-mono);letter-spacing:.05em;color:var(--vp-c-brand-1)}.widget-title{font:600 22px/1.5 Georgia,'Noto Serif SC','Songti SC',serif}.field-label{font-size:12px;color:var(--vp-c-text-2);letter-spacing:.03em}.hint,figcaption,.source-note{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.answer{font:600 20px/1.6 Georgia,'Noto Serif SC','Songti SC',serif}
label{display:block;min-width:0;margin:12px 0;font-size:13px;line-height:1.8}select,input[type=number]{display:block;box-sizing:border-box;width:100%;max-width:100%;min-height:44px;margin-top:5px;padding:8px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.check-control{display:flex;align-items:center;gap:10px;min-height:44px}.check-control input{width:20px;height:20px;accent-color:var(--vp-c-brand-1)}
button{min-height:44px;padding:8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);font-size:12px;line-height:1.5;color:var(--vp-c-text-1);cursor:pointer}button[aria-pressed=true]{outline:2px solid var(--vp-c-brand-1);outline-offset:1px}button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible,.scroll:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}.button-row{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}input[type=range]{display:block;width:100%;height:40px;accent-color:var(--vp-c-brand-1)}
.evidence-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);gap:20px;align-items:center}figure{margin:12px 0;min-width:0}figure img{display:block;margin:0 auto!important;width:auto;max-width:100%;height:auto;max-height:280px;border-radius:0!important}.witnesses{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.witnesses img{max-height:190px}figcaption{text-align:center;margin-top:8px}figcaption a{display:inline-flex;align-items:center;min-height:44px}
.graph{display:block;width:100%;height:auto;max-height:240px;margin:14px 0}.graph path{stroke:var(--vp-c-text-3);stroke-width:3;fill:none}.graph .comparison-edge{stroke:var(--vp-c-brand-1);stroke-dasharray:7 5}.graph rect{fill:var(--vp-c-bg);stroke:var(--vp-c-divider);stroke-width:2}.graph text{fill:var(--vp-c-text-1);font:22px var(--vp-font-family-base);text-anchor:middle}.component-list{list-style:none;padding:0!important}.component-list li{display:grid;gap:5px;margin:10px 0;padding:10px 12px;background:var(--vp-c-bg);border-left:3px solid var(--vp-c-brand-1);font-size:12px;line-height:1.8}.component-list li.conflict{border-color:var(--vp-c-warning-1)}
.result{padding:10px 0;border-top:1px solid var(--vp-c-divider);font:13px/1.9 var(--vp-font-family-mono)}.metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0}.metrics dt{font-size:12px;color:var(--vp-c-text-2)}.metrics dd{margin:0;font:26px/1.6 var(--vp-font-family-mono)}.mix-bar{font-size:12px}.bar{height:30px;display:flex;overflow:hidden;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg)}.bar span{display:flex;align-items:center;justify-content:center;overflow:hidden;white-space:nowrap;background:var(--vp-c-brand-soft);min-width:0}.bar span.long{background:var(--vp-c-brand-1);color:var(--vp-c-bg)}
.scroll{min-width:0;max-width:100%;overflow-x:auto;margin:14px 0;padding:5px}.scroll table{display:table;min-width:100%;width:max-content;margin:0;border-collapse:separate;border-spacing:2px;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.scroll caption{text-align:left;padding-bottom:8px;color:var(--vp-c-text-2);font-family:var(--vp-font-family-base)}.scroll th,.scroll td{border:1px solid var(--vp-c-divider);padding:7px 9px;white-space:nowrap}.scroll tr{background:var(--vp-c-bg);border:0}.scroll tr.active{background:var(--vp-c-brand-soft);outline:1px solid var(--vp-c-brand-1)}.scroll th{font-weight:500}.detail{padding:12px 14px;background:var(--vp-c-bg);border-left:3px solid var(--vp-c-brand-1);font-size:13px;line-height:1.8;overflow-wrap:anywhere}
.branches{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:16px 0}.branches article{padding:12px;background:var(--vp-c-bg);border-top:2px solid var(--vp-c-brand-1);min-width:0}.branches h4{font-size:13px;margin:0 0 10px!important}.marked-answer{font:18px/1.9 var(--vp-font-family-mono);overflow-wrap:anywhere}.marked-answer mark{background:var(--vp-c-brand-soft);color:var(--vp-c-text-1);text-decoration:underline;text-decoration-color:var(--vp-c-brand-1);text-underline-offset:4px}.numeric{font:12px/1.8 var(--vp-font-family-mono)}
.prediction{white-space:pre-wrap!important;overflow-wrap:anywhere;padding:12px;background:var(--vp-c-bg);font:13px/1.8 var(--vp-font-family-mono)}.score-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;font-size:12px}.score-metrics div{padding:9px 0;border-bottom:1px solid var(--vp-c-divider)}.score-metrics dt{color:var(--vp-c-text-2)}.score-metrics dd{margin:4px 0 0;font-weight:600}.field-results{display:flex;gap:8px;flex-wrap:wrap;font:12px/1.8 var(--vp-font-family-mono)}.field-results span{padding:5px 8px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}.field-results span.incorrect{border-color:var(--vp-c-warning-1)}
.copy-row{display:flex;align-items:center;flex-wrap:wrap;gap:10px;font-size:12px;margin-top:20px}.raw summary{min-height:44px;padding:12px 0;cursor:pointer;font-size:12px}.raw pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:320px;overflow-y:auto;padding:12px;background:var(--vp-c-bg);font:11px/1.8 var(--vp-font-family-mono)}.source-note{border-top:1px solid var(--vp-c-divider);padding-top:12px}
@media(max-width:640px){.instruction-lab{padding:16px 12px}.widget-title{font-size:20px}.controls,.evidence-grid,.branches{grid-template-columns:1fr;gap:8px}.main-image{max-height:240px}.metrics dd{font-size:23px}.graph text{font-size:24px}.detail{padding:10px}.branches article{padding:10px}.evidence-grid>div>p:first-child{margin-top:0}}
</style>
