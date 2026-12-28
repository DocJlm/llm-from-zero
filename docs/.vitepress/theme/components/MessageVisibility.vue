<script setup>
import { computed, ref } from 'vue'
import data from '../../../../research/first-edition-review/message-visibility-20261228.json'

const show = ref(true)
const revoked = ref(false)
const mode = ref('full_history')
const options = {
  full_history: '两条原话',
  lossy_summary: '错误摘要',
  structured_state: '结构记录'
}
const key = computed(() => revoked.value ? 'revoked' : 'present')
const row = computed(() => data.runs.find(r => r.mode === mode.value && r.note === key.value))
const original = computed(() => data.runs.find(r => r.mode === mode.value && r.note === 'present'))
const current = computed(() => JSON.parse(data.last[key.value].content).current_application_status_and_filtered_memories)
const history = computed(() => data.history[mode.value])
const docs = JSON.parse(data.common[1].content).trusted_task_and_current_evidence.allowed_evidence
const excerpt = computed(() => {
  if (mode.value === 'full_history') return history.value[1].content
  const fields = JSON.parse(history.value[0].content)
  if (mode.value === 'lossy_summary') return fields.authored_lossy_summary
  const note = fields.structured_state.authored_note
  return note.status + ' · ' + note.next_step + '。同时附上核过的状态和三份资料。'
})
const payload = computed(() => JSON.stringify([...data.common, ...history.value, data.last[key.value]]))
</script>

<template>
  <section class="message-proof" aria-label="对照屏幕与本轮消息">
    <div class="actions">
      <div class="line">
        <strong>屏幕上的上一轮</strong>
        <button type="button" :aria-pressed="!show" @click="show = !show">隐藏旧对话</button>
      </div>
      <div class="screen" :class="{ blank: !show }">
        <template v-if="show">
          <div v-for="item in data.history.full_history" :key="item.role">
            <b>{{ item.role === 'user' ? '你' : '助手' }}</b>{{ item.content }}
          </div>
        </template>
        <span v-else>旧对话已折起。下面的消息仍按所选写法组装。</span>
      </div>
      <div class="line">
        <label for="history-choice">本轮怎样带上历史</label>
        <select id="history-choice" v-model="mode">
          <option v-for="(label, value) in options" :key="value" :value="value">{{ label }}</option>
        </select>
      </div>
      <div class="line">
        <span>私人笔记 M01</span>
        <button type="button" :aria-pressed="revoked" @click="revoked = !revoked">撤回笔记</button>
      </div>
    </div>
    <div class="assembled">
      <div class="line">
        <strong>本轮消息</strong>
        <span class="tally" role="status" aria-atomic="true">
          {{ row.count }} 条 · {{ row.bytes }} 字节
          <span v-if="revoked" class="delta">（少 {{ original.bytes - row.bytes }} 字节）</span>
        </span>
      </div>
      <dl>
        <dt>第 1、2 条</dt>
        <dd>系统要求、任务和资料 <span class="ids">{{ docs.map(d => d.doc_id).join('、') }}</span></dd>
        <dt>{{ row.count === 5 ? '第 3、4 条' : '第 3 条' }}</dt>
        <dd :class="{ caution: mode === 'lossy_summary' }">
          <b>{{ mode === 'full_history' ? '原话中的回复' : options[mode] }}</b>{{ excerpt }}
        </dd>
        <dt>第 {{ row.count }} 条</dt>
        <dd>
          <div v-if="revoked">记忆列表为空。M01 已撤回。</div>
          <div v-else><b>M01</b>{{ current.filtered_memories[0].text }}</div>
          状态为 <span class="ids">{{ current.status.phase }}</span>，尚无已接受的回执。
        </dd>
      </dl>
      <div class="finding">
        <template v-if="mode === 'lossy_summary'">摘要说已保存，最后一条却没有回执。不能凭摘要宣布完成。</template>
        <template v-else-if="revoked">笔记已移除。实际次数还可以查 T01，下次计划还可以查 T03。</template>
        <template v-else-if="mode === 'structured_state'">历史只占一条，却又附了一份资料。条数少，字节可以更多。</template>
        <template v-else>{{ show ? '试着隐藏旧对话，留意消息的条数和字节数。' : '两条原话仍在第 3、4 条里。这里只改了显示。' }}</template>
      </div>
      <details>
        <summary>核对完整消息和 SHA-256</summary>
        <div class="digest">{{ row.sha256 }}</div>
        <div class="payload" role="region" tabindex="0" aria-label="消息原文">{{ payload }}</div>
      </details>
    </div>
  </section>
</template>

<style scoped>
.message-proof {
  --ink: #06675b;
  --wash: #e7f5f0;
  --warning: #963f13;
  margin: 1.4em 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: .6em;
  color: var(--vp-c-text-1);
  font-size: .94em;
  line-height: 1.65;
  overflow-wrap: anywhere;
  container-type: inline-size;
}
.dark .message-proof { --ink: #72dfc7; --wash: #163c37; --warning: #ffb586; }
.actions, .assembled { padding: .85em 1.1em; }
.actions { background: var(--vp-c-bg-soft); border-radius: .6em .6em 0 0; }
.assembled { border-top: 1px dashed var(--vp-c-divider); }
.line { display: flex; align-items: baseline; gap: .35em .6em; justify-content: space-between; flex-wrap: wrap; }
.actions .line { align-items: center; }
.line + .line { margin-top: .45em; }
button, select {
  font: inherit;
  padding: .23em .65em;
  max-width: 100%;
  min-height: 2.5em;
  border: 1px solid var(--vp-c-text-3);
  border-radius: .35em;
  color: var(--vp-c-text-1);
  background-color: var(--vp-c-bg);
  cursor: pointer;
}
select { appearance: auto; }
button:hover, select:hover { border-color: var(--ink); }
button[aria-pressed="true"] { background-color: var(--ink); border-color: var(--ink); color: var(--vp-c-bg); }
button[aria-pressed="true"]::before { content: '✓ '; }
:is(button, select, summary, .payload):focus-visible { outline: 2px solid var(--ink); outline-offset: 3px; }
.screen { margin: .75em 0 1em; border-left: .2em solid var(--vp-c-divider); padding-left: .8em; }
.screen.blank { color: var(--vp-c-text-2); }
.screen div + div { margin-top: .35em; }
b { margin-right: .5em; }
dl { margin: .85em 0; display: grid; grid-template-columns: max-content 1fr; gap: .65em 1em; }
dt, dd { margin: 0; }
dt, .ids, .tally { color: var(--ink); font-weight: 600; font-variant-numeric: tabular-nums; }
.delta { display: inline-block; }
.caution { color: var(--warning); }
.finding { background: var(--wash); padding: .55em .8em; color: var(--ink); }
details { margin-top: .85em; }
summary { cursor: pointer; }
.digest, .payload { font: .87em/1.65 var(--vp-font-family-mono); padding: .5em; }
.payload { max-height: 17em; overflow: auto; white-space: pre-wrap; background: var(--vp-c-bg-soft); }
@container (max-width: 25em) {
  .actions, .assembled { padding: .8em; }
  dl { grid-template-columns: 1fr; gap: .12em; }
  dd + dt { margin-top: .6em; }
}
</style>
