<script setup>
import { ref, computed, onBeforeUnmount } from 'vue'
import AttemptPanel from './AttemptPanel.vue'
import { createClient, makeId, requestObject, statusLabels, reviewLabels } from './client'

const entry = ref(''), capability = ref(''), connected = ref(false), busy = ref(false)
const status = ref(null), tasks = ref([]), taskCursor = ref(null), taskId = ref('')
const history = ref([]), historyCursor = ref(null), view = ref(null), selectedAttempt = ref('')
const notes = ref([]), noteCursor = ref(null), noteView = ref(null), sidebarTab = ref('tasks')
const taskTitle = ref(''), query = ref(''), mode = ref('extract'), topK = ref(3)
const notice = ref(''), error = ref(''), errorCode = ref(''), pendingAsk = ref(null)
const noteTitle = ref(''), annotation = ref(''), saveIntent = ref(null), savedReceipt = ref(null), targetNote = ref(null)
const reviews = ref([]), noClaimsReason = ref(''), reviewDraftId = ref('')
const rawView = ref(null), rawText = ref(''), rawIsUtf8 = ref(true)
let pollTimer = null, disposed = false, lastTerminal = '', selectionVersion = 0
const pendingAsks = new Map()
const api = createClient(() => capability.value)
const currentTask = computed(() => tasks.value.find(t => t.task_id === taskId.value))
// Measure the text actually sent. HTML maxlength counts UTF-16 units and can discard valid input.
function codePoints(text) {
  let n = 0
  for (const _ of text) n++
  return n
}
const titleLimit = 160, queryLimit = 1024, noteLimit = 2000
const taskSize = computed(() => codePoints(taskTitle.value.trim()))
const titleSize = computed(() => codePoints(noteTitle.value.trim()))
const queryCharacters = computed(() => codePoints(query.value))
const annotationSize = computed(() => codePoints(annotation.value))
const reviewSizes = computed(() => reviews.value.map(item => codePoints(item.reason)))
const emptyReviewSize = computed(() => codePoints(noClaimsReason.value))
const reviewTooLong = computed(() => reviews.value.length
  ? reviewSizes.value.some(size => size > noteLimit) : emptyReviewSize.value > noteLimit)
const countLabel = (size, limit) => size > limit
  ? `超出 ${size - limit} 个码点，请缩短后再提交`
  : `${size} / ${limit} 码点`
const saveable = computed(() => view.value?.attempt.attempt_id === selectedAttempt.value
  && view.value?.attempt.task_id === taskId.value
  && view.value?.attempt.status === 'completed' && view.value?.draft && view.value.visibility === 'current')
const needsReview = computed(() => saveable.value && view.value.draft.origin !== 'extract')
const active = computed(() => ['queued', 'running'].includes(view.value?.attempt.status))
const displayOrigin = n => ({ extract: '原文摘录', generate: '模型候选', replay_fixture: '固定响应' })[n]

function clearError() { error.value = ''; errorCode.value = '' }
function clearNoteEditor() {
  noteTitle.value = ''; annotation.value = ''; saveIntent.value = null; savedReceipt.value = null; targetNote.value = null
}
function fail(exc) {
  if (exc.code === 'connection_changed') return
  error.value = exc.message || '无法连接本地程序。'; errorCode.value = exc.code || 'connection_error'
  if (exc.code === 'unauthorized') disconnect(false)
}
async function action(fn) {
  if (busy.value) return
  clearError(); notice.value = ''; busy.value = true
  try { await fn() } catch (exc) { fail(exc) } finally { busy.value = false }
}
function disconnect(clear = true) {
  selectionVersion++; pendingAsks.clear()
  clearTimeout(pollTimer); connected.value = false; capability.value = ''
  status.value = null; tasks.value = []; notes.value = []; history.value = []
  taskId.value = ''; selectedAttempt.value = ''; view.value = null; noteView.value = null; rawView.value = null
  clearNoteEditor(); pendingAsk.value = null; entry.value = ''; rawText.value = ''
  query.value = ''; taskTitle.value = ''; mode.value = 'extract'; topK.value = 3
  reviews.value = []; noClaimsReason.value = ''; reviewDraftId.value = ''; lastTerminal = ''
  if (clear) { clearError(); notice.value = '页面连接已断开。' }
}
async function loadTasks(more = false) {
  const page = await api('/api/tasks' + (more && taskCursor.value ? '?cursor=' + encodeURIComponent(taskCursor.value) : ''))
  tasks.value = more ? [...tasks.value, ...page.items] : page.items; taskCursor.value = page.next_cursor
}
async function loadNotes(more = false) {
  const page = await api('/api/notes' + (more && noteCursor.value ? '?cursor=' + encodeURIComponent(noteCursor.value) : ''))
  notes.value = more ? [...notes.value, ...page.items] : page.items; noteCursor.value = page.next_cursor
}
async function loadHistory(more = false) {
  if (!taskId.value) return
  const id = taskId.value, version = selectionVersion
  const page = await api(`/api/tasks/${id}/attempts` + (more && historyCursor.value ? '?cursor=' + encodeURIComponent(historyCursor.value) : ''))
  if (taskId.value !== id || version !== selectionVersion) return
  history.value = more ? [...history.value, ...page.items] : page.items; historyCursor.value = page.next_cursor
}
function applyView(value) {
  view.value = value
  if (value.draft?.draft_id !== reviewDraftId.value) {
    reviewDraftId.value = value.draft?.draft_id || ''
    reviews.value = (value.draft?.answer.claims || []).map((_, i) => ({ claim_index: i, verdict: 'unknown', reason: '' }))
    noClaimsReason.value = ''
  }
}
async function readAttempt(id) {
  const version = selectionVersion, task = taskId.value
  let value = await api('/api/attempts/' + id)
  while (!value.events_complete) {
    const page = await api(`/api/attempts/${id}?after_seq=${value.next_event_seq}`)
    value = { ...page, events: [...value.events, ...page.events] }
  }
  if (version === selectionVersion && id === selectedAttempt.value && task === taskId.value
      && value.attempt.task_id === task) applyView(value)
  return value
}
async function chooseTask(task) {
  selectionVersion++
  taskId.value = task.task_id; selectedAttempt.value = ''; view.value = null; noteView.value = null
  history.value = []; historyCursor.value = null
  clearNoteEditor(); pendingAsk.value = pendingAsks.get(task.task_id) || null; rawView.value = null; rawText.value = ''
  query.value = ''; mode.value = 'extract'; topK.value = 3
  await loadHistory()
}
async function chooseAttempt(id) {
  selectionVersion++
  selectedAttempt.value = id; view.value = null; noteView.value = null; rawView.value = null
  clearNoteEditor(); rawText.value = ''
  await readAttempt(id)
}
async function connect() {
  await action(async () => {
    capability.value = entry.value.trim()
    status.value = await api('/api/status'); entry.value = ''; connected.value = true
    await Promise.all([loadTasks(), loadNotes()])
    notice.value = '已连接本次本地程序。'
    schedulePoll()
  })
}
function schedulePoll() {
  clearTimeout(pollTimer)
  if (!disposed && connected.value) pollTimer = setTimeout(poll, active.value ? 750 : 2500)
}
async function poll() {
  try {
    const next = await api('/api/status')
    const scopeChanged = status.value && (status.value.index_sha256 !== next.index_sha256 || status.value.policy_revision !== next.policy_revision)
    status.value = next
    if (selectedAttempt.value && (active.value || scopeChanged)) {
      const value = await readAttempt(selectedAttempt.value)
      if (!['queued', 'running'].includes(value.attempt.status) && lastTerminal !== value.attempt.attempt_id) {
        lastTerminal = value.attempt.attempt_id
        await loadHistory()
      }
    }
    if (scopeChanged) {
      rawView.value = null
      await loadNotes()
      if (noteView.value) noteView.value = await api('/api/notes/' + noteView.value.note_id)
    }
  } catch (exc) { fail(exc) }
  finally { schedulePoll() }
}
async function createTask() {
  await action(async () => {
    if (!taskSize.value || taskSize.value > titleLimit) return
    const task = await api('/api/tasks', requestObject('task_create', { operation_id: makeId('create'), task_id: makeId('task'), title: taskTitle.value.trim() }))
    taskTitle.value = ''; await loadTasks(); await chooseTask(task); notice.value = '任务已创建。'
  })
}
async function ask(retry = false) {
  await action(async () => {
    if (!retry) {
      if (pendingAsk.value) throw new Error('请先用原请求 ID 确认上次提问的接收结果。')
      if (!query.value.trim() || queryCharacters.value > queryLimit || new TextEncoder().encode(query.value).length > 4096) throw new Error('请输入问题，最多 1024 个码点。')
      pendingAsk.value = requestObject('ask', { request_id: makeId('request'), task_id: taskId.value, query: query.value, collections: ['course'], top_k: Number(topK.value), mode: mode.value })
      pendingAsks.set(taskId.value, pendingAsk.value)
    }
    if (!pendingAsk.value || pendingAsk.value.task_id !== taskId.value) throw new Error('待确认请求不属于当前任务。')
    const accepted = await api('/api/asks', pendingAsk.value)
    pendingAsks.delete(taskId.value); pendingAsk.value = null
    await chooseAttempt(accepted.attempt_id); await loadHistory(); schedulePoll()
  })
}
async function cancel() {
  await action(async () => {
    const id = selectedAttempt.value
    await api(`/api/attempts/${id}/cancel`, requestObject('cancel', { operation_id: makeId('cancel'), attempt_id: id }))
    notice.value = '取消请求已接收，等待本地程序报告实际结束状态。'
    await readAttempt(id); schedulePoll()
  })
}
async function recompute() {
  await action(async () => {
    const id = selectedAttempt.value
    const accepted = await api(`/api/attempts/${id}/recompute`, requestObject('recompute', { request_id: makeId('request'), source_attempt_id: id, mode: 'extract' }))
    await chooseAttempt(accepted.attempt_id); await loadHistory(); schedulePoll()
  })
}
async function saveNote() {
  await action(async () => {
    if (!saveable.value) throw new Error('请先加载当前任务的完整草稿。')
    if (!saveIntent.value && (!titleSize.value || titleSize.value > titleLimit || annotationSize.value > noteLimit)) return
    if (!saveIntent.value) saveIntent.value = requestObject('save_note', {
      operation_id: makeId('save'), task_id: view.value.attempt.task_id, draft_id: view.value.draft.draft_id,
      note_id: targetNote.value?.note_id || makeId('note'), expected_revision: targetNote.value?.revision || 0,
      title: noteTitle.value.trim(), annotation: annotation.value,
    })
    const receipt = await api('/api/notes', saveIntent.value)
    if (receipt.outcome !== 'committed') throw new Error('提交结果尚未确认，请查询原操作。')
    savedReceipt.value = receipt; notice.value = '笔记已保存，回执已记录。'
    await loadNotes()
  })
}
async function queryReceipt() {
  await action(async () => {
    const receipt = await api('/api/operations/' + saveIntent.value.operation_id)
    savedReceipt.value = receipt; notice.value = '已取回原操作回执。'; await loadNotes()
  })
}
async function readNote(id) {
  await action(async () => { noteView.value = await api('/api/notes/' + id); selectedAttempt.value = ''; view.value = null; rawView.value = null })
}
async function editNote() {
  await action(async () => {
    const note = noteView.value.note
    await chooseTask({ task_id: note.task_id })
    const found = await api(`/api/notes/${note.note_id}/source`)
    await chooseAttempt(found.attempt.attempt_id)
    targetNote.value = { note_id: note.note_id, revision: note.revision }
    noteTitle.value = note.title; annotation.value = note.annotation; saveIntent.value = null; savedReceipt.value = null
  })
}
async function review() {
  await action(async () => {
    if (reviewTooLong.value) return
    const draft = view.value.draft
    await api('/api/reviews', requestObject('review', { operation_id: makeId('review'), task_id: draft.task_id,
      draft_id: draft.draft_id, candidate_sha256: draft.candidate_sha256,
      claim_reviews: reviews.value, no_claims_reason: reviews.value.length ? null : noClaimsReason.value }))
    await readAttempt(selectedAttempt.value); notice.value = '人工审核已记录，原答与已有笔记快照保持可核对。'
  })
}
async function showRaw(id) {
  await action(async () => {
    const result = await api(`/api/attempts/${selectedAttempt.value}?artifact_id=${id}`)
    rawView.value = result.requested_artifact
    if (!rawView.value) { rawText.value = ''; return }
    const bytes = Uint8Array.from(atob(rawView.value.body_base64), c => c.charCodeAt(0))
    try { rawText.value = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes); rawIsUtf8.value = true }
    catch { rawText.value = rawView.value.body_base64; rawIsUtf8.value = false }
  })
}
async function copyRaw() { await action(async () => { await navigator.clipboard.writeText(rawText.value); notice.value = '已复制当前显示的原件内容。' }) }
onBeforeUnmount(() => { disposed = true; clearTimeout(pollTimer); capability.value = '' })
</script>

<template>
  <div class="study-shell">
    <a href="#workspace" class="skip-link">跳到学习区</a>
    <header class="app-header">
      <div class="brand-mark" aria-hidden="true">书</div>
      <div class="brand"><span>零基础入门大模型</span><strong>课程学习助手</strong></div>
      <div class="connection-state"><span class="connection-dot" :class="{ online: connected }"></span>{{ connected ? '本地已连接' : '等待连接' }}</div>
    </header>

    <section v-if="!connected" class="connect-layout">
      <div class="connect-intro"><p class="eyebrow">一份问题，一组可核对的原文</p><h1>从一个具体问题开始。</h1><p>把检索到的材料、检查结果和自己的笔记放在同一处。默认使用原文摘录，无需模型服务。</p><ol><li><span>01</span>提出问题</li><li><span>02</span>查看原文和检查</li><li><span>03</span>保存笔记与回执</li></ol></div>
      <form class="connect-card" @submit.prevent="connect">
        <p class="eyebrow">连接这个本地程序</p><h2>输入本次连接令牌</h2>
        <label for="capability">连接令牌</label><input id="capability" v-model="entry" type="password" required autocomplete="off" spellcheck="false" placeholder="从启动终端复制" />
        <p class="muted">令牌只保留在页面内存。刷新页面后，需要重新粘贴。</p>
        <button class="primary" :disabled="busy || !entry.trim()">{{ busy ? '正在核对连接…' : '连接学习区 →' }}</button>
      </form>
    </section>

    <div v-if="connected" class="workspace-layout">
      <aside class="sidebar" aria-label="任务与笔记">
        <div class="sidebar-tabs"><button :disabled="busy" :aria-pressed="sidebarTab === 'tasks'" @click="sidebarTab = 'tasks'">学习任务</button><button :disabled="busy" :aria-pressed="sidebarTab === 'notes'" @click="sidebarTab = 'notes'; action(() => loadNotes())">笔记</button></div>
        <template v-if="sidebarTab === 'tasks'">
          <form class="new-task" @submit.prevent="createTask">
            <label for="task-title">新任务名称</label>
            <div class="inline-form">
              <input id="task-title" v-model="taskTitle" placeholder="例如：读懂模型输入" required
                aria-describedby="task-count" :aria-invalid="taskSize > titleLimit" />
              <button :disabled="busy || !taskSize || taskSize > titleLimit" aria-label="创建任务">＋</button>
            </div>
            <small id="task-count" class="field-count" :class="{ excess: taskSize > titleLimit }">{{ countLabel(taskSize, titleLimit) }}</small>
          </form>
          <p v-if="!tasks.length" class="muted">先建一个任务，问题和笔记会留在这里。</p>
          <ul class="nav-list"><li v-for="task in tasks" :key="task.task_id"><button :disabled="busy" :class="{ selected: task.task_id === taskId }" @click="action(() => chooseTask(task))"><span class="nav-symbol">⌑</span><span>{{ task.title }}</span></button></li></ul>
          <button :disabled="busy" v-if="taskCursor" class="text-button" @click="action(() => loadTasks(true))">更多任务</button>
        </template>
        <template v-else>
          <p v-if="!notes.length" class="muted">保存后的笔记会出现在这里。</p>
          <ul class="nav-list"><li v-for="note in notes" :key="note.note_id"><button :disabled="busy" @click="readNote(note.note_id)"><span class="nav-symbol">▤</span><span>{{ note.title || '当前内容已隐藏' }}<small>版本 {{ note.revision }} · {{ displayOrigin(note.origin) }}</small></span></button></li></ul>
          <button :disabled="busy" v-if="noteCursor" class="text-button" @click="action(() => loadNotes(true))">更多笔记</button>
        </template>
        <div class="sidebar-bottom"><span>{{ status?.queued_count || 0 }} 个问题排队</span><button class="text-button" @click="disconnect()">断开页面连接</button></div>
      </aside>

      <main id="workspace" class="workspace" tabindex="-1">
        <template v-if="noteView">
          <div class="page-title"><p class="eyebrow">已保存的笔记</p><h1>{{ noteView.note?.title || '内容已隐藏' }}</h1></div>
          <div v-if="noteView.visibility === 'redacted'" class="notice">当前资料范围不再允许显示这份笔记。</div>
          <article v-else class="saved-note reader-text">
            <div class="note-meta"><span>{{ displayOrigin(noteView.note.origin) }}</span><span>版本 {{ noteView.note.revision }}</span><span>保存时：{{ reviewLabels[noteView.note.saved_review_state] }}</span></div>
            <p v-if="noteView.visibility === 'historical'" class="notice">笔记引用的是历史资料版本。</p>
            <section v-for="(claim, i) in noteView.note.answer.claims" :key="i"><p class="claim-text">{{ claim.text }}</p><blockquote v-for="(c, j) in claim.citations" :key="j">{{ c.quote }}<small> — {{ c.evidence_id }}</small></blockquote></section>
            <p v-if="noteView.note.answer.follow_up">{{ noteView.note.answer.follow_up }}</p>
            <div class="annotation"><h3>我的注释</h3><p>{{ noteView.note.annotation || '没有附加注释。' }}</p><small>这是读者输入，单独保存。</small></div>
            <p v-if="noteView.latest_review">最新人工审核：{{ reviewLabels[noteView.latest_review.overall] }}</p>
            <button class="secondary" @click="editNote" :disabled="busy || noteView.visibility !== 'current'">修改这份笔记</button>
            <details><summary>保存身份</summary><dl class="metadata"><dt>笔记 ID</dt><dd>{{ noteView.note.note_id }}</dd><dt>操作 ID</dt><dd>{{ noteView.note.operation_id }}</dd><dt>内容 SHA</dt><dd>{{ noteView.note.note_sha256 }}</dd></dl></details>
          </article>
        </template>
        <template v-else-if="taskId">
          <div class="page-title"><p class="eyebrow">学习任务</p><h1>{{ currentTask?.title || '当前任务' }}</h1><p>先看原文，再判断回答，最后决定写进笔记什么。</p></div>
          <form class="question-form" @submit.prevent="ask(false)">
            <label for="question">这次想弄清什么？</label>
            <textarea id="question" v-model="query" rows="3" aria-describedby="question-count" required placeholder="例如：页面没有保存提示时，为什么要先查询原回执？" :aria-invalid="queryCharacters > queryLimit"></textarea>
            <div class="question-footer"><div class="mode-control"><label><input v-model="mode" type="radio" value="extract" />原文摘录</label><label :class="{ muted: !status?.capabilities.generate_configured }"><input v-model="mode" type="radio" value="generate" :disabled="!status?.capabilities.generate_configured" />本地模型生成</label></div><label class="top-k">最多选入<select v-model.number="topK" aria-label="最多选入段数"><option v-for="i in 6" :key="i" :value="i">{{ i }} 段</option></select></label><span id="question-count" class="field-count" :class="{ excess: queryCharacters > queryLimit }">{{ countLabel(queryCharacters, queryLimit) }}</span><button class="primary" :disabled="busy || !!pendingAsk || !query.trim() || queryCharacters > queryLimit">提交问题 ↗</button></div>
            <p v-if="!status?.capabilities.generate_configured" class="muted">当前可直接摘录原文；在终端配置本地模型后可启用生成。</p>
          </form>
          <div v-if="pendingAsk" class="notice">这次请求的接收结果尚未确认。<button class="text-button" @click="ask(true)">用原请求 ID 重取结果</button><code>{{ pendingAsk.request_id }}</code></div>
          <details class="history"><summary>本任务的历史 <span>{{ history.length }} 条已加载</span></summary><ul><li v-for="item in history" :key="item.attempt_id"><button :disabled="busy" :class="{ selected: selectedAttempt === item.attempt_id }" @click="action(() => chooseAttempt(item.attempt_id))"><span>{{ statusLabels[item.status] }} · {{ displayOrigin(item.mode) }}</span><small>{{ new Date(item.accepted_at_us / 1000).toLocaleString('zh-CN') }}</small></button></li></ul><button :disabled="busy" v-if="historyCursor" class="text-button" @click="action(() => loadHistory(true))">更多历史</button></details>
          <AttemptPanel v-if="view" :view="view" @cancel="cancel" @recompute="recompute" @raw="showRaw" />
          <section v-if="saveable" class="save-section">
            <form @submit.prevent="saveNote"><div class="section-label"><h2>{{ targetNote ? '更新笔记' : '把这份结果存成笔记' }}</h2><span>单独写入，凭回执确认</span></div>
              <label for="note-title">笔记标题</label>
              <input id="note-title" v-model="noteTitle" required :readonly="!!saveIntent"
                aria-describedby="title-count" :aria-invalid="titleSize > titleLimit" />
              <small id="title-count" class="field-count" :class="{ excess: titleSize > titleLimit }">{{ countLabel(titleSize, titleLimit) }}</small>
              <label for="annotation">我的注释</label>
              <textarea id="annotation" v-model="annotation" rows="3" :readonly="!!saveIntent"
                aria-describedby="annotation-count" :aria-invalid="annotationSize > noteLimit" placeholder="记下自己的理解，或还有哪些问题要核对。"></textarea>
              <small id="annotation-count" class="field-count" :class="{ excess: annotationSize > noteLimit }">{{ countLabel(annotationSize, noteLimit) }}</small>
              <button class="primary" :disabled="busy || !titleSize || titleSize > titleLimit || annotationSize > noteLimit || !!savedReceipt">{{ savedReceipt ? '已有保存回执' : saveIntent ? '用原操作再次确认保存' : '保存笔记' }}</button>
              <button v-if="saveIntent && !savedReceipt" type="button" class="secondary" @click="queryReceipt">查询原操作回执</button>
              <div v-if="saveIntent" class="operation-note">操作 ID：<code>{{ saveIntent.operation_id }}</code><p v-if="!savedReceipt">若连接中断，先查询这个 ID，不要换新 ID 自动重写。</p></div>
              <div v-if="savedReceipt" class="receipt" role="status"><strong>已提交 · 修订 {{ savedReceipt.result_revision }}</strong><code>{{ savedReceipt.target_id }}</code><button :disabled="busy" type="button" class="text-button" @click="readNote(savedReceipt.target_id)">打开已保存笔记 →</button></div>
            </form>
          </section>
          <details v-if="needsReview" class="review-section"><summary>人工审核语义支持 <span>{{ reviewLabels[view.review?.overall || 'unreviewed'] }}</span></summary>
            <p class="muted">逐条对照材料给出判断。机械检查不能替代这一步。</p>
            <form @submit.prevent="review">
              <fieldset v-for="(item, i) in reviews" :key="i">
                <legend>主张 {{ i + 1 }}</legend>
                <p>{{ view.draft.answer.claims[i].text }}</p>
                <label :for="'verdict-' + i">判断</label>
                <select :id="'verdict-' + i" v-model="item.verdict"><option value="unknown">无法判断</option><option value="supported">支持</option><option value="partial">部分支持</option><option value="unsupported">不支持</option></select>
                <label :for="'reason-' + i">理由</label>
                <textarea :id="'reason-' + i" v-model="item.reason" required rows="2"
                  :aria-describedby="'reason-count-' + i" :aria-invalid="reviewSizes[i] > noteLimit"></textarea>
                <small :id="'reason-count-' + i" class="field-count" :class="{ excess: reviewSizes[i] > noteLimit }">{{ countLabel(reviewSizes[i], noteLimit) }}</small>
              </fieldset>
              <template v-if="!reviews.length">
                <label for="no-claims">没有主张时的审核说明</label>
                <textarea id="no-claims" v-model="noClaimsReason" required rows="2"
                  aria-describedby="empty-count" :aria-invalid="emptyReviewSize > noteLimit"></textarea>
                <small id="empty-count" class="field-count" :class="{ excess: emptyReviewSize > noteLimit }">{{ countLabel(emptyReviewSize, noteLimit) }}</small>
              </template>
              <button class="secondary" :disabled="busy || reviewTooLong">记录人工审核</button>
            </form>
          </details>
        </template>
        <div v-else class="welcome"><p class="eyebrow">本地学习区</p><h1>先给问题一个位置。</h1><p>在左侧新建或选择学习任务。每次提问的原文、检查和保存回执都会归在任务下。</p><div class="welcome-rule"><span>问题</span><span>原文</span><span>笔记</span></div></div>
        <section v-if="rawView" class="raw-panel"><div class="section-label"><h2>诊断原件</h2><button class="text-button" @click="rawView = null">关闭原件</button></div><p>{{ rawView.metadata.byte_count }} B · {{ rawView.metadata.complete ? '接收完整' : '仅收到部分' }}</p><p v-if="!rawIsUtf8" class="notice">这段原件不能完整按UTF-8解码，以下保留Base64。</p><p v-if="rawIsUtf8 && rawText.charCodeAt(0) === 0xFEFF" class="notice">原件含UTF-8 BOM；文本复制会保留这个不可见的开头字符。</p><pre tabindex="0" aria-label="原件内容">{{ rawText }}</pre><button class="secondary" @click="copyRaw">{{ rawIsUtf8 ? '复制原始文本' : '复制 Base64' }}</button><dl class="metadata"><dt>SHA-256</dt><dd>{{ rawView.metadata.sha256 }}</dd></dl></section>
      </main>
    </div>
    <div class="feedback" :class="{ 'has-error': error }" aria-live="polite"><p v-if="error" role="alert">{{ error }} <code v-if="errorCode">{{ errorCode }}</code></p><p v-else-if="notice">{{ notice }}</p></div>
    <footer class="app-footer"><span>零基础入门大模型 / Lab 96</span><span>原文摘录 · 可核对的材料 · 独立保存回执</span></footer>
  </div>
</template>
