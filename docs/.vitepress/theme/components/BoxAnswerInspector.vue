<script setup>
import { computed, ref } from 'vue'
import problems from '../../../../labs/189-whole-boxes/problems.json'
import shortRun from '../../../../labs/189-whole-boxes/outputs-128.json'
import longRun from '../../../../labs/189-whole-boxes/outputs.json'
import scores from '../data/whole-box-grades.json'

const task = ref('boxes')
const language = ref('zh')
const budget = ref('128')
const rule = ref('exact_numeric')
const question = computed(() => problems.find(item => item.id === task.value + '_' + language.value))
const run = computed(() => budget.value === '128' ? shortRun : longRun)
const record = computed(() => run.value.records.find(item => item.id === question.value.id))
const group = computed(() => scores[budget.value])
const score = computed(() => group.value.find(row => row.id === question.value.id))
const present = computed(() => group.value.filter(row => row.box !== null).length)
const matches = computed(() => group.value.filter(row => row[rule.value]).length)
const pair = computed(() => [shortRun, longRun].map(r => r.records.find(item => item.id === question.value.id)))
const common = computed(() => {
  const [shorter, longer] = pair.value
  const firstDifference = shorter.output_ids.findIndex((token, i) => token !== longer.output_ids[i])
  return firstDifference === -1 ? shorter.output_ids.length : firstDifference
})
</script>

<template>
  <section class="box-experiment" aria-label="装箱与平均数实验">
    <div class="box-options">
      <label>题目<select v-model="task"><option value="boxes">装下全部小册子</option><option value="mean">每箱平均册数</option></select></label>
      <label>原题语言<select v-model="language"><option value="zh">中文</option><option value="en">英语</option></select></label>
      <label>最多生成<select v-model="budget"><option value="128">128 个词元</option><option value="256">256 个词元</option></select></label>
      <label>评分规则<select v-model="rule"><option value="exact_numeric">准确数值相等</option><option value="literal_match">方框文字相同</option></select></label>
    </div>
    <p class="box-prompt" :lang="language === 'en' ? 'en' : 'zh-CN'">{{ question.text }}</p>
    <dl class="box-verdict">
      <div><dt>提取到的最终值</dt><dd class="box-value">{{ score.box ?? '没有完整方框' }}</dd></div>
      <div><dt>参考值</dt><dd class="box-target">{{ score.target }}</dd></div>
    </dl>
    <p aria-live="polite" class="box-score">{{ score.box === null ? '未提取到答案' : score[rule] ? '符合当前规则' : '与当前规则不符' }}。已生成 {{ score.generated_tokens }} 个词元，{{ score.stop === 'limit' ? '达到长度上限' : '遇到结束标记' }}。</p>
    <details><summary>查看模型原样生成的文字</summary><pre class="box-output" :lang="language === 'en' ? 'en' : 'zh-CN'">{{ record.output }}</pre></details>
    <p class="box-prefix">两次输出从开头起共有 {{ common }} 个相同编号；短预算实际输出 {{ pair[0].predicted }} 个，长预算 {{ pair[1].predicted }} 个。</p>
    <div class="box-totals"><strong>同一预算下的四条回答</strong>
      <p>提取到答案 {{ present }} / 4，按当前规则命中 {{ matches }} / 4；只看已提取的回答，命中 {{ matches }} / {{ present }}。</p>
    </div>
  </section>
</template>

<style scoped>
.box-experiment { border-block: 2px solid var(--vp-c-brand-1); padding-block: 1rem; }
.box-options { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12rem),1fr)); gap: .65rem 1rem; }
.box-options label { display: grid; gap: .2rem; min-width: 0; font-weight: 600; }
.box-options select { width: 100%; min-width: 0; appearance: auto; font: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .3em .45em; }
.box-verdict { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: .6rem; }
.box-verdict div { padding: .6em; background: var(--vp-c-bg-soft); }
.box-verdict dt { color: var(--vp-c-text-2); font-size: .85em; }
.box-verdict dd { margin: .25em 0 0; font-weight: 650; }
.box-score { padding-inline-start: .65em; border-inline-start: 3px solid var(--vp-c-brand-1); }
.box-output { white-space: pre-wrap; overflow-wrap: anywhere; font: .86em/1.6 var(--vp-font-family-mono); background: var(--vp-c-bg-soft); padding: .75em; }
.box-totals p { margin: .25em 0 0; }
.box-score,.box-totals,.box-prefix { font-variant-numeric: tabular-nums; }
</style>
