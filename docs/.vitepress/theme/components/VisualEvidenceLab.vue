<script setup>
import { computed, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import saved from '../data/visual-evidence-examples.json'
import { parseFinite, captionMetrics, constantBinary } from '../utils/visual-evidence.mjs'

const props = defineProps({ mode: { type: String, default: 'contrast' } })
const uid = useId()
const headings = {
  contrast: ['01 / 问题与变化', '图变了，这道题的答案该变吗？'],
  witness: ['02 / 未知的依据', '两种原件，能留下同一张遮挡图'],
  caption: ['03 / 两个分母', '一句话少说了什么，又多说了什么？'],
  answers: ['04 / 解析与基线', '先看原话怎样变成一个分数'],
  judge: ['05 / 分开核查', '答案、解释和引用位置分别看'],
  processor: ['06 / 真正进入模型之前', '顺着文件、像素和输入位置往下找'],
  aggregate: ['07 / 完整任务', '一条答对，不等于一组通过'],
}
const mode = computed(() => headings[props.mode] ? props.mode : 'contrast')
const conditionNames = { base: '原图', change: '改变目标 / 图序', side: '改变旁边部分', mask: '遮挡关键区域', no_image: '不发送图片', bytes: '仅改PNG附加信息', repeat: '重复发送A卡' }
const relationNames = { invariant: '答案应保持', answer_change: '答案应变化', insufficient_evidence: '这道题应变为未知' }
const stateNames = { ok: '正常完成', invalid: '格式不接受', length: '达到长度上限', error: '作者错误占位', missing: '注册项缺失' }
const imageUrl = key => withBase(saved.images[key].url)
const answerText = value => ({ yes: 'yes · 肯定', no: 'no · 否定', unknown: 'unknown · 无法确定' })[value] ?? String(value)
const fraction = r => r.value === null ? `未定义（${r.numerator}/${r.denominator}）` : `${r.numerator} / ${r.denominator} · ${(r.value * 100).toFixed(1)}%`
const interval = pair => `[${pair[0]}, ${pair[1]})`
const familyId = ref('S01'), questionId = ref('Q2'), condition = ref('change'), reveal = ref(false)
const family = computed(() => saved.families.find(f => f.id === familyId.value))
const baseRecord = computed(() => saved.records[`${familyId.value}-${questionId.value}-base`])
const changedRecord = computed(() => saved.records[`${familyId.value}-${questionId.value}-${condition.value}`])
const relation = computed(() => saved.edges.find(e => e.base === baseRecord.value.id && e.changed === changedRecord.value.id))
watch(familyId, () => { questionId.value = 'Q1'; condition.value = 'change' })
watch([familyId, questionId, condition], () => { reveal.value = false })
const witnessId = ref('S05'), showOriginals = ref(false)
const witness = computed(() => saved.witnesses.find(w => w.family === witnessId.value))
watch(witnessId, () => { showOriginals.value = false })
const captionId = ref('original')
const caption = computed(() => saved.caption.find(c => c.id === captionId.value))
const captionResult = computed(() => captionMetrics(caption.value.rows))
const parserId = ref('P01'), rawAnswer = ref('No.'), answerKind = ref('boolean'), positives = ref(4), constant = ref('yes')
watch(parserId, () => { rawAnswer.value = saved.legacy_parser.find(p => p.id === parserId.value).text })
const legacy = computed(() => saved.legacy_parser.find(p => p.text === rawAnswer.value))
const parsed = computed(() => parseFinite(rawAnswer.value, answerKind.value))
const binary = computed(() => constantBinary(Math.max(0, Math.min(8, Number(positives.value) || 0)), constant.value))
const judgeId = ref('reason'), revealJudge = ref(false)
const judge = computed(() => saved.judges.find(j => j.id === judgeId.value))
watch(judgeId, () => { revealJudge.value = false })
const processorView = ref('identity'), budget = ref('low'), budgetItem = ref('S01-Q1-base')
const geometry = computed(() => saved.processor.budgets[budget.value])
const budgetTokens = computed(() => budget.value === 'low' ? saved.processor.selected[budgetItem.value]?.rows[0].input_tokens : saved.processor.checks.I02.encodings.find(e => e.id === budgetItem.value && e.budget === budget.value)?.input_tokens)
const identityId = ref('bytes')
const identityCases = computed(() => ({
  bytes: { label: 'PNG附加信息改变', file: '不同', rgb: '相同', ids: '相同', processed: '相同', note: 'S01-base与S01-bytes：换了文件字节，图像内容和全部处理数组未变。', data: saved.processor.checks.I04 },
  pixel: { label: '一个通道只改1级', file: '没有另存PNG', rgb: '不同', ids: '相同', processed: '相同', note: '坐标(180,220)红通道200→201，默认缩放后全部数组相同；没有改语义金标。', data: saved.processor.checks.I09 },
  swap: { label: 'A卡、B卡交换顺序', file: '原文件未改，顺序改变', rgb: '有序内容不同', ids: '相同', processed: '不同，两个块反序', note: '两张卡尺寸相同，文字位置不变；只比较input_ids会漏掉真正的视觉变化。', data: saved.processor.checks.I05 },
}))
const identityCase = computed(() => identityCases.value[identityId.value])
const scoreId = ref('A06'), groupId = ref('S01-Q2')
const score = computed(() => saved.scores.find(s => s.id === scoreId.value))
const selectedGroup = computed(() => score.value.groups.find(g => g.id === groupId.value))
const selectedRows = computed(() => selectedGroup.value.required_members.map(id => ({ ...score.value.rows.find(r => r.id === id), reference: saved.records[id] })))
const selectedEdges = computed(() => score.value.edges.filter(e => selectedGroup.value.required_members.includes(e.base)))
const groupQuestion = id => saved.records[id + '-base'].question.split('\n').at(-1)
const snapshot = computed(() => {
  if (mode.value === 'contrast') return { kind: 'authored reference', base: baseRecord.value, changed: changedRecord.value, relation: relation.value }
  if (mode.value === 'witness') return witness.value
  if (mode.value === 'caption') return { kind: 'authored three-name example', ...caption.value, metrics: captionResult.value }
  if (mode.value === 'answers') return { raw: rawAnswer.value, kind: answerKind.value, saved_legacy_result: legacy.value ?? null, browser_finite_parse: parsed.value, authored_binary_example: { positives: positives.value, total: 8, constant: constant.value, ...binary.value } }
  if (mode.value === 'judge') return { kind: 'authored review example, no judge API', ...judge.value }
  if (mode.value === 'processor') return processorView.value === 'identity' ? identityCase.value : processorView.value === 'batch' ? saved.processor.batch : { budget: budget.value, id: budgetItem.value, geometry: geometry.value, tokens: budgetTokens.value }
  return { kind: 'saved authored scoring run', fixture: scoreId.value, summary: score.value.summary, group: selectedGroup.value, rows: selectedRows.value, edges: selectedEdges.value }
})
const sourceNotes = { contrast: '作者问题与参考答案；原图按文件字节复制，没有模型回答。', witness: '作者见证；五组遮挡后的RGB均已逐字节核对相同。', caption: '本书三个对象名的手算演示，不是COCO上的CHAIR实测。', answers: '旧解析结果来自保存的CPU探针；有限语法和八题基线在浏览器计算。', judge: '作者构造的审阅例，不调用裁判API，也不自动识图。', processor: '展示已保存的真实processor结果；生成后缀是作者拼接的token。', aggregate: '全部为作者回答表的保存评分，不是模型性能。' }
const copied = ref(''); let epoch = 0
watch([familyId, questionId, condition, witnessId, captionId, parserId, rawAnswer, answerKind, positives, constant, judgeId, processorView, budget, budgetItem, identityId, scoreId, groupId], () => { copied.value = ''; epoch++ })
async function copyData() {
  const current = ++epoch
  try { await navigator.clipboard.writeText(JSON.stringify(snapshot.value, null, 2)); if (current === epoch) copied.value = '已复制此处数据' }
  catch { if (current === epoch) copied.value = '可展开下方数据，手动选择复制' }
}
</script>

<template>
  <section class="evidence-lab" :data-mode="mode" :aria-label="headings[mode][1]">
    <header><p class="kicker">{{ headings[mode][0] }}</p><p class="widget-title">{{ headings[mode][1] }}</p></header>

    <template v-if="mode === 'contrast'">
      <div class="controls"><label :for="`family-${uid}`">选择原件族<select :id="`family-${uid}`" v-model="familyId"><option v-for="f in saved.families" :key="f.id" :value="f.id">{{ f.id }} · {{ f.title }}</option></select></label><label :for="`condition-${uid}`">改变哪一项<select :id="`condition-${uid}`" v-model="condition"><option v-for="c in family.conditions.filter(c => c !== 'base')" :key="c" :value="c">{{ conditionNames[c] }}</option></select></label></div>
      <label :for="`question-${uid}`">保持同一个问题<select :id="`question-${uid}`" v-model="questionId"><option v-for="q in family.questions" :key="q.id" :value="q.id">{{ q.id }} · {{ q.text }}</option></select></label>
      <p class="question">{{ baseRecord.question.split('\n').at(-1) }}</p>
      <div class="pair"><article v-for="(r,i) in [baseRecord, changedRecord]" :key="r.id"><p class="eyebrow">{{ i === 0 ? '原始条件' : conditionNames[condition] }}</p><div v-if="r.image_order.length" class="pictures"><figure v-for="(key, occurrence) in r.image_order" :key="occurrence"><img class="no-viewer" :src="imageUrl(key)" :alt="`第${occurrence+1}张：${saved.images[key].alt}`" width="640" height="480" loading="lazy"><figcaption v-if="r.image_order.length > 1">第{{ occurrence+1 }}张</figcaption></figure></div><div v-else class="no-image">此条件没有发送图片</div><p v-if="reveal" class="answer" data-value="reference-answer">{{ answerText(r.gold) }}</p></article></div>
      <button type="button" class="primary" :aria-expanded="reveal" @click="reveal=!reveal">{{ reveal ? '收起参考答案' : '显示参考答案' }}</button>
      <p v-if="reveal" class="finding" data-value="relation">{{ relationNames[relation.expected_relation] }}。这条关系属于当前问题，换一道题可能不同。</p>
    </template>

    <template v-else-if="mode === 'witness'">
      <label :for="`witness-${uid}`">换一种证据缺口<select :id="`witness-${uid}`" v-model="witnessId"><option v-for="w in saved.witnesses" :key="w.family" :value="w.family">{{ w.family }} · {{ saved.families.find(f=>f.id===w.family).title }}</option></select></label>
      <p class="question">{{ witness.question }}</p>
      <figure class="masked"><img class="no-viewer" :src="imageUrl(witness.masked[0])" :alt="saved.images[witness.masked[0]].alt" width="640" height="480" loading="lazy"><figcaption>当前可见内容 · 参考答案：unknown</figcaption></figure>
      <button type="button" class="primary" :aria-expanded="showOriginals" @click="showOriginals=!showOriginals">{{ showOriginals ? '收起隐藏原件' : '查看两种隐藏原件' }}</button>
      <div v-if="showOriginals" class="pair"><figure v-for="(key,i) in witness.originals" :key="key"><img class="no-viewer" :src="imageUrl(key)" :alt="`审核原件${i+1}：${saved.images[key].alt}`" width="640" height="480"><figcaption>原件{{ i+1 }}：{{ answerText(witness.answers[i]) }}<br>仅供审核，不交给遮挡条件下的模型</figcaption></figure></div>
      <p class="finding">{{ witness.note }}</p>
    </template>

    <template v-else-if="mode === 'caption'">
      <label :for="`caption-${uid}`">改变描述表<select :id="`caption-${uid}`" v-model="captionId"><option v-for="c in saved.caption" :key="c.id" :value="c.id">{{ c.label }}</option></select></label>
      <p class="hint">图中有圆和方形，没有三角形；这里只检查这三个对象名。</p>
      <ol class="caption-list"><li v-for="(row,i) in caption.rows" :key="i"><p>{{ row.text }}</p><div class="tags"><span v-for="(mention,j) in row.mentions" :key="j" :class="{ unsupported: row.unsupported.includes(mention) }">{{ mention }}{{ row.unsupported.includes(mention) ? ' · 不受支持' : '' }}</span><span v-if="!row.mentions.length">没有对象提及</span></div></li></ol>
      <dl class="metrics"><div><dt>错误提及 / 全部提及</dt><dd data-value="caption-i">{{ fraction(captionResult.mentions) }}</dd></div><div><dt>含错误描述 / 全部描述</dt><dd data-value="caption-s">{{ fraction(captionResult.captions) }}</dd></div></dl>
      <p class="finding">删掉空泛描述会改变描述数，未必改变对象提及数；没有对象提及时，提及级分母为0。</p>
    </template>

    <template v-else-if="mode === 'answers'">
      <label :for="`parser-${uid}`">载入一条保存的旧解析探针<select :id="`parser-${uid}`" v-model="parserId"><option v-for="p in saved.legacy_parser" :key="p.id" :value="p.id">{{ p.id }} · {{ JSON.stringify(p.text) }}</option></select></label>
      <div class="controls"><label :for="`raw-${uid}`">原始回答，可自行修改<textarea :id="`raw-${uid}`" v-model="rawAnswer" rows="2" spellcheck="false" /></label><label :for="`kind-${uid}`">本章的任务类型<select :id="`kind-${uid}`" v-model="answerKind"><option value="boolean">yes / no / unknown</option><option value="integer">整数 / unknown</option></select></label></div>
      <dl class="metrics"><div><dt>旧POPE快照的保存结果</dt><dd data-value="legacy-result">{{ legacy ? legacy.actual : '此原文没有保存的探针结果' }}</dd></div><div><dt>本章有限语法 · 浏览器演示</dt><dd data-value="finite-result">{{ parsed === null ? 'invalid · 格式不接受' : answerText(parsed) }}</dd></div></dl>
      <p class="hint">拒绝格式不等于判定自然语言语义为假。整数不收前导零，首尾只去ASCII空白。</p>
      <div class="subheading">再看一个不读图的八题程序</div>
      <div class="controls"><label :for="`positive-${uid}`">8题中有{{ positives }}个yes金标<input :id="`positive-${uid}`" v-model.number="positives" type="range" min="0" max="8" step="1"></label><label :for="`constant-${uid}`">每题一律回答<select :id="`constant-${uid}`" v-model="constant"><option value="yes">yes</option><option value="no">no</option><option value="unknown">unknown</option></select></label></div>
      <div class="confusion" aria-label="作者八题算例的混淆计数"><span>TP <b>{{ binary.TP }}</b></span><span>FP <b>{{ binary.FP }}</b></span><span>FN <b>{{ binary.FN }}</b></span><span>TN <b>{{ binary.TN }}</b></span></div>
      <dl class="small-metrics"><div v-for="(label,key) in {success:'完整8题成功',coverage:'有效分类覆盖',precision:'Precision',recall:'Recall',f1:'F1'}" :key="key"><dt>{{ label }}</dt><dd :data-value="`binary-${key}`">{{ fraction(binary[key]) }}</dd></div></dl>
      <p class="hint">P/R/F1只在合法yes/no的已知题子集上计算；unknown单列为未完成判断，并显示覆盖率。</p>
    </template>

    <template v-else-if="mode === 'judge'">
      <label :for="`judge-${uid}`">作者审阅例<select :id="`judge-${uid}`" v-model="judgeId"><option v-for="j in saved.judges" :key="j.id" :value="j.id">{{ j.label }}</option></select></label>
      <p class="question">{{ judge.question }}</p><div class="pair"><article><p class="eyebrow">给文本裁判的参考</p><p>{{ judge.reference }}</p></article><article><p class="eyebrow">候选回答</p><p>{{ judge.answer }}</p></article></div>
      <button type="button" class="primary" :aria-expanded="revealJudge" @click="revealJudge=!revealJudge">{{ revealJudge ? '收起原图与核查' : '把原图和引用位置拿来核对' }}</button>
      <template v-if="revealJudge"><figure class="annotated"><svg viewBox="0 0 640 480" role="img" aria-label="A等于12，B等于21的原卡；虚线框显示候选引用的位置"><image :href="imageUrl('S04-base')" x="0" y="0" width="640" height="480"/><rect v-for="box in judge.boxes" :key="box" x="144" :y="box==='A'?136:286" width="272" height="100" class="citation-box"/></svg><figcaption>虚线是作者用来演示的引用位置，不是模型检测结果。</figcaption></figure><dl class="small-metrics"><div v-for="(label,key) in {short:'短答案正确',reason:'整段解释正确',region:'引用位置匹配问题'}" :key="key"><dt>{{ label }}</dt><dd :data-value="`judge-${key}`">{{ judge[key] ? '是' : '否' }}</dd></div></dl><p class="finding">只看到参考文字，能检查文字是否相容；核对图片、读数和引用位置，需要对应证据。</p></template>
    </template>

    <template v-else-if="mode === 'processor'">
      <div class="button-row" role="group" aria-label="处理器观察层"><button v-for="(label,key) in {identity:'文件与数组',batch:'左填充与输出',budget:'像素预算'}" :key="key" type="button" :aria-pressed="processorView===key" @click="processorView=key">{{ label }}</button></div>
      <template v-if="processorView === 'identity'"><label :for="`identity-${uid}`">实际保存的对照<select :id="`identity-${uid}`" v-model="identityId"><option v-for="(c,key) in identityCases" :key="key" :value="key">{{ c.label }}</option></select></label><ol class="identity-chain"><li v-for="(label,key) in {file:'文件层',rgb:'有序RGB内容',ids:'文字token IDs',processed:'全部处理数组'}" :key="key"><span>{{ label }}</span><strong>{{ identityCase[key] }}</strong></li></ol><p class="finding" data-value="identity-note">{{ identityCase.note }}</p></template>
      <template v-else-if="processorView === 'batch'"><p class="question">四条输入统一填充到{{ saved.processor.batch.width }}个位置</p><div v-for="row in saved.processor.batch.rows" :key="row.id" class="batch-row"><p>{{ row.id }} · 原长{{ row.length }}，左pad {{ row.padding }}</p><div class="batch-bar" :aria-label="`左填充${row.padding}，有效输入${row.length}，新输出从223开始`"><span class="padding" :style="{width:`${row.padding/223*100}%`}">{{ row.padding ? 'pad' : '' }}</span><span class="content" :style="{width:`${row.length/223*100}%`}">{{ row.length }}</span></div><p class="suffix">从位置223截取 → <strong>{{ row.text }}</strong> · {{ row.generated_tokens }}个新token（含EOS）</p></div><div class="scroll" role="region" tabindex="0" aria-label="混合批次图片出现及patch区间，可横向滚动"><table><thead><tr><th>请求</th><th>图片出现顺序</th><th>patch区间</th><th>视觉token</th></tr></thead><tbody><tr v-for="row in saved.processor.batch.rows" :key="row.id"><th scope="row">{{ row.id }}</th><td>{{ row.images.join(' → ') || '无图' }}</td><td>{{ row.patch_intervals.map(interval).join('；') || '零行' }}</td><td>{{ row.visual_tokens }}</td></tr></tbody></table></div></template>
      <template v-else><div class="controls"><label :for="`budget-${uid}`">图像预算<select :id="`budget-${uid}`" v-model="budget"><option value="low">默认 · 50176像素上限</option><option value="medium">中档 · 200704像素上限</option><option value="high">高档 · 401408像素上限</option></select></label><label :for="`budget-item-${uid}`">同一道原图题<select :id="`budget-item-${uid}`" v-model="budgetItem"><option v-for="id in saved.processor.matrix.extra_ids" :key="id" :value="id">{{ id }} · {{ groupQuestion(id.replace(/-base$/, '')) }}</option></select></label></div><dl class="small-metrics"><div><dt>实际处理高×宽</dt><dd>{{ geometry.resized_hw.join(' × ') }}</dd></div><div><dt>patch行数</dt><dd>{{ geometry.patches }}</dd></div><div><dt>视觉token / 图</dt><dd data-value="visual-tokens">{{ geometry.visual_tokens }}</dd></div><div><dt>完整问题输入token</dt><dd data-value="budget-tokens">{{ budgetTokens }}</dd></div></dl><p class="finding">这是实际输入几何；中、高档仅检查三道原图题，不是完整90题模型质量比较。</p></template>
    </template>

    <template v-else>
      <label :for="`score-${uid}`">保存的作者回答表<select :id="`score-${uid}`" v-model="scoreId"><option v-for="s in saved.scores" :key="s.id" :value="s.id">{{ s.label }}</option></select></label>
      <dl class="small-metrics"><div v-for="(label,key) in {rows:'注册请求成功',groups:'完整问题组成功',edges:'对照边成功'}" :key="key"><dt>{{ label }}</dt><dd :data-value="`aggregate-${key}`">{{ fraction(score.summary[key]) }}</dd></div><div><dt>仅输出关系匹配</dt><dd data-value="relation-only">{{ score.summary.diagnostic_relation.matches }} / {{ score.summary.diagnostic_relation.registered }}</dd></div></dl>
      <p class="hint">仅关系匹配也可能来自两个错误答案；未返回和未正常结束的注册项仍在分母里。</p>
      <label :for="`group-${uid}`">展开一个完整问题组<select :id="`group-${uid}`" v-model="groupId"><option v-for="g in saved.groups" :key="g.id" :value="g.id">{{ g.id }} · {{ groupQuestion(g.id) }}</option></select></label>
      <p class="question">{{ groupQuestion(groupId) }}</p>
      <div class="scroll" role="region" tabindex="0" aria-label="当前问题组各条件的原文、参考和状态，可横向滚动"><table><thead><tr><th>条件</th><th>参考答案</th><th>原始回答</th><th>状态</th><th>任务成功</th></tr></thead><tbody><tr v-for="row in selectedRows" :key="row.id" :class="{failed:!row.success}"><th scope="row">{{ conditionNames[row.reference.condition] }}</th><td>{{ row.reference.gold }}</td><td>{{ row.raw_text === null ? '无文本' : JSON.stringify(row.raw_text) }}</td><td>{{ stateNames[row.state] }}</td><td>{{ row.success ? '是' : '否' }}</td></tr></tbody></table></div>
      <p class="finding" data-value="group-result">{{ groupId }}：{{ selectedGroup.success ? '全部注册条件通过' : '未全部通过' }}；本组{{ selectedGroup.required_members.length }}个条件仍完整保留。</p>
    </template>

    <p class="source-note">{{ sourceNotes[mode] }}</p>
    <div class="copy-row"><button type="button" @click="copyData">复制此处数据</button><span role="status">{{ copied }}</span></div>
    <details class="raw"><summary>展开本交互使用的数据</summary><pre tabindex="0" role="region" aria-label="此处数据，可用键盘滚动并手动复制">{{ JSON.stringify(snapshot, null, 2) }}</pre></details>
  </section>
</template>

<style scoped>
.evidence-lab{min-width:0;margin:32px 0;padding:22px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--vp-c-brand-1);border-radius:4px 4px 12px 12px;background:var(--vp-c-bg-soft)}
.evidence-lab p{margin:10px 0}.kicker{font:12px var(--vp-font-family-mono);letter-spacing:.05em;color:var(--vp-c-brand-1)}.widget-title{font:600 22px/1.55 Georgia,'Noto Serif SC','Songti SC',serif}.eyebrow,.hint,.source-note,figcaption{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.question{font-weight:600;line-height:1.8}.controls,.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.pair{margin:15px 0}.pair article{min-width:0;padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:4px}
label{display:block;min-width:0;margin:12px 0;font-size:13px;line-height:1.8}select,textarea{display:block;box-sizing:border-box;width:100%;max-width:100%;min-height:44px;margin-top:5px;padding:8px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}textarea{resize:vertical;white-space:pre-wrap}button{min-height:44px;padding:8px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:13px/1.5 var(--vp-font-family-base);cursor:pointer}button.primary{border-color:var(--vp-c-brand-1);font-weight:600}button[aria-pressed=true]{outline:2px solid var(--vp-c-brand-1);outline-offset:1px}button:focus-visible,select:focus-visible,textarea:focus-visible,input:focus-visible,summary:focus-visible,.raw pre:focus-visible,.scroll:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}.button-row,.copy-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0}.copy-row{font-size:12px}input[type=range]{display:block;width:100%;height:44px;accent-color:var(--vp-c-brand-1)}
.pictures{display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:8px;align-items:start}figure{margin:8px 0;min-width:0}figure img{display:block;width:100%;height:auto;margin:0!important;border-radius:0!important;background:white}figcaption{margin-top:7px;text-align:center}.masked,.annotated{max-width:390px;margin:14px auto}.annotated svg{width:100%;height:auto;display:block}.citation-box{fill:none;stroke:#c03e26;stroke-width:5;stroke-dasharray:10 7}.no-image{display:grid;place-items:center;aspect-ratio:4/3;border:1px dashed var(--vp-c-divider);padding:12px;font-size:13px}.answer{font:600 18px/1.7 var(--vp-font-family-mono);overflow-wrap:anywhere}.finding{padding:12px 14px;border-left:3px solid var(--vp-c-brand-1);background:var(--vp-c-bg);font-size:13px;line-height:1.9;overflow-wrap:anywhere}
.metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:20px 0}.metrics div,.small-metrics div{min-width:0}.metrics dt,.small-metrics dt{font-size:12px;color:var(--vp-c-text-2)}.metrics dd{margin:6px 0 0;font:600 18px/1.7 var(--vp-font-family-mono);overflow-wrap:anywhere}.small-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:16px 0}.small-metrics dd{margin:5px 0 0;font:14px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.small-metrics div{padding:8px 0;border-bottom:1px solid var(--vp-c-divider)}
.caption-list{padding-left:20px!important}.caption-list li{padding:5px 0 12px;border-bottom:1px solid var(--vp-c-divider)}.tags{display:flex;flex-wrap:wrap;gap:7px}.tags span{padding:3px 8px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);font-size:12px}.tags .unsupported{border-color:var(--vp-c-warning-1);text-decoration:underline;text-underline-offset:3px}.subheading{font-weight:600;margin-top:24px;padding-top:16px;border-top:1px solid var(--vp-c-divider)}.confusion{display:grid;grid-template-columns:1fr 1fr;gap:6px;font:13px/1.8 var(--vp-font-family-mono)}.confusion span{display:flex;justify-content:space-between;padding:10px 12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider)}
.identity-chain{list-style:none;padding:0!important}.identity-chain li{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid var(--vp-c-divider);font-size:13px}.identity-chain strong{text-align:right;font-weight:600}.batch-row{margin:16px 0}.batch-row p{font-size:12px;overflow-wrap:anywhere}.batch-bar{display:flex;width:100%;height:30px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}.batch-bar span{display:grid;place-items:center;min-width:0;overflow:hidden;font:12px var(--vp-font-family-mono)}.padding{background:repeating-linear-gradient(135deg,transparent,transparent 4px,var(--vp-c-divider) 4px,var(--vp-c-divider) 5px)}.content{background:var(--vp-c-brand-soft);color:var(--vp-c-text-1)}.suffix{padding-left:10px;border-left:2px solid var(--vp-c-brand-1)}
.scroll{min-width:0;max-width:100%;overflow-x:auto;margin:14px 0;padding:5px}.scroll table{display:table;min-width:100%;width:max-content;margin:0;border-collapse:separate;border-spacing:2px;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.scroll th,.scroll td{border:1px solid var(--vp-c-divider);padding:8px;white-space:nowrap}.scroll tr{background:var(--vp-c-bg);border:0}.scroll th{font-weight:500}.scroll .failed td:last-child{font-weight:700;text-decoration:underline;text-underline-offset:3px}.source-note{border-top:1px solid var(--vp-c-divider);padding-top:12px}.raw summary{padding:12px 0;min-height:44px;cursor:pointer;font-size:12px}.raw pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:300px;overflow-y:auto;padding:12px;font:11px/1.8 var(--vp-font-family-mono);background:var(--vp-c-bg)}
@media(max-width:640px){.evidence-lab{padding:16px 12px}.widget-title{font-size:20px}.controls,.pair{grid-template-columns:1fr;gap:6px}.metrics{grid-template-columns:1fr;gap:12px}.metrics dd{font-size:17px}.pair article{padding:10px}.pictures{grid-template-columns:repeat(auto-fit,minmax(120px,1fr))}.small-metrics dd{font-size:12px}.finding{padding:10px}.identity-chain li{font-size:12px}.masked{max-width:320px}}
</style>
