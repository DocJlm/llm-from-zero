<script setup>
import { computed, ref, useId } from 'vue'
import saved from '../data/connector-examples.json'

const props = defineProps({ mode: { type: String, default: 'query' } })
const id = useId()
const settings = {
  projection: ['01 / 改变宽度', '位置不变，每行换一组数', '先看P01，再换非方阵P02。投影参数共享给每个视觉位置。'],
  query: ['02 / 谁能读谁', '同一排位置，三种可见性', '行读取列。点选一格，再比较原输入与只改最后文字的配对例。'],
  resampler: ['03 / 固定输出位置', 'latent也可以进入K/V', '选一格读权重；R01与R02只改变是否把latent放入K/V。'],
  gates: ['04 / 第一条梯度', '门为零，谁先发生变化', '逐项看参数、梯度和一次SGD之后的数值；两个门单独记录。'],
  media: ['05 / 两条信息路径', '直接读图，也能读文字历史', '选择文字位置；比较M01与M02，观察旧图改变后当前值与历史值的区别。'],
  labels: ['06 / 一次移位', '哪一个logit负责这个目标', '点选序列位置，核对有效输入、label及预测它的输出位置。'],
}
const mode = computed(() => settings[props.mode] ? props.mode : 'query')
const entries = computed(() => saved.modes[mode.value].map(key => saved.cases[key]))
const caseId = ref(entries.value[0].id)
const current = computed(() => saved.cases[caseId.value])
const input = computed(() => current.value.input)
const result = computed(() => current.value.result)
const row = ref(0), column = ref(0), position = ref(0)
const copied = ref('')
let generation = 0
const fmt = value => typeof value === 'boolean' ? (value ? '允许' : '不可读') : value === null || value === undefined ? '无' : Number(value.toFixed(6)).toString()
const vec = values => `[${values.map(fmt).join(', ')}]`
const matrix = computed(() => mode.value === 'query' ? result.value.mask : mode.value === 'resampler' ? result.value.probabilities : [])
const rowNames = computed(() => mode.value === 'query' ? input.value.values.map((_,i) => i<input.value.query_count ? `q${i}` : `t${i-input.value.query_count}`) : input.value.queries?.map((_,i) => `latent${i}`) ?? [])
const colNames = computed(() => mode.value === 'query' ? rowNames.value : result.value.kv?.map((_,i) => i<input.value.features.length ? `图${i}` : `latent${i-input.value.features.length}`) ?? [])
const isEncoderDecoder = computed(() => current.value.route === 'seq2seq_labels')
const tokenRows = computed(() => isEncoderDecoder.value ? result.value.labels.map((label,i) => ({ id:`decoder${i}`, role:label===-100?'padding':'target', token_id:result.value.decoder_input_ids[i] })) : input.value.tokens ?? [])
const chosenTarget = computed(() => result.value.targets?.find(target => target.target_position===position.value))
const roleNames = { visual:'视觉输入', condition:'文字条件', target:'答案目标', padding:'补齐' }
const snapshot = computed(() => ({case_id:caseId.value,mode:mode.value,input:input.value,result:result.value}))
function reset() { row.value=0; column.value=0; position.value=0; copied.value=''; generation++ }
function choose(r,c) { row.value=r; column.value=c; copied.value=''; generation++ }
function move(event,r,c) {
  const delta={ArrowRight:[0,1],ArrowLeft:[0,-1],ArrowDown:[1,0],ArrowUp:[-1,0]}[event.key]
  if (!delta) return
  event.preventDefault()
  const nr=Math.max(0,Math.min(matrix.value.length-1,r+delta[0]))
  const nc=Math.max(0,Math.min(matrix.value[0].length-1,c+delta[1]))
  choose(nr,nc)
  event.currentTarget.closest('table').querySelector(`[data-row="${nr}"][data-column="${nc}"] button`)?.focus()
}
async function copy() {
  const now=++generation
  try { await navigator.clipboard.writeText(JSON.stringify(snapshot.value,null,2)); if(now===generation) copied.value='已复制本例完整输入与结果' }
  catch { if(now===generation) copied.value='复制未完成；可展开原始数值手动复制' }
}
</script>

<template>
  <section class="connector" :aria-label="settings[mode][1]" :data-mode="mode" :data-case="caseId">
    <header><p class="kicker">{{ settings[mode][0] }}</p><p class="widget-title">{{ settings[mode][1] }}</p><p class="intro">{{ settings[mode][2] }}</p></header>
    <label :for="`connector-case-${id}`">切换算例</label>
    <select :id="`connector-case-${id}`" v-model="caseId" @change="reset"><option v-for="item in entries" :key="item.id" :value="item.id">{{ item.id }} · {{ item.label }}</option></select>

    <template v-if="mode === 'projection'">
      <div class="equation-strip"><span>H · {{ result.input_shape.join('×') }}</span><b>× W ＋ b →</b><span>Z · {{ result.output_shape.join('×') }}</span></div>
      <div class="scroll" role="region" aria-label="投影输入与结果，可横向滚动" tabindex="0"><table><caption>逐位置的输入与输出</caption><thead><tr><th>位置</th><th>视觉输入</th><th>投影后</th></tr></thead><tbody><tr v-for="(values,i) in input.features" :key="i"><th scope="row">{{ i }}</th><td>{{ vec(values) }}</td><td data-value="projected">{{ vec(result.output[i]) }}</td></tr></tbody></table></div>
      <p class="numeric">W = {{ input.weight.map(vec).join('；') }}<br>b = {{ vec(input.bias) }}</p>
      <p class="takeaway" data-value="parameter-count">共享参数 {{ result.parameter_count }} 个 · 输入{{ result.input_shape[0] }}行 → 输出{{ result.output_shape[0] }}行</p>
    </template>

    <template v-else-if="mode === 'query' || mode === 'resampler'">
      <p class="setup" v-if="mode==='query'">{{ input.mode.toUpperCase() }} · {{ input.query_count }}个query + {{ input.values.length-input.query_count }}个文字位置。这里允许位置的权重均匀。</p>
      <p class="setup" v-else>{{ input.features.length }}个视觉位置 + {{ input.queries.length }}个latent · K/V{{ input.include_latents ? '包含' : '不含' }}latent · 分数形状{{ result.score_shape.join('×') }}</p>
      <div class="scroll" role="region" :aria-label="`${settings[mode][1]}矩阵，可横向滚动`" tabindex="0">
        <table class="matrix"><caption>{{ mode==='query' ? '行读取列：允许 / 不可读' : '每个latent读取各K/V位置的概率' }}</caption><thead><tr><th>读者↓ 来源→</th><th v-for="label in colNames" :key="label" scope="col">{{ label }}</th></tr></thead><tbody><tr v-for="(values,r) in matrix" :key="r"><th scope="row">{{ rowNames[r] }}</th><td v-for="(value,c) in values" :key="c" :data-row="r" :data-column="c" :class="{selected:row===r&&column===c,allowed:mode==='query'&&value}" :style="mode==='resampler'?{'--strength':.06+value*.3}:{}"><button type="button" :tabindex="row===r&&column===c?0:-1" :aria-pressed="row===r&&column===c" :aria-label="`${rowNames[r]}读取${colNames[c]}：${fmt(value)}`" @click="choose(r,c)" @focus="choose(r,c)" @keydown="move($event,r,c)">{{ mode==='query' ? (value?'允许':'—') : value.toFixed(3) }}</button></td></tr></tbody></table>
      </div>
      <p class="small">可点选，也可用方向键移动；颜色之外同时显示文字或数值。</p>
      <div class="detail" aria-live="polite" aria-atomic="true">
        <p class="detail-title">{{ rowNames[row] }} → {{ colNames[column] }}</p>
        <template v-if="mode==='query'"><p data-value="visibility">{{ result.mask[row][column]?'允许读取':'禁止读取' }} · 权重 {{ fmt(result.weights[row][column]) }}</p><p class="numeric">来源向量 {{ vec(input.values[column]) }}<br>本行输出 {{ vec(result.output[row]) }}</p><p class="small">本行{{ result.visual_reader[row]?'是query，可在视觉cross-attention中读图。':'是文字位置，不直接执行本结构的视觉cross-attention。' }}</p></template>
        <template v-else><p class="numeric">Q {{ vec(input.queries[row]) }} · K/V {{ vec(result.kv[column]) }}</p><p data-value="attention">Logit {{ fmt(result.scores[row][column]) }} · 权重 {{ fmt(result.probabilities[row][column]) }}</p><p class="numeric">加权读取 {{ vec(result.attention[row]) }}<br>加query残差后 {{ vec(result.output[row]) }}</p></template>
      </div>
    </template>

    <template v-else-if="mode==='gates'">
      <div class="equation-strip"><span>u={{ fmt(result.u) }}</span><span>h={{ fmt(result.h) }}</span><span>y={{ fmt(result.y) }}</span></div>
      <p class="numeric">x={{ fmt(input.x) }} · v={{ fmt(input.v) }} · 下游a={{ fmt(input.a) }} · 目标{{ fmt(input.target) }}<br>tanh(αc)={{ fmt(result.gates.cross) }} · tanh(αf)={{ fmt(result.gates.ffw) }}</p>
      <div class="scroll" role="region" aria-label="门与分支的梯度更新，可横向滚动" tabindex="0"><table><caption>学习率{{ input.learning_rate }}，无动量、无weight decay的SGD一步</caption><thead><tr><th>参数</th><th>更新前</th><th>梯度</th><th>更新后</th></tr></thead><tbody><tr v-for="(label,key) in {theta_cross:'视觉分支 θc',theta_ffw:'前馈分支 θf',alpha_cross:'视觉门 αc',alpha_ffw:'前馈门 αf'}" :key="key"><th scope="row">{{ label }}</th><td>{{ fmt(result.before[key]) }}</td><td :data-gradient="key">{{ fmt(result.gradients[key]) }}</td><td :data-after="key">{{ fmt(result.after[key]) }}</td></tr></tbody></table></div>
      <p class="takeaway" data-value="gate-loss">更新前Loss {{ fmt(result.loss) }}</p><p class="small">表中是解析/CPU算例的实际数值。当前梯度为0与框架没有保存梯度None是不同状态。</p>
    </template>

    <template v-else-if="mode==='media'">
      <p class="setup">{{ input.policy==='previous'?'最近前图 · 推理采用的规则':'下一图 · 原创训练分支演示' }}。{{ input.images.length ? input.images.map(item=>`${item.id}在位置${item.before}前出现，值${item.value}`).join('；') : '没有图片事件' }}。</p>
      <div class="position-list" role="group" aria-label="选择文字位置"><button v-for="(_,i) in result.phi" :key="i" type="button" :aria-pressed="position===i" @click="position=i"><small>文字{{ i }}</small><strong>{{ result.phi[i] ? result.image_ids[result.phi[i]-1] : '无图' }}</strong></button></div>
      <div class="detail" aria-live="polite" aria-atomic="true"><p class="detail-title">文字位置 {{ position }}</p><dl><div><dt>直接视觉值</dt><dd data-value="direct">{{ fmt(result.direct_values[position]) }}</dd></div><div><dt>均匀因果历史平均</dt><dd data-value="history">{{ fmt(result.history_values[position]) }}</dd></div></dl><p class="numeric">可读文字位置 {{ result.self_mask[position].flatMap((v,i)=>v?[i]:[]).join('、') }}<br>可直接读的图 {{ result.cross_mask[position].flatMap((v,i)=>v?[result.image_ids[i]]:[]).join('、') || '无' }}</p></div>
      <p class="small">直接注入之后做均匀因果平均，仅用于展示路径。不是完整Flamingo，也不是模型记住前图的质量证明。</p>
    </template>

    <template v-else-if="mode==='labels'">
      <p class="setup">{{ isEncoderDecoder?'Encoder/decoder分开；目标labels由模型shift-right得到decoder输入。':'Decoder-only同一序列；labels不预shift，logit位置比目标早一位。' }}</p>
      <p v-if="isEncoderDecoder" class="numeric">Encoder：{{ input.encoder_tokens.map(t=>`${t.id}(${roleNames[t.role]})`).join(' → ') }}<br>有效mask {{ vec(result.encoder_valid) }}</p>
      <div class="position-list" role="group" :aria-label="isEncoderDecoder?'选择decoder位置':'选择输入位置'"><button v-for="(token,i) in tokenRows" :key="i" type="button" :aria-pressed="position===i" :class="token.role" @click="position=i"><small>位置{{ i }}</small><strong>{{ isEncoderDecoder ? `输入${token.token_id}` : token.id }}</strong><small>{{ roleNames[token.role] }}</small></button></div>
      <div class="detail" aria-live="polite" aria-atomic="true"><p class="detail-title">位置 {{ position }} · label {{ result.labels[position] }}</p><template v-if="chosenTarget"><p data-value="prediction">logit位置 {{ chosenTarget.logit_position }} → 目标位置 {{ chosenTarget.target_position }}，ID {{ chosenTarget.target_id }}</p><p class="numeric">目标概率 {{ fmt(result.probabilities[result.targets.indexOf(chosenTarget)][chosenTarget.target_id]) }}<br>该目标损失 {{ fmt(result.per_target_loss[result.targets.indexOf(chosenTarget)]) }}</p></template><p v-else data-value="prediction">这里不作为预测目标。{{ tokenRows[position].role==='visual'?'视觉向量仍是有效输入，可影响后续文字。':tokenRows[position].role==='padding'?'补齐位置不进入loss。':'文字条件仍可被后续位置读取。' }}</p></div>
      <p class="takeaway" data-value="label-loss">{{ result.target_count }}个有效目标 · 平均Loss {{ fmt(result.loss) }}</p>
      <p class="small">符号ID和logit由作者指定。D01与D02固定两行目标logit来隔离索引问题；不是声称真实模型加图后loss不变。</p>
    </template>

    <div class="copy-row"><button type="button" class="copy" @click="copy">复制本例数据</button><span role="status">{{ copied }}</span></div>
    <details class="raw"><summary>展开本例完整输入与结果</summary><pre>{{ JSON.stringify(snapshot,null,2) }}</pre></details>
    <p class="source-note">Lab100 {{ caseId }} 已保存的原创CPU算例。只切换记录，不运行预训练模型；完整公式、假设与省略模块见正文。</p>
  </section>
</template>

<style scoped>
.connector { min-width:0; margin:30px 0; padding:22px; border:1px solid var(--vp-c-divider); border-top:4px solid var(--vp-c-brand-1); border-radius:4px 4px 12px 12px; background:var(--vp-c-bg-soft); }
.connector p { margin:9px 0; }.kicker { font:12px var(--vp-font-family-mono); letter-spacing:.06em; color:var(--vp-c-brand-1); }.widget-title { font:600 22px/1.5 Georgia,'Noto Serif SC','Songti SC',serif; }.intro,.setup { color:var(--vp-c-text-2); font-size:14px; line-height:1.8; }
label { display:block; font-size:13px; font-weight:600; margin:14px 0 6px; }select { width:100%; min-width:0; min-height:44px; padding:10px 8px; color:var(--vp-c-text-1); background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:5px; font-size:14px; }
button { color:var(--vp-c-text-1); cursor:pointer; }button:focus-visible,select:focus-visible,summary:focus-visible,.scroll:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:3px; }
.equation-strip { display:flex; flex-wrap:wrap; gap:10px 16px; align-items:center; padding:14px 0; font:14px/1.7 var(--vp-font-family-mono); }.equation-strip span { border-bottom:2px solid var(--vp-c-brand-1); }.equation-strip b { font-size:12px; font-weight:400; color:var(--vp-c-text-2); }
.scroll { min-width:0; max-width:100%; overflow-x:auto; padding:5px; margin:12px 0; }.scroll table { display:table; width:max-content; min-width:100%; margin:0; border-collapse:separate; border-spacing:4px; font:calc(var(--ev-table-unit) * 12)/1.7 var(--vp-font-family-mono); }.scroll caption { text-align:left; color:var(--vp-c-text-2); font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-base); padding-bottom:8px; }.scroll tr { background:transparent; border:0; }.scroll th,.scroll td { padding:8px; border:1px solid var(--vp-c-divider); white-space:nowrap; }.scroll th { font-weight:500; background:var(--vp-c-bg); }.scroll td { font-variant-numeric:tabular-nums; }
.matrix th { min-width:54px; }.matrix th:first-child { min-width:90px; }.matrix td { padding:0; min-width:63px; background:rgba(47,151,121,var(--strength,.035)); }.matrix td.allowed { background:rgba(47,151,121,.18); }.matrix td.selected { outline:2px solid var(--vp-c-brand-1); outline-offset:1px; }.matrix button { display:block; width:100%; min-height:48px; padding:8px; background:transparent; font:inherit; }
.numeric { font:12px/1.9 var(--vp-font-family-mono); overflow-wrap:anywhere; }.small,.source-note { font-size:12px; line-height:1.8; color:var(--vp-c-text-2); }.detail { margin:16px 0; padding:14px 16px; background:var(--vp-c-bg); border-left:3px solid var(--vp-c-brand-1); border-radius:0 5px 5px 0; font-size:14px; }.detail-title { font-weight:600; }.takeaway { padding:12px 0; font:14px/1.8 var(--vp-font-family-mono); border-bottom:1px solid var(--vp-c-divider); }
.position-list { display:flex; flex-wrap:wrap; gap:7px; margin:15px 0; }.position-list button { display:flex; flex-direction:column; align-items:center; min-width:60px; min-height:68px; gap:2px; border:1px solid var(--vp-c-divider); border-radius:4px; padding:7px; background:var(--vp-c-bg); }.position-list button[aria-pressed=true] { outline:2px solid var(--vp-c-brand-1); outline-offset:1px; }.position-list small { font-size:10px; color:var(--vp-c-text-2); }.position-list strong { font:14px/1.7 var(--vp-font-family-mono); }.position-list .visual { border-top:3px solid var(--vp-c-brand-1); }.position-list .target { border-top:3px solid var(--vp-c-warning-1); }.position-list .padding { border-style:dashed; }
dl { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin:12px 0; }dt { font-size:11px; color:var(--vp-c-text-2); }dd { margin:5px 0 0; font:18px/1.5 var(--vp-font-family-mono); }
.copy-row { display:flex; flex-wrap:wrap; gap:8px 12px; align-items:center; font-size:12px; margin-top:15px; }.copy { min-height:44px; padding:8px 12px; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:5px; font-size:12px; }.raw summary { cursor:pointer; min-height:40px; padding:10px 0; font-size:12px; }.raw pre { white-space:pre-wrap; overflow-wrap:anywhere; font:11px/1.7 var(--vp-font-family-mono); max-height:320px; overflow-y:auto; background:var(--vp-c-bg); padding:10px; }.source-note { border-top:1px solid var(--vp-c-divider); padding-top:12px; }
@media(max-width:640px) { .connector { padding:16px 12px; }.detail { padding:12px 10px; }.widget-title { font-size:20px; }.equation-strip { gap:8px; }.position-list { gap:7px; }.position-list button { min-width:56px; } }
</style>
