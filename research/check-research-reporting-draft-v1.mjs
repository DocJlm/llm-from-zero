import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { resolve, dirname, basename } from 'node:path'
import { createHash } from 'node:crypto'
import MarkdownIt from 'markdown-it'
import matter from 'gray-matter'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const files = [
  'research/research-reporting-intake-v1/candidate-first-draft.md',
  'labs/124-research-reporting/README.md',
  'labs/124-research-reporting/REPORT-EXAMPLE-V1.md',
  'labs/124-research-reporting/DOCUMENTATION-EXAMPLES-V1.md',
  'labs/124-research-reporting/AUTHOR-REVIEW-V1.md'
]
const output = resolve('research/research-reporting-draft-static-v1')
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
  const links = []
  const visit = items => { for (const t of items) { if (t.type === 'link_open') links.push(t.attrGet('href')); if (t.children) visit(t.children) } }
  visit(md.parse(parsed.content, {}))
  for (const link of links) {
    if (/^https?:|^#/.test(link)) continue
    const target = link.startsWith('/zh-cn/') ? resolve('docs', link.split('#')[0].slice(1) + '.md') : resolve(dirname(file), link.split('#')[0])
    if (!existsSync(target)) throw Error('missing link: ' + file + ' -> ' + link)
  }
  if (parsed.data.id) {
    if (byId.has(parsed.data.id)) throw Error('draft already formal')
    for (const p of parsed.data.prerequisites) if (byId.get(p.id)?.link !== p.link) throw Error('prerequisite mismatch')
    for (const id of parsed.data.related) if (!byId.has(id)) throw Error('related missing: ' + id)
    if (!existsSync(parsed.data.code)) throw Error('code missing')
    if ((parsed.content.match(/^## [1-8] /gm) || []).length !== 8 || (parsed.content.match(/<details>/g) || []).length !== 6
        || (parsed.content.match(/<\/details>/g) || []).length !== 6) throw Error('section/answer count')
  }
  writeFileSync(resolve(output, basename(file).replace('.md', '.html')), html)
  reports.push({file, bytes: raw.length, sha256: createHash('sha256').update(raw).digest('hex'), links: links.length,
                math_render_count: (html.match(/class="katex"/g) || []).length})
}
if (reports[0].math_render_count < 3) throw Error('chapter math absent')
const result = {passed: true, reports, chapter_sections: 8, full_answers: 6, formal_catalog_pages: pages.length,
  browser_visual_check: false, production_build: false, scope: 'new draft Markdown/KaTeX and referenced local targets; no old frozen report link rewriting or formal acceptance'}
writeFileSync(resolve(output, 'report.json'), JSON.stringify(result, null, 2)+'\n')
writeFileSync(resolve(output, basename(import.meta.filename)), readFileSync(import.meta.filename))
console.log(JSON.stringify(result))
