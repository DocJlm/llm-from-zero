<script setup>
import { computed } from 'vue'
import { statusLabels, reviewLabels, stageLabels, errorLabels } from './client'

const props = defineProps({ view: { type: Object, required: true } })
const emit = defineEmits(['cancel', 'recompute', 'raw'])
const attempt = computed(() => props.view.attempt)
const draft = computed(() => props.view.draft)
const active = computed(() => ['queued', 'running'].includes(attempt.value.status))
const stageEnds = computed(() => props.view.events.filter(e => e.phase === 'end' || e.stage === 'recovery'))
const lastStage = computed(() => props.view.events.at(-1)?.stage)
const origin = computed(() => ({ extract: '原文摘录', generate: '模型候选', replay_fixture: '作者固定响应' })[attempt.value.request.mode])
const semantic = computed(() => props.view.review?.overall || draft.value?.initial_review_state)
const layerLabels = { backend: '后端状态', parse: '原始 JSON', schema: '回答结构', binding: '材料绑定', citations: '引文位置', current_sources: '当前资料' }
function sourceLabel(id) {
  const i = props.view.packet?.evidence.findIndex(e => e.evidence_id === id) ?? -1
  return i >= 0 ? `原文 ${String(i + 1).padStart(2, '0')}` : id
}
function focusSource(id) {
  document.getElementById('source-' + id)?.focus()
}
</script>

<template>
  <section class="attempt-panel" aria-label="当前尝试">
    <div class="result-heading">
      <div><p class="eyebrow">这次尝试</p><h2>{{ origin }}</h2></div>
      <span class="status-pill" :class="attempt.status">{{ statusLabels[attempt.status] }}</span>
    </div>
    <p class="question-echo">{{ attempt.request.query }}</p>
    <div class="run-line" aria-live="polite">
      <span v-if="active" class="busy-dot" aria-hidden="true"></span>
      <span v-if="active">{{ attempt.status === 'queued' ? '等待前一个问题结束' : (stageLabels[lastStage] || '本地程序处理中') }}</span>
      <span v-else-if="attempt.status !== 'completed'">{{ errorLabels[attempt.stop_reason] || '本次尝试未完成，可查看下方检查与原件。' }}</span>
      <span v-else-if="view.visibility === 'current'">材料和检查已记录，保存笔记是下一步操作。</span>
      <span v-else>这次尝试已结束；当前可查看的内容见下方。</span>
      <button v-if="active" class="text-button" @click="emit('cancel')">取消这次尝试</button>
      <button v-else class="text-button" @click="emit('recompute')">用当前资料重新摘录</button>
    </div>
    <div v-if="view.visibility !== 'current'" class="notice">
      {{ view.visibility === 'redacted' ? '当前资料范围不再允许显示这份内容。原件和草稿已隐藏。' : '这里保留的是此前资料版本。重新计算后，才能保存新的笔记。' }}
    </div>

    <div v-if="view.visibility !== 'redacted'" class="reading-columns">
      <section class="answer-column reader-text" aria-labelledby="answer-title">
        <div class="section-label"><h3 id="answer-title">{{ origin === '原文摘录' ? '选入的完整原文' : '待审核的回答' }}</h3><span v-if="semantic" class="quiet-label">{{ reviewLabels[semantic] }}</span></div>
        <p v-if="active" class="empty-copy">完成后会在这里显示实际结果。</p>
        <p v-else-if="!draft" class="empty-copy">没有生成可保存的草稿。已有的材料和原件仍可用于排错。</p>
        <template v-if="draft">
          <p v-if="draft.answer.answer_type === 'insufficient'" class="notice">{{ draft.answer.follow_up }}</p>
          <article v-for="(claim, i) in draft.answer.claims" :key="i" class="claim">
            <div class="claim-number">{{ String(i + 1).padStart(2, '0') }}</div>
            <div>
              <p class="claim-text">{{ claim.text }}</p>
              <template v-for="(citation, ci) in claim.citations" :key="ci">
                <button class="source-link" @click="focusSource(citation.evidence_id)">{{ sourceLabel(citation.evidence_id) }} ↗</button>
                <blockquote v-if="draft.origin !== 'extract'">{{ citation.quote }}</blockquote>
              </template>
            </div>
          </article>
          <p v-if="draft.answer.answer_type === 'answer' && draft.answer.follow_up" class="muted">{{ draft.answer.follow_up }}</p>
        </template>
      </section>
      <aside class="evidence-column" aria-label="本次材料">
        <div class="section-label"><h3>本次材料</h3><span>{{ view.packet?.evidence.length ?? 0 }} 段</span></div>
        <p v-if="view.packet && !view.packet.evidence.length" class="empty-copy">当前允许的资料没有匹配片段。</p>
        <article v-for="(evidence, i) in view.packet?.evidence || []" :id="'source-' + evidence.evidence_id" :key="evidence.evidence_id" class="evidence-card" tabindex="0">
          <div class="evidence-meta"><strong>原文 {{ String(i + 1).padStart(2, '0') }}</strong><span>版本 {{ evidence.revision }}</span></div>
          <p>{{ evidence.text }}</p>
          <details><summary>核对来源位置</summary><dl class="metadata">
            <dt>资料</dt><dd>{{ evidence.doc_id }}</dd><dt>字符区间</dt><dd>[{{ evidence.start }}, {{ evidence.end }})</dd>
            <dt>片段 SHA</dt><dd>{{ evidence.text_sha256 }}</dd>
          </dl></details>
        </article>
        <p v-if="view.packet?.dropped.length" class="muted">预算检查移除了 {{ view.packet.dropped.length }} 个末尾整段；选入段落没有被截短。</p>
      </aside>
    </div>

    <details class="diagnostics">
      <summary>检查、阶段与原件 <span>{{ view.check?.mechanical_pass ? '机械检查通过' : '查看实际记录' }}</span></summary>
      <p v-if="draft?.origin !== 'extract' && view.check?.mechanical_pass" class="muted">引文能定位，不等于主张已经得到语义支持。</p>
      <ol v-if="view.check" class="check-list">
        <li v-for="layer in view.check.layers" :key="layer.layer"><span :class="'check-' + layer.status">{{ layer.status === 'passed' ? '✓' : layer.status === 'rejected' ? '×' : '—' }}</span><strong>{{ layerLabels[layer.layer] }}</strong><code v-if="layer.code">{{ layer.code }}</code></li>
      </ol>
      <div class="event-list" tabindex="0" aria-label="实际阶段记录">
        <table><thead><tr><th>序号</th><th>阶段</th><th>状态</th></tr></thead><tbody>
          <tr v-for="event in stageEnds" :key="event.seq"><td>{{ event.seq }}</td><td>{{ stageLabels[event.stage] }}</td><td>{{ event.status }}<small v-if="event.code"> · {{ event.code }}</small></td></tr>
        </tbody></table>
      </div>
      <p class="muted" v-if="attempt.elapsed_ms !== null">{{ attempt.status === 'interrupted' ? '旧进程已观察时段的下界' : '接受到收尾的实际用时' }}：{{ (attempt.elapsed_ms / 1000).toFixed(3) }} 秒。</p>
      <p class="muted" v-if="attempt.server_cleanup === 'unknown'">服务器是否结束计算仍未知；本地接收停止不能证明远端已取消。</p>
      <div class="artifact-buttons"><button v-for="artifact in view.artifacts" :key="artifact.artifact_id" class="secondary compact" @click="emit('raw', artifact.artifact_id)">{{ ({ tokenize_request: '分词请求', tokenize_response: '分词响应', generation_request: '生成请求', generation_response: '生成原答', fixture_candidate: '固定响应原件', extracted_candidate: '摘录原件' })[artifact.role] }} · {{ artifact.byte_count }} B{{ artifact.complete ? '' : ' · 不完整' }}</button></div>
      <dl class="metadata"><dt>尝试 ID</dt><dd>{{ attempt.attempt_id }}</dd><dt>请求 ID</dt><dd>{{ attempt.request_id }}</dd><dt>停止原因</dt><dd>{{ attempt.stop_reason || '尚未结束' }}</dd></dl>
    </details>
  </section>
</template>
