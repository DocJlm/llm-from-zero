<script setup>
import { computed, reactive, useId } from 'vue'
import { estimateMemory, memoryDefaults, toGiB } from '../utils/memory-estimate.mjs'

const id = useId()
const form = reactive({ ...memoryDefaults })
const result = computed(() => {
  try { return { value: estimateMemory(form), error: '' } }
  catch (error) { return { value: null, error: error.message } }
})
const training = computed(() => form.mode !== 'inference')
const gib = value => toGiB(value).toLocaleString('zh-CN', { maximumFractionDigits: 3, minimumFractionDigits: 3 })
const modeOptions = [ ['inference', '推理'], ['full', '全参数训练'], ['adapter', 'LoRA / QLoRA'] ]
const inferenceFields = [
  ['layers', '注意力层数', 1, 1000], ['kvHeads', '每层 KV 头数', 1, 1024],
  ['headDim', '每个头的维度', 1, 4096], ['sequences', '同时保留的序列数', 1, 65536],
  ['context', '每条序列的缓存长度（token）', 1, 16777216]
]
function changeMode() {
  form.zeroStage = 0
  if (form.mode === 'full' && form.weightBits < 16) form.weightBits = 16
}
function reset() { Object.assign(form, memoryDefaults) }
function scenario(name) {
  reset()
  if (name === 'mha') form.kvHeads = 32
  if (name === 'zero') Object.assign(form, { mode: 'full', parametersB: 1, gradientBits: 16, ranks: 4, zeroStage: 3 })
  if (name === 'lora') Object.assign(form, { mode: 'adapter', weightBits: 4, adapterMillions: 10 })
}
</script>

<template>
  <section class="memory-estimator" :aria-labelledby="`${id}-title`">
    <div class="estimator-heading">
      <div><p class="eyebrow">改一个条件，看哪一项跟着变</p><h3 :id="`${id}-title`">显存先算哪些账</h3></div>
      <button type="button" class="quiet-button" @click="reset">重置</button>
    </div>
    <p class="intro">这是张量占用的公式估算。默认是虚构的 7B 教学配置，不对应某个已发布模型，也不代表训练实测。</p>
    <div class="scenarios" aria-label="载入教学配置">
      <button type="button" @click="scenario('gqa')">7B · GQA 推理</button>
      <button type="button" @click="scenario('mha')">改成 MHA</button>
      <button type="button" @click="scenario('zero')">1B · 四卡 ZeRO-3</button>
      <button type="button" @click="scenario('lora')">7B · 4 位基座 LoRA</button>
    </div>
    <fieldset>
      <legend>模型与任务</legend>
      <div class="field-grid">
        <label>任务<select v-model="form.mode" @change="changeMode"><option v-for="[key, name] in modeOptions" :key="key" :value="key">{{ name }}</option></select></label>
        <label>基座总参数量（B，十亿）<input v-model.number="form.parametersB" type="number" min="0.000001" max="10000" step="any" inputmode="decimal" /></label>
        <label>基座权重位数<select v-model.number="form.weightBits">
          <option v-if="form.mode !== 'full'" :value="4">4 位：理想数据载荷</option>
          <option v-if="form.mode !== 'full'" :value="8">8 位：理想数据载荷</option>
          <option :value="16">16 位：BF16 / FP16</option><option :value="32">32 位：FP32</option>
        </select></label>
        <label>单设备可用容量（GiB）<input v-model.number="form.deviceGiB" type="number" min="0.1" max="1000000" step="any" inputmode="decimal" /></label>
      </div>
    </fieldset>
    <fieldset v-if="!training">
      <legend>推理时的 KV cache</legend>
      <p class="help">缓存包含输入和已经处理的输出。这里每条序列等长，K、V 的头数和维度相同；不把查询头数填成 KV 头数。</p>
      <div class="field-grid">
        <label v-for="[key, name, min, max] in inferenceFields" :key="key">{{ name }}<input v-model.number="form[key]" type="number" :min="min" :max="max" step="1" inputmode="numeric" /></label>
        <label>KV 元素位数<select v-model.number="form.kvBits"><option :value="8">8 位：不含量化开销</option><option :value="16">16 位</option><option :value="32">32 位</option></select></label>
      </div>
    </fieldset>
    <fieldset v-else>
      <legend>训练时保存的状态</legend>
      <div class="field-grid">
        <template v-if="form.mode === 'adapter'">
          <label>新增可训练参数（M，百万）<input v-model.number="form.adapterMillions" type="number" min="0.000001" max="1000000" step="any" inputmode="decimal" /></label>
          <label>适配器权重位数<select v-model.number="form.adapterBits"><option :value="16">16 位</option><option :value="32">32 位</option></select></label>
        </template>
        <label>保存的梯度位数<select v-model.number="form.gradientBits"><option :value="16">16 位</option><option :value="32">32 位</option></select></label>
        <label>优化器状态 / 可训练参数<select v-model.number="form.optimizerBytes"><option :value="8">8 字节：两个 FP32 矩状态</option><option :value="4">4 字节：一个 FP32 状态</option><option :value="0">0 字节：无动量 SGD</option></select></label>
        <label>数据并行进程数（每卡一进程）<input v-model.number="form.ranks" type="number" min="1" max="65536" step="1" inputmode="numeric" /></label>
        <label>状态分片<select v-model.number="form.zeroStage"><option :value="0">不分片：单卡 / 普通数据并行</option><template v-if="form.mode === 'full'"><option :value="1">ZeRO-1：优化器和主副本</option><option :value="2">ZeRO-2：再分梯度</option><option :value="3">ZeRO-3：再分权重</option></template></select></label>
      </div>
      <label class="checkbox"><input v-model="form.masterCopy" type="checkbox" />为低精度可训练权重另存 FP32 主副本</label>
      <p class="help">是否有主副本、梯度用什么精度，要看训练实现。权重本身为 FP32 时不再重复计主副本。LoRA 模式只计算单卡或普通数据并行。</p>
    </fieldset>
    <label class="extra-field">自行补充的额外预算（GiB）<input v-model.number="form.extraGiB" type="number" min="0" max="1000000" step="any" inputmode="decimal" /></label>
    <p class="help">可填入已测量或另外估算的激活、临时缓冲和运行时空间。默认 0 只表示这些项尚未计入。</p>

    <p v-if="result.error" class="error" role="alert">{{ result.error }}</p>
    <template v-else>
      <div class="result-summary" role="status" aria-live="polite" aria-atomic="true">
        <span>{{ training ? '每进程已计入占用' : '单设备已计入占用' }}</span>
        <strong>{{ gib(result.value.accountedBytes) }} <small>GiB</small></strong>
        <p v-if="result.value.remainingBytes < 0">已计项目已超出所填容量 {{ gib(-result.value.remainingBytes) }} GiB。</p>
        <p v-else>尚余 {{ gib(result.value.remainingBytes) }} GiB 容纳未计项目；这不能判定任务一定能运行。</p>
      </div>
      <div class="accounting" role="list" aria-label="显存逐项账本">
        <div v-for="row in result.value.rows" :key="row.key" class="account-row" role="listitem">
          <div class="account-label"><span>{{ row.label }}</span><b>{{ gib(row.bytes) }} GiB</b></div>
          <div class="bar-track" aria-hidden="true"><div class="bar" :style="{ width: `${row.bytes / result.value.accountedBytes * 100}%` }"></div></div>
          <p>{{ row.explanation }}</p>
        </div>
      </div>
      <details><summary>本次估算的适用范围</summary><ul><li v-for="note in result.value.caveats" :key="note">{{ note }}</li></ul></details>
    </template>
    <p class="units">1 B 参数 = 10⁹ 个参数；1 M 参数 = 10⁶ 个参数。1 GiB = 2³⁰ 字节，1 GB = 10⁹ 字节。</p>
  </section>
</template>

<style scoped>
.memory-estimator { border: 1px solid var(--vp-c-divider); border-radius: 16px; padding: 24px; margin: 28px 0; background: var(--vp-c-bg-soft); font-size: 14px; line-height: 1.65; }
.estimator-heading { display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.estimator-heading h3 { margin: 2px 0 8px; font-size: 23px; }
.memory-estimator .eyebrow { margin: 0; color: var(--vp-c-text-2); font-size: 12px; }
.memory-estimator .intro { margin: 12px 0 18px; }
.scenarios { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 24px; }
button { border: 1px solid var(--vp-c-divider); border-radius: 7px; padding: 7px 10px; background: var(--vp-c-bg); }
button:hover { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); }
.quiet-button { flex-shrink: 0; }
fieldset { border: 0; border-top: 1px solid var(--vp-c-divider); padding: 16px 0 20px; margin: 0; min-width: 0; }
legend { font-weight: 650; padding-right: 12px; }
.field-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
label { display: grid; gap: 6px; color: var(--vp-c-text-1); }
input[type='number'], select { border: 1px solid var(--vp-c-divider); border-radius: 6px; background: var(--vp-c-bg); color: var(--vp-c-text-1); padding: 8px 10px; min-width: 0; width: 100%; font: inherit; min-height: 42px; }
.checkbox { display: flex; align-items: center; margin: 16px 0 0; gap: 10px; }
.checkbox input { accent-color: var(--vp-c-brand-1); width: 17px; height: 17px; flex-shrink: 0; }
.memory-estimator .help, .memory-estimator .units { color: var(--vp-c-text-2); font-size: 12px; margin: 8px 0 16px; }
.extra-field { max-width: 300px; }
.result-summary { border-left: 3px solid var(--vp-c-brand-1); padding: 12px 16px; margin: 24px 0; background: var(--vp-c-bg); }
.result-summary > span { color: var(--vp-c-text-2); }
.result-summary strong { display: block; font-size: 32px; line-height: 1.5; font-variant-numeric: tabular-nums; }
.result-summary small { font-size: 16px; font-weight: 400; }
.memory-estimator .result-summary p { margin: 0; }
.accounting { display: grid; gap: 16px; margin-bottom: 24px; }
.account-label { display: flex; justify-content: space-between; gap: 12px; }
.account-label b { font-variant-numeric: tabular-nums; white-space: nowrap; }
.bar-track { height: 6px; background: var(--vp-c-divider); border-radius: 5px; margin: 7px 0; overflow: hidden; }
.bar { height: 100%; background: var(--vp-c-brand-1); }
.memory-estimator .account-row p { margin: 0; color: var(--vp-c-text-2); font-size: 12px; }
.memory-estimator details { font-size: 13px; background: var(--vp-c-bg); }
.error { color: var(--vp-c-danger-1); border: 1px solid currentColor; border-radius: 8px; padding: 12px; }
input:focus-visible, select:focus-visible, button:focus-visible, summary:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }
@media (max-width: 540px) { .memory-estimator { padding: 16px; } .field-grid { grid-template-columns: 1fr; } .result-summary strong { font-size: 27px; } }
</style>
