<script setup>
import { computed, ref } from 'vue'
import reference from '../../../../labs/166-proof-contract/reference/result.json'

const sources = import.meta.glob('../../../../labs/166-proof-contract/examples/*.lean', { eager: true, query: '?raw', import: 'default' })
const logs = import.meta.glob('../../../../labs/166-proof-contract/reference/logs/[0-9]*.txt', { eager: true, query: '?raw', import: 'default' })
const sourceByName = Object.fromEntries(Object.entries(sources).map(([path, content]) => [path.split('/').pop().replace('.lean', ''), content.trimEnd()]))
const logsByName = Object.fromEntries(Object.entries(logs).map(([path, content]) => [path.split('/').pop(), content.trimEnd()]))
const labels = { Counterexample: '给出反例', Correct: '直接证明', Helper: '辅助引理', Requirement: '交回原题', Assumed: '加入公理', ChangedGoal: '改写命题', Renamed: '更换名字', ChangedBody: '改写函数', Invalid: '类型不合' }
const verdicts = { accepted: '通过核验', rejected: '核验拒绝', compile_error: '编译失败' }
const candidate = ref('Counterexample')
const allowNegation = ref(false)
const index = computed(() => reference.results.findIndex(row => row.candidate === candidate.value && row.allow_negation === allowNegation.value))
const row = computed(() => reference.results[index.value])
const log = computed(() => logsByName[String(index.value + 1).padStart(2, '0') + '-' + row.value.candidate + '.txt'])
const targetText = computed(() => row.value.target === 'FalseRequirement' ? '对所有自然数 n，加票后等于 n + 1。' : '对所有自然数 n，加票后等于 n + 2。')
function choose(event) {
  candidate.value = event.target.value
  allowNegation.value = false
}
</script>

<template>
  <section class="proof-lab" aria-label="票夹证明实验">
    <div class="proof-choices">
      <label>候选提交<select :value="candidate" @change="choose"><option v-for="(label,key) in labels" :key="key" :value="key">{{ label }}</option></select></label>
      <label v-if="candidate === 'Counterexample'" class="proof-toggle"><input v-model="allowNegation" type="checkbox">允许反驳</label>
    </div>
    <p><strong>原题</strong>　<span class="proof-target">{{ targetText }}</span></p>
    <output aria-live="polite">
      <strong>{{ verdicts[row.verdict] }}</strong>
      <span>编译退出码 {{ row.compile_exit }} · {{ row.verifier_exit === null ? '核验器未运行' : '核验退出码 ' + row.verifier_exit }}</span>
    </output>
    <div :key="row.candidate + String(row.allow_negation)" class="proof-details">
      <details><summary>查看原题文件</summary><pre><code>{{ sourceByName[row.target] }}</code></pre></details>
      <details><summary>查看候选文件</summary><pre><code>{{ sourceByName[row.candidate] }}</code></pre></details>
      <details><summary>查看运行日志</summary><pre><code>{{ log }}</code></pre></details>
    </div>
  </section>
</template>

<style scoped>
.proof-lab { margin: 1.4em 0; padding: clamp(.7rem,2vw,1.25rem); border: 1px solid var(--vp-c-divider); border-inline-start: 4px solid var(--vp-c-brand-1); border-radius: 6px; min-width: 0; }
.proof-choices { display: flex; align-items: end; flex-wrap: wrap; gap: .55em 1.2em; }
.proof-choices label { display: grid; gap: .25em; max-width: 100%; }
.proof-choices select { appearance: auto; width: 10em; max-width: 100%; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-text-2); border-radius: 4px; padding: .3em; }
.proof-choices .proof-toggle { display: flex; align-items: center; gap: .4em; padding: .3em 0; cursor: pointer; }
.proof-toggle input { appearance: auto; width: 1em; height: 1em; accent-color: var(--vp-c-brand-1); }
.proof-lab :is(select,input,summary):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.proof-lab output { display: grid; gap: .2em; background: var(--vp-c-bg-soft); padding: .6em; }
.proof-details { margin-top: .6em; }
.proof-details summary { cursor: pointer; }
.proof-details pre { white-space: pre-wrap; overflow-wrap: anywhere; margin: .4em 0; padding: .55em; background: var(--vp-c-bg-soft); }
.proof-details pre code { white-space: inherit; overflow-wrap: inherit; padding: 0; background: transparent; }
</style>
