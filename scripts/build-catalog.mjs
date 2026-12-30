import { readFileSync, writeFileSync, mkdirSync, statSync } from 'node:fs'
import { resolve, relative } from 'node:path'
import { writeZipChecksums } from './build-zip-checksums.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { readerSources, sourceURL } from '../docs/.vitepress/theme/utils/reader-sources.mjs'
import { extraPaperLinks } from '../docs/.vitepress/theme/utils/paper-links.mjs'

const pages = collectPages()
const ids = new Set()
const byId = new Map(pages.map(page => [page.id, page]))
const labsRoot = resolve('labs')
const requiredText = {
  model: ['family'],
  paper: ['originalTitle', 'originalUrl'],
  lab: ['hardware', 'code']
}
for (const page of pages) {
  if (!page.id) throw new Error(`Missing stable id: ${page.slug}`)
  if (ids.has(page.id)) throw new Error(`Duplicate id: ${page.id}`)
  ids.add(page.id)
  if (page.kind !== 'navigation') readerSources(page.sources, page.id)
  for (const field of requiredText[page.kind] || []) {
    if (typeof page[field] !== 'string' || !page[field].trim()) {
      throw new Error(`Missing ${field} in ${page.id}`)
    }
  }
  if (page.kind === 'model' && (!Array.isArray(page.versions) || !page.versions.length)) {
    throw new Error(`Missing versions in ${page.id}`)
  }
  if (page.kind === 'paper' && !sourceURL(page.originalUrl)) throw new Error('Invalid originalUrl in ' + page.id)
  if (page.kind === 'paper') extraPaperLinks(page)
  if (page.code !== undefined) {
    if (typeof page.code !== 'string' || !page.code.startsWith('labs/')) throw new Error(`Invalid code path in ${page.id}`)
    const target = resolve(page.code)
    const local = relative(labsRoot, target)
    if (!local || local.startsWith('..') || resolve(labsRoot, local) !== target) throw new Error(`Code path outside labs in ${page.id}`)
    const kind = statSync(target).isDirectory() ? 'tree' : 'blob'
    page.codeLink = `https://github.com/DocJlm/llm-from-zero/${kind}/main/${page.code.split('/').map(encodeURIComponent).join('/')}`
  }
}
for (const page of pages) {
  for (const prerequisite of page.prerequisites || []) {
    if (prerequisite.id && !ids.has(prerequisite.id)) throw new Error(`Unknown prerequisite ${prerequisite.id} in ${page.id}`)
    if (prerequisite.id) {
      const resolved = new URL(prerequisite.link, `https://course.invalid${page.link}`).pathname.replace(/\/$/, '')
      const expected = byId.get(prerequisite.id).link.replace(/\/$/, '')
      if (resolved !== expected) throw new Error(`Prerequisite link disagrees with id ${prerequisite.id} in ${page.id}`)
    }
  }
  for (const id of page.related || []) if (!ids.has(id)) throw new Error(`Unknown related page ${id} in ${page.id}`)
}
const visited = new Set()
function visit(id, stack = []) {
  if (stack.includes(id)) throw new Error(`Circular prerequisites: ${[...stack, id].join(' -> ')}`)
  if (visited.has(id)) return
  for (const prerequisite of byId.get(id).prerequisites || []) if (prerequisite.id) visit(prerequisite.id, [...stack, id])
  visited.add(id)
}
for (const id of ids) visit(id)
const target = 'docs/.vitepress/theme/data/catalog.json'
const expected = JSON.stringify(pages, null, 2) + '\n'
const options = process.argv.slice(2)
if (options.length === 1 && options[0] === '--check-sparse') {
  if (readFileSync(target, 'utf8') !== expected) throw new Error('课程目录已有变化，校对模式不会修改文件')
  const { verifySparseDownloads } = await import('./check-sparse-downloads.mjs')
  const stats = await verifySparseDownloads(process.cwd())
  console.log('Read-only ZIP check:', JSON.stringify(stats))
} else {
  if (options.length) throw new Error('可用参数为 --check-sparse，省略参数执行常规生成')
  mkdirSync('docs/.vitepress/theme/data', { recursive: true })
  // Building a site still requires the actual downloads, including all release attachments.
  await writeZipChecksums()
  writeFileSync(target, expected)
}
console.log(`Catalog: ${pages.filter(page => page.kind !== 'navigation').length} articles, ${pages.filter(page => page.kind === 'navigation').length} navigation pages; ids, related pages and prerequisite graph checked.`)
