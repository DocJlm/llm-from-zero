import { readdirSync, readFileSync, existsSync } from 'node:fs'
import { resolve, relative } from 'node:path'
import matter from 'gray-matter'

export const sections = [
  ['course', '系统课程'], ['models', '模型专题'], ['papers', '论文带读'],
  ['labs', '实验手册'], ['resources', '资源对照'], ['glossary', '术语与速查']
]

export function collectPages() {
  const root = resolve('docs/zh-cn')
  if (!existsSync(root)) return []
  const files = []
  const walk = dir => {
    for (const item of readdirSync(dir, { withFileTypes: true })) {
      const path = resolve(dir, item.name)
      if (item.isDirectory()) walk(path)
      else if (item.name.endsWith('.md')) files.push(path)
    }
  }
  walk(root)
  return files.map(path => {
    const { data } = matter(readFileSync(path, 'utf8'))
    const slug = relative(root, path).replaceAll('\\', '/').replace(/\.md$/, '')
    return { ...data, slug, link: `/zh-cn/${slug === 'index' ? '' : slug.replace(/\/index$/, '/')}` }
  }).filter(page => page.title).sort((a, b) => (a.order ?? 999) - (b.order ?? 999) || a.title.localeCompare(b.title, 'zh-CN'))
}

export function buildSidebar() {
  const pages = collectPages()
  return sections.map(([section, title]) => {
    const children = pages.filter(page => page.slug.startsWith(`${section}/`) && !page.slug.endsWith('/index'))
    const groups = new Map()
    for (const page of children) {
      const key = page.part || title
      if (!groups.has(key)) groups.set(key, [])
      groups.get(key).push({ text: page.navTitle || page.title, link: page.link })
    }
    const landing = pages.find(page => page.slug === `${section}/index`)
    return { text: title, ...(landing ? { link: landing.link } : {}), collapsed: section !== 'course', items: [...groups].map(([text, items]) => ({ text, collapsed: true, items })) }
  }).filter(section => section.items.length)
}
