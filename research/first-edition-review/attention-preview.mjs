// Local VitePress production subset only. Never publish this folder.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { build } from 'vitepress'
import { planDownloads, redirectDownloads, waitForSitemap } from '../../scripts/stage-pages.mjs'

const [kind, work, revision] = process.argv.slice(2)
const graphPaths = process.argv[5] === '--graph-paths'
const weights = process.argv[5] === '--weights'
const optimizer = process.argv[5] === '--optimizer' || weights
const adapters = process.argv[5] === '--adapters' || optimizer
const roles = process.argv[5] === '--roles' || adapters
const candidates = process.argv[5] === '--candidates' || roles
const boundaries = process.argv[5] === '--boundaries' || candidates
const precision = process.argv[5] === '--precision' || boundaries
const selected = precision ? [
  'zh-cn/course/15-applications/retrieval-answer-evaluation.md',
  'zh-cn/course/15-applications/retrieval-grounded-answers.md'
] : graphPaths ? [
  'zh-cn/labs/graph-paths.md',
  'zh-cn/labs/index.md',
  'zh-cn/course/15-applications/fusion-and-reranking.md',
  'zh-cn/course/15-applications/retrieval-grounded-answers.md',
  'zh-cn/resources/index.md'
] : [
  "zh-cn/papers/attention-all-you-need.md",
  "zh-cn/course/06-transformer/multi-head.md",
  "zh-cn/course/06-transformer/decoder-block.md",
  "zh-cn/papers/index.md",
  "zh-cn/models/gpt-early.md"
]
if (boundaries) selected.push('zh-cn/course/10-finetuning/chat-templates-and-labels.md')
if (candidates) selected.push('zh-cn/course/15-applications/retrieval-vectors.md')
if (roles) selected.push('zh-cn/models/chatglm-glm4.md')
if (adapters) selected.push('zh-cn/models/hunyuan-a13b.md')
if (optimizer) selected.push('zh-cn/course/10-finetuning/lora-low-rank-updates.md')
if (weights) selected.push('zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md')
if (process.argv[5] === '--decimals') selected.push(
  'zh-cn/papers/gpt62-system-cards.md',
  'zh-cn/models/deepseek-r1.md',
  'zh-cn/labs/practice-audit.md'
)
const root = resolve('docs'), outDir = resolve(work, kind)
const assets = precision ? ['favicon.svg'] : graphPaths ? [
  'favicon.svg','labs/graph-paths/graph-paths.zip','labs/archive-checksums.txt',
  'notices/experiment-packages.txt','notices/BOOK-LICENSE.txt','notices/THIRD_PARTY_NOTICES.txt'
] : ['favicon.svg', 'labs/transformer-basics/transformer-basics.zip']
const git = (...args) => execFileSync('git', args, {encoding:'utf8'}).trim()
const hash = path => createHash('sha256').update(readFileSync(path)).digest('hex')
assert.ok(['normal', 'pages'].includes(kind))
assert.match(revision, /^[0-9a-f]{40}$/)
assert.ok(!existsSync(outDir))
assert.equal(git('diff','--name-only',revision,'--','docs','scripts','package.json','package-lock.json'),'')
if (graphPaths || precision) {
  const inputs = ['docs','scripts',precision ? 'labs/92-rag-evaluation' : 'labs/202-graph-paths']
  if (candidates) inputs.push('labs/89-retrieval-vectors','tests/candidate-batch.test.mjs')
  if (roles) inputs.push('research/manifests/self-chatglm-20261214.json','tests/glm-role.test.mjs')
  if (adapters) inputs.push('research/manifests/self-hunyuan-a13b-20261214.json','tests/expert-adapter.test.mjs')
  if (weights) inputs.push('tests/task-weights.test.mjs')
  if (optimizer) inputs.push('research/first-edition-review/optimizer-objects.py','tests/optimizer-objects.test.mjs',
    'research/reading/self-internlm-20261214-optimizer.py','research/manifests/self-internlm-20261214.json')
  assert.equal(git('diff','--name-only',revision,'--',...inputs),'')
  assert.equal(git('ls-files','--others','--exclude-standard','--',...inputs),'')
}
const spec = JSON.parse(readFileSync('scripts/pages-downloads.json'))
const { moves, excluded } = planDownloads('first-edition-rehearsal', spec)
const omitted = new Set(), referred = new Set()
await build(root, {
  outDir, copyPublicDir:false,
  onAfterConfigResolve(cfg) {
    assert.equal(cfg.site.base, '/llm-from-zero/')
    assert.equal(cfg.pages.length, graphPaths || precision ? 557 : 556)
    for (const p of cfg.pages) if (!selected.includes(p)) omitted.add(p)
    cfg.pages = cfg.pages.filter(p => selected.includes(p))
    assert.deepEqual([...cfg.pages].sort(), [...selected].sort())
    cfg.ignoreDeadLinks = [(url, file) => {
      const target = decodeURIComponent(url)
      const path = resolve(target.startsWith('/') ? root : dirname(file), target.replace(/^\//, ''))+'.md'
      const local = relative(root, path).split(sep).join('/')
      if (!omitted.has(local) || !existsSync(path)) return false
      referred.add(local)
      return true
    }]
    if (kind === 'pages') {
      const setup = cfg.markdown.config
      cfg.markdown.config = async md => { await setup(md); redirectDownloads(md, moves) }
    }
  }
})
await waitForSitemap(join(outDir, 'sitemap.xml'))
for (const file of assets) {
  assert.ok(!excluded.has(file))
  const source = 'docs/public/' + file, dest = join(outDir,file)
  assert.equal(git('rev-parse',revision+':'+source),git('hash-object',source))
  mkdirSync(dirname(dest),{recursive:true})
  copyFileSync(source,dest)
  assert.equal(hash(dest),hash(source))
}
const outputs = [...selected.map(p=>p.replace(/\.md$/,'.html')), ...assets]
const hashes = Object.fromEntries(outputs.map(path=>[path,hash(join(outDir,path))]))
const report = {kind,revision,driver:hash(new URL(import.meta.url)),hashes,
  referred:[...referred].sort(),completeSite:false,deployable:false,uploaded:false}
writeFileSync(join(work,kind+'.json'),JSON.stringify(report,null,2)+'\n')
console.log(kind,selected.length,'articles rendered,',referred.size,'other Markdown targets checked for existence')
