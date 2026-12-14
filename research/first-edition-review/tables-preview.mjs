// Local VitePress production subset only. Never publish this folder.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { build } from 'vitepress'
import { planDownloads, redirectDownloads, waitForSitemap } from '../../scripts/stage-pages.mjs'

const [kind, work, revision] = process.argv.slice(2)
const selected=["zh-cn/course/05-text-language/embedding.md","zh-cn/course/08-data-pretraining/training-stability.md","zh-cn/course/10-finetuning/lora-low-rank-updates.md"]
const root = resolve('docs'), outDir = resolve(work, kind)
const assets = ['favicon.svg', 'images/training/stability-updates.svg']
const git = (...args) => execFileSync('git', args, {encoding:'utf8'}).trim()
const hash = path => createHash('sha256').update(readFileSync(path)).digest('hex')
assert.ok(['normal', 'pages'].includes(kind))
assert.match(revision, /^[0-9a-f]{40}$/)
assert.ok(!existsSync(outDir))
assert.equal(git('diff','--name-only',revision,'--','docs','scripts','package.json','package-lock.json'),'')
const inputs = ['docs','scripts','tests/tied-tables.test.mjs','research/first-edition-review/tied-tables.py']
assert.equal(git('diff','--name-only',revision,'--',...inputs),'')
assert.equal(git('ls-files','--others','--exclude-standard','--',...inputs),'')
const spec = JSON.parse(readFileSync('scripts/pages-downloads.json'))
const { moves, excluded } = planDownloads('first-edition-rehearsal', spec)
const omitted = new Set(), referred = new Set()
await build(root, {
  outDir, copyPublicDir:false,
  onAfterConfigResolve(cfg) {
    assert.equal(cfg.site.base, '/llm-from-zero/')
    assert.equal(cfg.pages.length, 557)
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
