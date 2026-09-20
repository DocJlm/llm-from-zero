import { writeFileSync, mkdirSync } from 'node:fs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const pages = collectPages()
const ids = new Set()
const byId = new Map(pages.map(page => [page.id, page]))
for (const page of pages) {
  if (!page.id) throw new Error(`Missing stable id: ${page.slug}`)
  if (ids.has(page.id)) throw new Error(`Duplicate id: ${page.id}`)
  ids.add(page.id)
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
mkdirSync('docs/.vitepress/theme/data', { recursive: true })
writeFileSync('docs/.vitepress/theme/data/catalog.json', JSON.stringify(pages, null, 2) + '\n')
console.log(`Catalog: ${pages.filter(page => page.kind !== 'navigation').length} articles, ${pages.filter(page => page.kind === 'navigation').length} navigation pages; ids, related pages and prerequisite graph checked.`)
