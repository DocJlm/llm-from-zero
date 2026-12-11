// Reuse the previous query sample across content changes, without freezing the term count.
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import MiniSearch from 'minisearch'
import { makeLoader } from '../../docs/.vitepress/search-reuse.mjs'
import { openPostings } from '../../docs/.vitepress/search-postings.mjs'
import { tokenizeSearch } from '../../docs/.vitepress/search-tokenizer.mjs'

const read = p=>JSON.parse(readFileSync(new URL(p, import.meta.url)))
const sha = b=>createHash('sha256').update(b).digest('hex')
const alt = process.env.LLM_BOOK_REVIEW_DIR
const dist = alt ? resolve(alt,'normal') : resolve('docs/.vitepress/dist')
const outputStem = process.argv[2] ?? 'split-ties'
const hanTitles = outputStem === 'han-titles'
const spanMarks = outputStem === 'span-marks' || hanTitles
const headingReturn = outputStem === 'heading-return' || spanMarks
const studyRoutes = outputStem === 'study-routes' || headingReturn
const recordWeights = outputStem === 'record-weights' || studyRoutes
const factualityUnits = outputStem === 'factuality-units' || recordWeights
const adapterReload = outputStem === 'adapter-reload' || factualityUnits
const projectWalk = outputStem === 'project-walk' || adapterReload
const roomStudy = outputStem === 'room-study' || projectWalk
const glmOutputs = outputStem === 'glm-outputs' || roomStudy
const glmWindows = outputStem === 'glm-windows' || glmOutputs
const rankShares = outputStem === 'rank-shares' || glmWindows
const gradientSteps = outputStem === 'gradient-steps' || rankShares
const viewControls = outputStem === 'view-controls' || gradientSteps
const answerUnits = outputStem === 'answer-units' || viewControls
const studyControls = outputStem === 'study-controls' || answerUnits
const tokenFields = outputStem === 'token-fields' || studyControls
const scoringEvidence = outputStem === 'scoring-evidence' || tokenFields
const claudeRepairs = outputStem === 'claude-repairs' || scoringEvidence
const dsaReader = outputStem === 'dsa-reader' || claudeRepairs
const historyState = outputStem === 'history-state' || dsaReader
const nemotronWidth = outputStem === 'nemotron-width' || historyState
const probeStorage = outputStem === 'probe-storage' || nemotronWidth
const teacherGuard = outputStem === 'teacher-guard' || probeStorage
const m4Cache = outputStem === 'm4-cache' || teacherGuard
const pythiaRelease = outputStem === 'pythia-release' || m4Cache
const notices = outputStem === 'site-notices' || pythiaRelease
const smolViews = outputStem === 'smol-views' || notices
const tulu = outputStem === 'tulu-reader' || smolViews
const molmoPoints = outputStem === 'molmo-points' || tulu
const byteScores = outputStem === 'byte-scores' || molmoPoints
const microbatches = outputStem === 'microbatch' || byteScores
const shelfChart = outputStem === 'shelf-chart' || microbatches
const r1Family = outputStem === 'r1-family' || shelfChart
const routing = outputStem === 'reasoning-budgets' || r1Family
const history = outputStem === 'gpt4-omni' || routing
const base = 'http://127.0.0.1:' + (hanTitles ? '4275' : spanMarks ? '4274' : headingReturn ? '4273' : studyRoutes ? '4272' : alt ? '4271' : history ? '4270' : '4267') + '/llm-from-zero/'
let {asset} = read('../proof-pages-v1/production-search.json')
if (history) {
  const indexes = readdirSync(join(dist,'assets/chunks')).filter(n => n.startsWith('@localSearchIndexroot.') && n.endsWith('.js'))
  assert.equal(indexes.length,1)
  const name = indexes[0]
  const local = readFileSync(join(dist,'assets/chunks',name))
  const response = await fetch(base+'assets/chunks/'+name)
  assert.equal(response.status,200)
  assert.ok(local.equals(Buffer.from(await response.arrayBuffer())))
  asset = {name,bytes:local.length,sha256:sha(local)}
}
const path = join(dist,'assets/chunks',asset.name)
assert.equal(sha(readFileSync(path)),asset.sha256)
const json = (await import(pathToFileURL(path))).default
const {parts,...header} = JSON.parse(json)
const names = parts.map(p=>p.fileName)
assert.deepEqual([...names].sort(),readdirSync(join(dist,'assets/search')).map(k=>'assets/search/'+k).sort())
const files = new Map()
async function get({fileName,integrity,count,initials}) {
  assert.match(fileName,/^assets\/search\/[0-9a-f]{32}\.json$/)
  const raw = readFileSync(join(dist,fileName))
  assert.equal(fileName,'assets/search/'+sha(raw).slice(0,32)+'.json')
  assert.equal(integrity,'sha256-'+createHash('sha256').update(raw).digest('base64'))
  const r = await fetch(base+fileName,{integrity,redirect:'error'})
  assert.equal(r.status,200)
  assert.ok(raw.equals(Buffer.from(await r.arrayBuffer())))
  const rows = JSON.parse(raw)
  assert.equal(count,rows.length)
  assert.equal(initials,[...new Set(rows.map(([word])=>word[0]))].join(''))
  files.set(fileName,rows)
}
for(let i=0;i<parts.length;i+=6) await Promise.all(parts.slice(i,i+6).map(get))
const full = openPostings({...header,rows:names.flatMap(k=>files.get(k))})()
assert.equal(sha(JSON.stringify(full)),header.sourceSHA256)
const options = {fields:['title','titles','text'],storeFields:['title','titles'],tokenize:tokenizeSearch,
  searchOptions:{fuzzy:false,prefix:true,combineWith:'AND',boost:{title:4,text:2,titles:1}}}
const ref = MiniSearch.loadJS(full,options)
const loader = makeLoader(globalThis,p=>files.get(p.fileName))
const current = loader.loadJSON(json,options)
const anchor='/llm-from-zero/zh-cn/labs/document-splits#tie-rule'
const checks=read('./search-parts-index.json').checks.map(r=>r.query)
if (history) asset.documents = ref.documentCount
const hasShiftedWindows = outputStem === 'shifted-windows' || history
const hasTopicProject = outputStem === 'topic-project' || hasShiftedWindows
const hasMiMo = outputStem === 'mimo-evidence' || hasTopicProject
const hasCurvature = outputStem === 'batch-curvature' || hasMiMo
const hasBudgetReplay = outputStem === 'budget-replay' || hasCurvature
const hasDeepMath = outputStem === 'deeper-math' || hasBudgetReplay
const hasReaderInputs = outputStem === 'reader-inputs' || hasDeepMath
const hasFunctionLesson = outputStem === 'function-log' || hasReaderInputs
const baseStem = hasFunctionLesson ? 'ordered-records' : outputStem
const hasKimiExercise = ['kimi-sparse', 'gemini-four', 'paper-titles', 'word-diversity', 'output-head-count', 'ordered-records'].includes(baseStem)
const review = hasKimiExercise ? 'feedback-agreement' : outputStem
assert.ok(['split-ties','part12-profiling','part12-recompute','flow-tracking','reading-address','resume-cursor','field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review))
const expected = new Map([
  ['只换平票规则',anchor],
  ['谁的满分会消失',anchor],
  ['compare_ties',anchor.replace('#tie-rule','#run-grid')]
])
if (review!=='split-ties') {
  const section = '/llm-from-zero/zh-cn/course/12-training-systems/training-profiling#'
  expected.set('每秒更新更少',section+'updates-and-targets')
  expected.set('不装训练框架',section+'不装训练框架也能复算')
  expected.set('沿补采记录',section+'profile-recovery')
}
if (['part12-recompute','flow-tracking','reading-address','resume-cursor','field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const section = '/llm-from-zero/zh-cn/course/12-training-systems/activation-recompute#'
  expected.set('哪部分还在模型里',section+'storage-overlap')
  expected.set('复算两份并集',section+'storage-union-code')
  expected.set('check_union.py',section+'storage-union-code')
}
if (['flow-tracking','reading-address','resume-cursor','field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const section = '/llm-from-zero/zh-cn/course/16-multimodal/flow-matching#flow-point-errors'
  expected.set('固定编号再换预算',section)
  expected.set('最大偏差点编号',section)
  expected.set('复算脚本',section)
}
if (['reading-address','resume-cursor','field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const library = '/llm-from-zero/zh-cn/reading#我的阅读与收藏'
  expected.set('从分享链接读到一半',library)
  expected.set('我的阅读与收藏',library)
}
if (['resume-cursor','field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/12-training-systems/training-plan-and-recovery#'
  expected.set('两处错误碰巧抵消',course+'resume-cursor')
  expected.set('关掉进程再接着算',course+'resume-process')
  expected.set('两次调用等于连续两步吗',course+'resume-records')
}
if (['field-evidence','math-lean','integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/15-applications/structured-output#'
  expected.set('小数末位去哪了',course+'decimal-example')
  expected.set('从同一份原文读两次',course+'decimal-replay')
}
if (['integer-accumulator','save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/13-inference-deployment/affine-quantization#'
  expected.set('每个乘积都放得下',course+'partial-overflow')
  expected.set('五对四位码究竟要留几位',course+'integer-bound')
  expected.set('sum_codes.py',course+'integer-replay')
}
if (['save-race','text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/15-applications/delivering-a-debuggable-assistant#'
  expected.set('两个窗口都看到了修订',course+'two-editors')
  expected.set('two_edits.py',course+'save-replay')
}
if (['text-limits','client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  expected.set('标题写满一半', '/llm-from-zero/zh-cn/course/05-text-language/unicode-and-utf8#utf16-units')
  expected.set('刚好写满的标题', '/llm-from-zero/zh-cn/course/15-applications/delivering-a-debuggable-assistant#title-budget')
}
if (['client-queue','joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/13-inference-deployment/benchmark#'
  expected.set('怎么能排队三十秒',course+'queue-area')
  expected.set('复算平均排队数',course+'queue-replay')
  expected.set('count_waiting.py',course+'queue-replay')
}
if (['joint-evidence','bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/15-applications/retrieval-grounded-answers#'
  expected.set('两条引文都找到了',course+'join-evidence')
  expected.set('换一条结束记录',course+'join-replay')
  expected.set('check_interval.py',course+'join-replay')
}
if (['bind-result','feedback-agreement'].includes(review)) {
  const course = '/llm-from-zero/zh-cn/course/15-applications/agent-control-loop#'
  expected.set('查到哪条就读哪条',course+'bind-result')
  expected.set('只改候选版本',course+'bind-replay')
  expected.set('follow_record.py',course+'bind-replay')
}
if (review==='feedback-agreement') {
  const section='/llm-from-zero/zh-cn/course/10-finetuning/preferences-and-reward-models#feedback-and-agreement'
  expected.set('怎样查出助手在附和',section)
  expected.set('核对分母和两次判断',section)
}
if (hasKimiExercise) {
  const section = '/llm-from-zero/zh-cn/models/kimi-k3#sparse-positions'
  expected.set('怎样从长材料里挑位置', section)
  expected.set('多选一个位置', section)
}
if (['gemini-four', 'paper-titles', 'word-diversity', 'output-head-count', 'ordered-records'].includes(baseStem)) {
  const chapter = '/llm-from-zero/zh-cn/models/gemini#'
  expected.set('沿两条引用找全下一层', chapter+'graphwalks-f1')
  expected.set('讲义能离线打开', chapter+'nano-readiness')
}
if (['word-diversity','output-head-count','ordered-records'].includes(baseStem)) {
  const target = '/llm-from-zero/zh-cn/course/05-text-language/sampling#count-distinct-words'
  expected.set('用词有多少变化',target)
  expected.set('把第三条再收录一次',target)
}
if (['output-head-count','ordered-records'].includes(baseStem)) {
  const target = '/llm-from-zero/zh-cn/course/09-modern-architectures/architecture-budgets#count-output-head'
  expected.set('填进预算表',target)
  expected.set('为什么还能数到输出头',target)
}
if (baseStem === 'ordered-records') {
  const target = '/llm-from-zero/zh-cn/course/02-computer-python/functions-and-dictionaries#ordered-record-ids'
  expected.set('保留第一次出现的位置',target)
  expected.set('为什么周二也多了一道',target)
}
if (hasFunctionLesson) {
  const course = '/llm-from-zero/zh-cn/course/02-computer-python/'
  expected.set('同一组题数再算一次', course + 'functions-and-dictionaries#repeat-calculation')
  expected.set('还算纯函数吗', course + 'functions-and-dictionaries#repeat-calculation')
  expected.set('空报告出在哪一步', course + 'exceptions-and-debugging#empty-report-log')
  expected.set('只想看值得留意的事件', course + 'exceptions-and-debugging#empty-report-log')
}
if (hasReaderInputs) {
  const course = '/llm-from-zero/zh-cn/course/02-computer-python/'
  expected.set('这道题有参考答案吗', course + 'text-files-and-json#missing-answer')
  expected.set('多算多少条参考答案', course + 'text-files-and-json#missing-answer')
  expected.set('下载本节的 Notebook 实验包', course + 'notebooks-and-scripts#打开本书的配套文件')
}
if (hasDeepMath) {
  const math = '/llm-from-zero/zh-cn/course/03-math-ml/'
  expected.set('沿哪个方向量', math + 'dot-products-linear-maps#one-projection')
  expected.set('四张卡通过三张', math + 'random-variables-and-distributions#predict-next-card')
  expected.set('六次用时来自哪两组', math + 'regularization-and-early-stopping#six-times-em')
  expected.set('第一组最多占六成', math + 'regularization-and-early-stopping#six-times-em')
}
if (hasBudgetReplay) {
  const course = '/llm-from-zero/zh-cn/course/'
  expected.set('还能复算第二条预测吗', course + '03-math-ml/multiclass-softmax-cross-entropy#reopen-prediction')
  expected.set('究竟有几个模型规模', course + '09-modern-architectures/scaling-laws#one-size-many-points')
  expected.set('两条公式在同一规模完全吻合', course + '09-modern-architectures/scaling-laws#one-size-many-points')
}
if (hasCurvature) {
  const course = '/llm-from-zero/zh-cn/course/03-math-ml/'
  expected.set('用两条记录走一步', course + 'linear-regression-gradient-descent#batch-curvature')
  expected.set('另一个方向已经来回跳', course + 'linear-regression-gradient-descent#batch-curvature')
  expected.set('哪两张卡会恢复到中心', course + 'dot-products-linear-maps#one-projection')
}
if (hasMiMo) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('用投影行数认出 KV 头', book + 'models/mimo-v2-5-6#read-qkv-shape')
  expected.set('图 13 的三部分怎样连起来', book + 'papers/mimo-v2-6#fixed-prefix')
  expected.set('表 6 的最后一列要逐行读', book + 'papers/mimo-v2-6#one-checkpoint-per-domain')
  expected.set('把学生送回固定历史重答一轮', book + 'labs/mimo-evidence-ledger#reroll-one-turn')
}
if (hasTopicProject) {
  const course = '/llm-from-zero/zh-cn/course/04-neural-networks/'
  expected.set('留哪一步评测',course+'checkpoints-and-resume#choose-and-resume')
  expected.set('从哪一步续训',course+'checkpoints-and-resume#choose-and-resume')
  expected.set('哪一笔字节真的减半',course+'cpu-to-gpu#count-training-bytes')
  expected.set('换掉同批的邻居',course+'validation-modes-and-regularization#change-neighbor')
}
if (hasShiftedWindows) {
  const course = '/llm-from-zero/zh-cn/course/05-text-language/'
  expected.set('还原不出原来的重音',course+'tokenizers-and-bpe#roundtrip-bytes')
  expected.set('同样计 13 道题',course+'next-token-objective#shifted-windows')
  expected.set('每一道看到的前文',course+'next-token-objective#shifted-windows')
}
if (history) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('只换掉测试文本',book+'course/07-first-training/reading-training-results#changed-test-text')
  expected.set('哪些题的结果变了',book+'course/17-independent-research/reading-research-evidence#paired-margins')
  expected.set('绿点有没有参与拟合',book+'papers/gpt4-scaling#loss-fit')
  expected.set('平均 320 毫秒',book+'models/gpt4-to-omni#voice-wait')
}
if (routing) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('四次全对的有几题',book+'papers/o1-learning-to-reason#four-ballots')
  expected.set('四次都对，究竟在数什么',book+'models/openai-reasoning#four-clean-runs')
  expected.set('允许 Python 后',book+'models/openai-reasoning#python-on-aime')
  expected.set('同样多的长窗口',book+'labs/answer-routing#matched-budget')
  expected.set('为什么分支各自的平均分不能直接拼起来',book+'models/gpt5-routing#conditional-route')
}
if (r1Family) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('两份 1.5B 的差额',book+'models/deepseek-r1#one-extra-matrix')
  expected.set('能直接交换 token 编号吗',book+'models/deepseek-r1#tokenizer-identity')
  expected.set('两个 32B 到底改了什么',book+'papers/deepseek-r1#two-32b-rows')
  expected.set('分别在哪张表',book+'papers/deepseek-r1#which-baseline')
}
if (shelfChart) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('哪一款更会读图',book+'models/claude-vision#march-vision')
  expected.set('十个百分点是哪一行',book+'models/claude-vision#june-chart-score')
  expected.set('对应多少图文件',book+'papers/chartqa#questions-and-images')
  expected.set('应该乘哪个数',book+'papers/chartqa#five-percent-of-what')
  expected.set('只改一根条',book+'labs/shelf-chart#change-one-bar')
}
if (microbatches) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('蓝块里的 1 表示一层',book+'papers/ultrascale-pipeline#layers-or-batches')
  expected.set('九格空等',book+'papers/ultrascale-pipeline#bubble-denominators')
  expected.set('同一行日志',book+'papers/ultrascale-pipeline#logged-and-backward')
  expected.set('改排程和分母',book+'labs/microbatch-reduction#pick-the-denominator')
  expected.set('零个有效位置为什么还要回消息',book+'labs/microbatch-reduction#empty-microbatch')
}
if (byteScores) {
  const course = '/llm-from-zero/zh-cn/course/'
  expected.set('为什么会被计成六个字节',course+'05-text-language/perplexity#pieces-before-text')
  expected.set('实际用了几个',course+'07-first-training/reading-training-results#whole-eval-steps')
}
if (molmoPoints) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('还是刚才那张卡吗',book+'models/molmo-grounding#same-card-next-frame')
  expected.set('一个计数档的 120 张',book+'papers/molmo-pixmo#count-split')
  expected.set('为什么要把“先数后指”',book+'papers/molmo-pixmo#why-point-first')
  expected.set('重复点到了哪一张',book+'labs/card-points#inspect-three-points')
  expected.set('空桌面上该怎样给分',book+'labs/card-points#empty-table')
}
if (tulu) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('哪个文件能接着写回执',book+'models/tulu-post-training#which-head-writes')
  expected.set('两个回答要各除一次',book+'papers/tulu-3#two-response-lengths')
  expected.set('在两张表里用了什么列名',book+'papers/tulu-3#two-ifeval-labels')
  expected.set('三份答卷怎样得到四个分数',book+'papers/tulu-3#four-scores')
}
if (smolViews) {
  const book = '/llm-from-zero/zh-cn/'
  expected.set('一幅视图留下 64 还是 81',book+'models/smolvlm#positions-per-view')
  expected.set('哪几帧真的进了模型',book+'models/smolvlm#frames-or-seconds')
  expected.set('左上四格去了哪里',book+'papers/smolvlm#shuffle-by-hand')
  expected.set('以哪一圈为分母',book+'papers/smolvlm#rings-and-denominators')
  expected.set('模型实际收到哪几幅图',book+'labs/smolvlm-views#view-the-input')
  expected.set('输入为什么多了 133 个位置',book+'labs/smolvlm-views#extra-input-positions')
}
if (notices) expected.set('网站来源与许可','/llm-from-zero/zh-cn/resources/#site-credits')
if (pythiaRelease) {
  const book='/llm-from-zero/zh-cn/'
  expected.set('两次实验真的从同一处出发吗',book+'models/pythia#seed-starting-weights')
  expected.set('哪十份报告才是十次训练',book+'papers/pythia#ten-seed-reports')
  expected.set('把十条训练轨迹放回同一道题单',book+'labs/checkpoint-observer#seed-median')
}
if (m4Cache) {
  const book='/llm-from-zero/zh-cn/'
  expected.set('为什么提前两层就知道要读什么',book+'models/minimax-m4#two-layer-selection')
  expected.set('一块历史为什么正好是 4 KiB',book+'models/minimax-m4#one-kv-page')
  expected.set('毫秒各是哪一组',book+'papers/mflashkv#same-load')
  expected.set('延迟门槛一改',book+'papers/mflashkv#latency-gate')
  expected.set('哪一块需要真的读回来',book+'labs/lookahead-kv#cache-walk')
  expected.set('读了多少和等了多久',book+'labs/lookahead-kv#two-clocks')
}
if (teacherGuard) {
  const course='/llm-from-zero/zh-cn/course/10-finetuning/'
  expected.set('师生答得一样',course+'learning-from-a-teacher#same-answer-gradient')
  expected.set('两条旧回答的梯度抵消',course+'checking-retained-abilities#square-before-averaging')
}
if (probeStorage) {
  const book='/llm-from-zero/zh-cn/'
  expected.set('432 字节的权重',book+'resources/memory-ledger#one-update-storage')
  expected.set('第二份考卷为什么要固定',book+'papers/probe-controls#fixed-type-label')
  expected.set('为什么多答对',book+'papers/probe-controls#two-probes')
  expected.set('哪份考卷变难了',book+'papers/probe-controls#two-layers')
  expected.set('查词表能答对多少',book+'papers/probe-controls#seen-word-denominator')
}
if (nemotronWidth) {
  const page='/llm-from-zero/zh-cn/models/nemotron-latent-width#'
  expected.set('选专家时看哪四个数',page+'who-routes')
  expected.set('五个发布版本',page+'five-releases')
  expected.set('一百万个位置要留多少键和值',page+'attention-bytes')
  expected.set('各跟谁学',page+'two-successors')
}
if (historyState) {
  const ds='/llm-from-zero/zh-cn/models/deepseek-shared-history#'
  const qwen='/llm-from-zero/zh-cn/models/qwen-hybrid-state#'
  expected.set('里面哪几个位置能读',ds+'which-positions')
  expected.set('向谁借键值',ds+'two-owners')
  expected.set('890 字节从哪几项加出来',ds+'bytes-per-token')
  expected.set('半句以后从哪一个数续算',qwen+'carry-one-number')
  expected.set('第四层各做什么',qwen+'fourth-slot')
  expected.set('只取四份门参数',qwen+'four-gate-tensors')
}
if (dsaReader) {
  const page = '/llm-from-zero/zh-cn/papers/deepseek-v32#'
  expected.set('第一行的第二个槽去了哪里', page+'first-slot')
  expected.set('索引器怎样学会选位置', page+'train-index')
  expected.set('比值要不要参与求导', page+'ratio-gradient')
  expected.set('工具返回算新一轮吗', page+'tool-turn')
  expected.set('二月赛该抄哪个数', page+'which-contest')
}
if (claudeRepairs) {
  const model = '/llm-from-zero/zh-cn/models/claude-repairs#'
  const paper = '/llm-from-zero/zh-cn/papers/swe-test-scope#'
  expected.set('两份名单相减', model+'pair')
  expected.set('模型手边的工具变过几次', model+'tools')
  expected.set('减去哪个数才有意义', model+'denominator')
  expected.set('系统卡里', model+'hard')
  expected.set('先圈出', paper+'sample')
  expected.set('测试把一种写法当成了要求', paper+'name')
  expected.set('测试多考了几件事', paper+'zero')
  expected.set('模型若恰好知道那个名字呢', paper+'exposure')
  expected.set('程序当时跑完了吗', paper+'resources')
  expected.set('真实题号复算两份提交', '/llm-from-zero/zh-cn/labs/repair-submissions#verified')
}
if (scoringEvidence) {
  const zh = '/llm-from-zero/zh-cn/'
  const unit = zh+'course/10-finetuning/'
  expected.set('导入错误为什么记成十项失败',zh+'labs/repair-submissions#ten-names')
  expected.set('对着原始输出查一行',zh+'labs/repair-submissions#trace-output')
  expected.set('真正计分的那一行',zh+'papers/swe-test-scope#scored-line')
  expected.set('为什么还要读一张远程图片',zh+'models/claude-repairs#remote-image')
  expected.set('为什么少了一次预测',unit+'chat-templates-and-labels#lost-target')
  expected.set('增量还会再加一次吗',unit+'lora-low-rank-updates#reload-once')
  expected.set('双轮对话为什么要从两个位置数起',unit+'small-sft-training#two-replies')
}
if (tokenFields) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('一只独木舟分三次才出现',zh+'course/05-text-language/unicode-and-utf8#canoe-bytes')
  expected.set('换个分词器会读成什么',zh+'models/llama-history#same-id')
  expected.set('引用消息结束标记时会发生什么',zh+'course/10-finetuning/chat-templates-and-labels#message-or-text')
  expected.set('怎样逐笔数读写',zh+'course/12-training-systems/kernel-tiles#write-cuts')
  expected.set('乘数怎么反而溢出了',zh+'course/13-inference-deployment/affine-quantization#small-weights')
}
if (studyControls) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('两段声音一前一后',zh+'models/gpt4-to-omni#hear-time')
  expected.set('只交换两题',zh+'models/gpt5-routing#swap-two')
  expected.set('分到的那一半',zh+'labs/answer-routing#covered-outcomes')
  expected.set('能猜到第 128 步吗',zh+'papers/gpt4-scaling#predict-before-reveal')
  expected.set('亲手留下一次预测',zh+'papers/gpt4-scaling#forecast-download')
}
if (answerUnits) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('八个对勾能摆出多少种成绩单',zh+'papers/o1-learning-to-reason#eight-ticks')
  expected.set('哪两组会改判',zh+'papers/o1-learning-to-reason#tie-order')
  expected.set('每次都答对八成',zh+'models/openai-reasoning#same-margins')
  expected.set('抄下同一串编号',zh+'models/deepseek-r1#copy-the-ids')
  expected.set('四十张错票集中到什么程度',zh+'papers/deepseek-r1#forty-wrong')
  expected.set('为什么能差十八个百分点',zh+'papers/chartqa#one-chart-one-vote')
  expected.set('就一定有五个不同问题吗',zh+'papers/chartqa#identical-rows')
  expected.set('最多会改错几道旧题',zh+'models/claude-vision#changed-answers')
  expected.set('返回了整数',zh+'course/02-computer-python/exceptions-and-debugging#type-or-count')
}
if (viewControls) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('第二帧的两个编号互换',zh+'models/molmo-grounding#same-card-next-frame')
  expected.set('两份各 540 张',zh+'papers/molmo-pixmo#why-point-first')
  expected.set('多报一个点',zh+'labs/card-points#one-more-point')
  expected.set('把切块开关打开',zh+'models/smolvlm#positions-per-view')
  expected.set('两个行列标记各从一项换成九项',zh+'papers/smolvlm#location-spellings')
  expected.set('把同一幅全景送进去三次',zh+'labs/smolvlm-views#same-panorama')
}
if (gradientSteps) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('一边往上走',zh+'labs/microbatch-reduction#one-weight-two-ways')
  expected.set('两把尺各量一次',zh+'labs/microbatch-reduction#two-losses')
  expected.set('梯度乘四',zh+'papers/ultrascale-pipeline#two-adam-steps')
  expected.set('下一步只有三个非空微批',zh+'papers/ultrascale-pipeline#change-the-scale')
  expected.set('第一项梯度变为四倍',zh+'course/04-neural-networks/optimizers-and-learning-rate#first-adam-step')
  expected.set('回答文字还在',zh+'course/10-finetuning/chat-templates-and-labels#cut-before-labels')
  expected.set('日志相同，还能怎样核对',zh+'course/12-training-systems/pipeline-parallel-training#pipeline-direction')
  expected.set('三个目标加一个目标',zh+'course/12-training-systems/data-parallel-training#three-plus-one')
}
if (rankShares) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('四个目标全在一端',zh+'course/12-training-systems/data-parallel-training#half-on-one-side')
  expected.set('同样八个位置',zh+'labs/microbatch-reduction#same-eight-different-split')
  expected.set('梯度在哪一行除以二',zh+'papers/ultrascale-pipeline#bucket-or-log')
  expected.set('两份回执都过关',zh+'models/tulu-post-training#receipt-credit')
  expected.set('只换参数起点',zh+'labs/glm45-reward-gradients#same-reward-new-start')
  expected.set('两段各三帧',zh+'models/minimax-m4#separate-pairs')
  expected.set('给每个词形一票',zh+'papers/probe-controls#word-or-position')
}
if (glmWindows) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('哪一层先察觉',zh+'labs/glm-blank-infilling#leak-by-layer')
  expected.set('词表实际改了多少',zh+'labs/glm130b-gradient-shrink#word-update')
  expected.set('缓存为什么只多两个位置',zh+'labs/chatglm-context-budget#three-outputs')
}
if (glmOutputs) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('按平均数安排八组的预算',zh+'labs/glmv-curriculum-sampling#group-budget')
  expected.set('两次更新走反了',zh+'labs/glm5-async-credit#frozen-ratio')
  expected.set('缺的概率怎样补回',zh+'labs/bebop-rejection#missing-mass')
  expected.set('前一个动作为什么还会变',zh+'labs/sao-credit#observation-row')
  expected.set('还能找回原来的两个人',zh+'labs/mhc-mixing#same-total')
}
if (roomStudy) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('两格都答对一题',zh+'labs/controlled-comparisons#room-switch')
  expected.set('把十一处触顶当作未知',zh+'labs/failure-evidence#room-limits')
  expected.set('七十秒里已经算过哪些时间',zh+'labs/research-records#room-time')
}
if (projectWalk) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('第四步的两个文件为什么不同',zh+'labs/small-lm-project#two-saves')
  expected.set('两道题的交集在哪里',zh+'labs/capability-project#copy-overlap')
  expected.set('四处缺口落在哪些题上',zh+'labs/assistant-research#missing-places')
  expected.set('无依据作答为零',zh+'labs/research-reporting#zero-unsupported')
}
if (adapterReload) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('哪一个输入能揭开重复相加',zh+'labs/research-question#find-repeat')
  expected.set('提前取出的字典为什么跟着变了',zh+'labs/evidence-reading#early-dictionary')
  expected.set('输出怎么多了五',zh+'labs/replication-target#extra-five')
}
if (factualityUnits) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('同名旧模型在哪一批题上重考',zh+'models/gpt6-factuality#which-retest')
  expected.set('紫色柱子换了位置怎么办',zh+'papers/gpt62-system-cards#read-the-legend')
  expected.set('把四条错消息挪到四张卡上',zh+'labs/factuality-units#move-the-errors')
  expected.set('画出了外接框就算定位成功吗',zh+'labs/video-generation#frame-counts')
  expected.set('同答对一百五十二题的是同一批图吗',zh+'labs/unified-multimodal#same-tally')
  expected.set('少引两个字符就能把分母改对吗',zh+'labs/multimodal-evidence-assistant#quote-boundary')
}
if (recordWeights) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('拆开一行会多出一次达标吗',zh+'labs/practice-audit#split-one-record')
  expected.set('两个平均数相等就没漏掉提示吗',zh+'labs/tinystories-audit#hide-a-prompt')
  expected.set('还有两题没审完能给出什么范围',zh+'course/16-multimodal/multimodal-evidence-assistant#review-bounds')
  expected.set('多出的三千多万字节装了什么',zh+'models/tinystories#mask-storage')
}
if (studyRoutes) {
  const zh = '/llm-from-zero/zh-cn/'
  expected.set('共享键值和缩短窗口分别改哪一个乘数',zh+'course/09-modern-architectures/shared-key-values#省了什么-没有省什么')
  expected.set('右图里横坐标为 8 的字',zh+'models/smolvlm#positions-per-view')
  expected.set('光标正好切在一个词中间时',zh+'labs/code-hole#从文件走到模型-再走回来')
  expected.set('把两个候选回答换成两份相似通知',zh+'papers/llm-blender#图-3-放进编码器的是什么')
  expected.set('把同一份回答沿句号切成两行',zh+'models/gpt6-factuality#保持每份六条-能不能摆出那四个数')
  expected.set('状态仍留在旧行',zh+'labs/hybrid-history#仅换请求顺序-为什么输出会变')
}
if (spanMarks) {
  expected.set('蓝桥书店','/llm-from-zero/zh-cn/course/14-evaluation-reliability/scoring-text-and-code#nested-names')
  expected.set('标准答案少了一处 为什么还能得满分','/llm-from-zero/zh-cn/course/14-evaluation-reliability/scoring-text-and-code#nested-names')
  expected.set('标准答案少了一处，为什么还能得满分？','/llm-from-zero/zh-cn/course/14-evaluation-reliability/scoring-text-and-code#nested-names')
}
if (hanTitles) {
  const zh = '/llm-from-zero/zh-cn/course/'
  expected.set('标准答案少了一处为什么还能得满分',zh+'14-evaluation-reliability/scoring-text-and-code#nested-names')
  expected.set('三种学习率哪一种先到 2',zh+'01-understanding-models/choose-learning-route#rate-comparison')
  expected.set('两条实验线回答不同的问题',zh+'01-understanding-models/choose-learning-route#两条实验线-回答不同的问题')
}
const extra=[...expected.keys()]
const hits=[], hash=createHash('sha256')
try {
  for(const q of [...checks,...extra]){
    const results=await current.search(q)
    assert.deepEqual(results,ref.search(q),q)
    hash.update(JSON.stringify([q,results])+'\n')
    if(extra.includes(q)){
      const id=expected.get(q)
      const rank=results.findIndex(r=>r.id===id)+1
      assert.ok(rank>=1&&rank<=16,q+' '+JSON.stringify(results.slice(0,3).map(s=>s.id)))
      hits.push({q,id,rank})
    }
  }
} finally {loader.clear()}
const result={asset,checker:sha(readFileSync(new URL(import.meta.url))),parts:parts.length,terms:full.index.length,
  source:header.sourceSHA256,priorChecks:checks.length,hits,result_sha256:hash.digest('hex'),
  scope:'入口清单与分组取自普通构建。核每组 HTTP 字节、摘要及还原后的全索引。旧查询仅复用输入，在同一构建内对照全量和按需结果，另按 hits 记录所选章节的目标排名。'}
writeFileSync(new URL(outputStem+'-index.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(result.parts,result.terms,result.priorChecks,result.hits)
