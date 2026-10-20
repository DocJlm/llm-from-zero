import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { createHash } from 'node:crypto'
import MarkdownIt from 'markdown-it'
import matter from 'gray-matter'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const root = process.cwd()
const files = [
  'labs/123-assistant-research/RESOURCE-GUIDE-V1.md',
  'labs/123-assistant-research/RESEARCH-REPORT-V1.md',
  'research/assistant-research-resource-intake-v1/candidate-first-draft.md'
]
const output = resolve('research/assistant-research-resource-draft-static-v1')
if (existsSync(output)) throw Error('output exists')
mkdirSync(output)
const md = new MarkdownIt({ html: true }).use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
const pages = collectPages()
const byId = new Map(pages.map(p => [p.id, p]))
const reports = []
for (const file of files) {
  const raw = readFileSync(file)
  const parsed = matter(raw.toString('utf8'))
  const html = md.render(parsed.content)
  if (html.includes('katex-error') || html.includes('math-render-error')) throw Error('math error')
  const tokens = md.parse(parsed.content, {})
  const links = []
  const visit = items => { for (const t of items) { if (t.type === 'link_open') links.push(t.attrGet('href')); if (t.children) visit(t.children) } }
  visit(tokens)
  for (const link of links) {
    if (/^https?:|^#/.test(link)) continue
    const target = link.startsWith('/zh-cn/') ? resolve('docs', link.slice(1) + '.md') : resolve(dirname(file), link.split('#')[0])
    if (!existsSync(target)) throw Error('missing local link: ' + link)
  }
  if (parsed.data.id) {
    if (byId.has(parsed.data.id)) throw Error('draft already formal')
    for (const p of parsed.data.prerequisites) if (byId.get(p.id)?.link !== p.link) throw Error('prerequisite mismatch')
    for (const id of parsed.data.related) if (!byId.has(id)) throw Error('related missing')
    if (!existsSync(parsed.data.code)) throw Error('code path missing')
    if ((parsed.content.match(/^## [1-8] /gm) || []).length !== 8 || (parsed.content.match(/<details>/g) || []).length !== 6
        || (parsed.content.match(/<\/details>/g) || []).length !== 6) throw Error('chapter/answer structure')
  }
  const name = file.split('/').at(-1).replace('.md', '.html')
  writeFileSync(resolve(output, name), html)
  reports.push({ file, bytes: raw.length, sha256: createHash('sha256').update(raw).digest('hex'), links: links.length,
                 math_render_count: (html.match(/class="katex"/g) || []).length, markdown_rendered: true })
}
if (reports[0].math_render_count < 3 || reports[2].math_render_count < 1) throw Error('math missing from rendering')
const result = { passed: true, reports, chapter_sections: 8, complete_answers: 6,
  formal_catalog_pages: pages.length, browser_visual_check: false, production_build: false,
  scope: 'site Markdown/KaTeX engine and local links/frontmatter references; not formal page/browser acceptance' }
writeFileSync(resolve(output, 'report.json'), JSON.stringify(result, null, 2) + '\n')
writeFileSync(resolve(output, 'check-assistant-resource-draft-v1.mjs'), readFileSync(import.meta.filename))
console.log(JSON.stringify(result))
