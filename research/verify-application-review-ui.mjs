// Execute the real setup functions with explicit in-memory transport/clipboard doubles.
// This is a state-transition check, not a rendered-browser or server measurement.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import crypto from 'node:crypto'
const root = path.resolve(import.meta.dirname, '..')
const sourcePath = path.join(root, 'labs/96-assistant-delivery/ui/src/StudyAssistant.vue')
const source = fs.readFileSync(sourcePath, 'utf8').split('<script setup>')[1].split('</script>')[0].replace(/^import .*$/gm, '')
const out = path.resolve(process.argv[2]); fs.mkdirSync(out, { recursive: true })
if (fs.existsSync(path.join(out, 'report.json'))) throw Error('fresh output required')
const checks = []
function context(api) {
  const copied = []
  const ctx = vm.createContext({ ref: value => ({ value }), computed: fn => ({ get value() { return fn() } }),
    onBeforeUnmount() {}, createClient: () => api, makeId: p => p + '-new', requestObject: (kind, fields) => ({ schema_version: 'lab96.v1', kind, ...fields }),
    statusLabels: {}, reviewLabels: {}, TextEncoder, TextDecoder, Uint8Array, atob, setTimeout: () => 0, clearTimeout() {},
    navigator: { clipboard: { writeText: async text => copied.push(text) } } })
  vm.runInContext(source, ctx)
  return { ctx, copied, run: expression => vm.runInContext(expression, ctx) }
}
const attempt = (id, task) => ({ attempt: { attempt_id: id, task_id: task, status: 'completed' },
  draft: { draft_id: 'draft-' + id, origin: 'extract', answer: { claims: [] } }, visibility: 'current', events: [], events_complete: true })
async function check(name, fn) {
  try { checks.push({ name, ...await fn() }) } catch (e) { checks.push({ name, passed: false, error: String(e) }) }
}
await check('failed-selection-withdraws-old-draft', async () => {
  const t = context(async () => { throw Object.assign(Error('controlled read failure'), { code: 'record_missing' }) })
  t.ctx.original = attempt('a', 'task-a')
  const result = await t.run(`(async()=>{taskId.value='task-a';selectedAttempt.value='a';view.value=original;
    await action(()=>chooseAttempt('b'));return {selected:selectedAttempt.value,displayed:view.value?.attempt.attempt_id||null,
      saveable:!!saveable.value,error:errorCode.value}})()`)
  return { passed: result.selected === 'b' && result.displayed === null && !result.saveable && result.error === 'record_missing', result }
})
await check('late-read-cannot-restore-old-selection-generation', async () => {
  let release, first = true
  const t = context(async url => {
    if (url.endsWith('/a') && first) { first = false; return new Promise(resolve => { release = resolve }) }
    if (url.endsWith('/b')) return attempt('b', 'task-a')
    throw Error('controlled second read of a fails')
  })
  t.run(`taskId.value='task-a';selectedAttempt.value='a'`)
  const old = t.run(`readAttempt('a')`)
  await t.run(`chooseAttempt('b')`); await t.run(`action(()=>chooseAttempt('a'))`)
  release(attempt('a', 'task-a')); await old
  const result = t.run(`({selected:selectedAttempt.value,displayed:view.value?.attempt.attempt_id||null,saveable:!!saveable.value})`)
  return { passed: result.selected === 'a' && result.displayed === null && !result.saveable, result }
})
await check('cross-task-note-edit-and-pending-request-recovery', async () => {
  const calls = []
  const t = context(async (url, body) => {
    calls.push({ url, body })
    if (url === '/api/asks') throw Error('controlled ambiguous ask response')
    if (url.includes('/tasks/')) return { items: [{ attempt_id: url.includes('task-b') ? 'b' : 'a' }], next_cursor: null }
    if (url.endsWith('/source')) return { attempt: { attempt_id: 'b' } }
    if (url.endsWith('/b')) return attempt('b', 'task-b')
    throw Error('unexpected route ' + url)
  })
  await t.run(`(async()=>{await chooseTask({task_id:'task-a'});query.value='UNSENT_A_QUESTION';mode.value='generate';topK.value=5;
    await ask();historyCursor.value='cursor-a';noteView.value={note:{note_id:'note-b',task_id:'task-b',revision:1,title:'B',annotation:'B note'}};
    await editNote()})()`)
  const b = t.run(`({task:taskId.value,query:query.value,mode:mode.value,topK:topK.value,history:history.value,cursor:historyCursor.value,
    pending:pendingAsk.value,displayed:view.value?.attempt.attempt_id,target:targetNote.value,annotation:annotation.value})`)
  await t.run(`chooseTask({task_id:'task-a'})`)
  const a = t.run(`({task:taskId.value,pending:pendingAsk.value})`)
  return { passed: b.task === 'task-b' && b.query === '' && b.mode === 'extract' && b.topK === 3 && b.cursor === null
    && b.history[0]?.attempt_id === 'b' && b.pending === null && b.displayed === 'b' && b.target?.note_id === 'note-b'
    && b.annotation === 'B note' && a.pending?.task_id === 'task-a' && a.pending?.request_id === 'request-new', b, a, calls }
})
await check('diagnostic-BOM-copy-retains-exact-bytes', async () => {
  const rows = JSON.parse(fs.readFileSync(path.join(root, 'labs/96-assistant-delivery/results/network-http-final/N38-raw.json'), 'utf8'))
  const artifact = rows.find(r => r.metadata.role === 'generation_response')
  const t = context(async () => ({ requested_artifact: artifact }))
  await t.run(`showRaw('bom-artifact')`); await t.run(`copyRaw()`)
  const original = Buffer.from(artifact.body_base64, 'base64'), copied = Buffer.from(t.copied[0], 'utf8')
  return { passed: copied.equals(original), original_bytes: original.length, copied_bytes: copied.length,
    original_sha256: crypto.createHash('sha256').update(original).digest('hex'), copied_sha256: crypto.createHash('sha256').update(copied).digest('hex') }
})
const report = { passed: checks.every(c => c.passed), scope: 'real setup functions; explicit transport and clipboard doubles; no browser or model',
  source_sha256: crypto.createHash('sha256').update(fs.readFileSync(sourcePath)).digest('hex'), checks }
fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(report, null, 2)+'\n')
console.log(JSON.stringify({ passed: report.passed, checks: checks.length, failed: checks.filter(c => !c.passed).map(c => c.name) }))
process.exitCode = report.passed ? 0 : 1
