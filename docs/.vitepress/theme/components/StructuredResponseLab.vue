<script setup>
import { computed, ref } from 'vue'
import plain from '../../../../research/first-edition-review/part15-structured-record/plain.json'
import object from '../../../../research/first-edition-review/part15-structured-record/json-object.json'
import schema from '../../../../research/first-edition-review/part15-structured-record/schema.json'
import short from '../../../../research/first-edition-review/part15-structured-record/schema-short.json'
import checks from '../../../../research/first-edition-review/part15-structured-record/checks.json'

const settings = [
  { id: 'plain', name: '仅用提示 · 256 词元', record: plain },
  { id: 'json-object', name: 'JSON 对象 · 256 词元', record: object },
  { id: 'schema', name: '给定 Schema · 256 词元', record: schema },
  { id: 'schema-short', name: '给定 Schema · 24 词元', record: short },
]
const selected = ref('plain')
const active = computed(() => settings.find(row => row.id === selected.value))
const choice = computed(() => JSON.parse(active.value.record.body).choices[0])
const report = computed(() => checks[selected.value])
const layers = {json_syntax:'JSON 语法',schema:'Schema',business:'卡片事实',human_review:'人工复核'}
const fields = { material_id:'材料编号', material_version:'材料版本', gradient:'当前位置梯度', updated_w:'更新后的 w' }
const labels = {passed:'通过',failed:'未通过',not_checked:'未检查',error:'检查异常'}
</script>

<template>
  <section class="format-record" aria-label="检查四份原始响应">
    <label>生成设置
      <select v-model="selected">
        <option v-for="s in settings" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
    </label>
    <p>收到的回答原文</p>
    <pre tabindex="0">{{ choice.message.content }}</pre>
    <div aria-live="polite">
      <p>结束原因 <code>{{ choice.finish_reason }}</code></p>
      <dl>
        <div v-for="(name,key) in layers" :key="key">
          <dt>{{ name }}</dt><dd>{{ labels[report.checks[key]] }}</dd>
        </div>
      </dl>
      <div class="diagnosis">
        <strong>{{ report.state==='incomplete'?'未完整交付':'内容未通过' }}</strong>
        <div v-for="issue in report.failures" :key="issue.code" class="issue">
          <template v-if="issue.location.kind==='instance'">
            <div>{{ fields[issue.location.instance_path[0]] }} <code>{{ issue.location.instance_path[0] }}</code></div>
            <div class="values">回答写的是 {{ issue.observed }}，应为 {{ issue.expected }}</div>
          </template>
          <template v-else>
            <div class="location">第 {{ issue.location.line }} 行，第 {{ issue.location.column }} 列</div>
            <div>{{ selected==='plain'?'开头的反引号不属于 JSON。':'从这里开始的字符串还没闭合，回答就被截断了。' }}</div>
          </template>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.format-record { margin: 1.5rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .6rem; }
label { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; font-weight: 600; }
select { max-width: 100%; padding: .2rem .55rem; border: 1px solid var(--vp-c-divider); border-radius: .3rem; background: var(--vp-c-bg); color: var(--vp-c-text-1); }
.format-record p { margin: .75rem 0 .35rem; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; font-size: .87rem; padding: .65rem; background: var(--vp-c-bg-soft); }
dl { display: flex; flex-wrap: wrap; gap: .65rem 1.6rem; margin: .5rem 0; }
dd { margin: 0; font-weight: 600; }
select { min-height:44px; font:inherit; }
select:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:3px; }
.diagnosis { overflow-wrap:anywhere; }
.diagnosis code { white-space:normal; }
.issue { border-top:1px solid var(--vp-c-divider); padding:.35em 0; }
.values,.location { color:var(--vp-c-brand-1); }
</style>
