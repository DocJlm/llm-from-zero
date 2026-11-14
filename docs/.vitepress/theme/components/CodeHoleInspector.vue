<script setup>
import { computed, ref } from 'vue'
import cases from '../../../../labs/188-code-hole/cases.json'
import encodings from '../../../../labs/188-code-hole/encodings.json'
import executions from '../../../../labs/188-code-hole/executions.json'
import generations from '../../../../labs/188-code-hole/generated.json'
import generationTests from '../../../../labs/188-code-hole/generation-tests.json'

const task = ref('keep')
const model = ref('starcoder2-3b')
const spelling = ref('_')
const patch = ref('keep')
const mode = ref('native')
const example = computed(() => cases.find(c => c.id === task.value))
const fill = computed(() => cases.find(c => c.id === patch.value).middle)
const encoded = computed(() => encodings.find(r => r.case === task.value && r.model === model.value && r.delimiter === spelling.value))
const tested = computed(() => executions.filter(r => r.case === task.value && r.patch === patch.value))
const output = computed(() => generations.records.find(r => r.case === task.value && r.mode === mode.value))
const report = computed(() => generationTests.find(r => r.case === task.value && r.mode === mode.value))
</script>

<template>
  <section class="hole-lab" aria-label="代码填空实验">
    <label>任务<select v-model="task"><option value="keep">只返回非负的剩余数</option><option value="flag">返回差额和是否为负</option></select></label>
    <div class="hole-controls">
      <label>分词器<select v-model="model"><option value="starcoder2-3b">StarCoder2-3B</option><option value="santacoder">SantaCoder</option></select></label>
      <label>标记拼写<select v-model="spelling"><option value="_">下划线 _</option><option value="-">连字符 -</option></select></label>
    </div>
    <strong>模型收到的顺序</strong>
    <pre class="hole-prompt">{{ encoded.text }}</pre>
    <p class="hole-count" aria-live="polite">整串 {{ encoded.ids.length }} 个编号。{{ encoded.native ? '三个标记各占一个编号。' : '三个标记都被拆开。' }}</p>
    <details><summary>展开三个标记与完整输入编号</summary>
      <dl class="hole-markers"><template v-for="m in encoded.markers" :key="m.text"><dt>{{ m.text }}</dt><dd>{{ m.ids.join(' ') }}</dd></template></dl>
      <p class="hole-ids">{{ encoded.ids.join(' ') }}</p>
    </details>
    <label class="hole-patch">填回文件的手写候选<select v-model="patch"><option v-for="c in cases" :key="c.id" :value="c.id">{{ c.middle }}</option></select></label>
    <pre class="hole-file"><span>{{ example.prefix }}</span><mark>{{ fill }}</mark><span>{{ example.suffix }}</span></pre>
    <ul class="hole-results"><li v-for="r in tested" :key="r.input.join(',')">输入 {{ r.input.join('、') }} → {{ r.display }}</li></ul>
    <label>StarCoder2-3B 量化模型的实际生成输入<select v-model="mode"><option value="native">使用原生填空标记</option><option value="misspelled">把标记改成连字符</option><option value="prefix">只给光标左侧</option></select></label>
    <p>模型输出的一行</p><pre class="hole-output">{{ output.output || '（空行）' }}</pre>
    <p class="hole-score" aria-live="polite">{{ report.syntax === 'ok' ? '语法通过' : '语法检查报 '+report.syntax }}，通过 {{ report.passed }} / 3 个用例。</p>
    <ul v-if="report.tests.length" class="hole-generated-results"><li v-for="t in report.tests" :key="t.input.join(',')">输入 {{ t.input.join('、') }} → {{ t.display }}（{{ t.passed ? '符合预期' : '与预期不符' }}）</li></ul>
  </section>
</template>

<style scoped>
.hole-lab { border-block: 2px solid var(--vp-c-brand-1); padding: 1em 0; }
.hole-lab label { display: grid; gap: .2em; min-width: 0; font-weight: 600; }
.hole-lab select { appearance: auto; width: 100%; min-width: 0; padding: .3em; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .25em; font: inherit; }
.hole-controls { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12rem),1fr)); gap: .6em; margin-block: .6em 1em; }
.hole-lab pre { white-space: pre-wrap; overflow-wrap: anywhere; color: var(--vp-c-text-1); background: var(--vp-c-bg-soft); padding: .7em; line-height: 1.55; font: .87em/1.55 var(--vp-font-family-mono); }
.hole-lab mark { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1); font-weight: 650; }
.hole-count { border-inline-start: 3px solid var(--vp-c-brand-1); padding-inline-start: .65em; }
.hole-ids,.hole-markers { font: .85em/1.65 var(--vp-font-family-mono); overflow-wrap: anywhere; }
.hole-markers dd { margin: 0 0 .4em; }
.hole-patch { margin-top: 1em; }
.hole-score { font-weight: 600; }
.hole-results { font-variant-numeric: tabular-nums; padding-inline-start: 1.3em; }
</style>
