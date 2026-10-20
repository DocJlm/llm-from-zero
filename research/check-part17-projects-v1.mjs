import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { createHash } from 'node:crypto'
import MarkdownIt from 'markdown-it'
import matter from 'gray-matter'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const course = 'docs/zh-cn/course/17-independent-research/'
const pairs = [
  ['small-language-model-project', 'small-lm-project'],
  ['capability-improvement-project', 'capability-project'],
  ['assistant-research-project', 'assistant-research'],
  ['writing-research-reports', 'research-reporting']
]
const files = pairs.flatMap(([a, b]) => [course + a + '.md', 'docs/zh-cn/labs/' + b + '.md'])
const output = resolve('research/part17-projects-review-v1/static-v1')
if (existsSync(output)) throw Error('refusing to overwrite previous validation')
mkdirSync(output)
const md = new MarkdownIt({ html: true }).use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
const pages = collectPages()
const byId = new Map(pages.filter(p => p.id).map(p => [p.id, p]))
const reports = []
try {
  for (const file of files) {
    const raw = readFileSync(file)
    const { data, content } = matter(raw.toString('utf8'))
    if (byId.get(data.id)?.slug + '.md' !== file.slice('docs/zh-cn/'.length)) throw Error('catalog identity ' + file)
    for (const p of data.prerequisites ?? []) {
      if (byId.get(p.id)?.link !== p.link) throw Error('prerequisite mismatch ' + p.id)
    }
    for (const id of data.related ?? []) if (!byId.has(id)) throw Error('missing related ' + id)
    if (!data.code || !existsSync(data.code)) throw Error('missing code path ' + file)
    const html = md.render(content)
    if (html.includes('katex-error') || html.includes('math-render-error')) throw Error('math error ' + file)
    const tokens = md.parse(content, {})
    const links = []
    const visit = ts => { for (const t of ts) { if (t.type === 'link_open') links.push(t.attrGet('href')); if (t.children) visit(t.children) } }
    visit(tokens)
    const local = []
    for (const link of links) {
      if (/^(?:https?:|mailto:|#)/.test(link)) continue
      const path = decodeURIComponent(link.split(/[?#]/)[0])
      let candidates
      if (path.startsWith('/zh-cn/')) candidates = [resolve('docs', path.slice(1) + '.md'), resolve('docs', path.slice(1), 'index.md')]
      else if (path.startsWith('/')) candidates = [resolve('docs/public', path.slice(1))]
      else candidates = [resolve(dirname(file), path)]
      const target = candidates.find(existsSync)
      if (!target) throw Error('missing local link ' + link + ' in ' + file)
      local.push({ href: link, target: target.slice(process.cwd().length + 1).replaceAll('\\', '/') })
    }
    const sections = (content.match(/^## \d+ /gm) || []).length
    const answers = (content.match(/<details>/g) || []).length
    const ends = (content.match(/<\/details>/g) || []).length
    if (data.kind === 'course' ? (sections !== 8 || answers !== 6 || ends !== 6) : sections !== 7) throw Error('section/answer structure ' + file)
    if (file.endsWith('reading-research-evidence.md') || file.endsWith('/evidence-reading.md')) {
      if (!html.includes('GPT-3 175B') || !html.includes('MNLI-m')) throw Error('clarification missing from Markdown output')
    }
    writeFileSync(resolve(output, data.id + '.html'), html)
    reports.push({ file, bytes: raw.length, sha256: createHash('sha256').update(raw).digest('hex'), sections, answers,
      math_render_count: (html.match(/class="katex"/g) || []).length, links: links.length, local_targets: local,
      frontmatter_catalog_prerequisites_related_code_passed: true })
  }
  const result = { passed: true, reports, catalog_pages: pages.length,
    math_render_count: reports.reduce((s, p) => s + p.math_render_count, 0),
    local_link_count: reports.reduce((s, p) => s + p.local_targets.length, 0),
    scope: '4 fully read course pages plus 4 linked lab pages; only Lab121 lab page manually read this review; site Markdown/KaTeX engine, target paths and frontmatter relationships; not anchor navigation, live interactions or visual acceptance',
    production_build: false, browser: false, old_model_runs_repeated: false }
  writeFileSync(resolve(output, 'report.json'), JSON.stringify(result, null, 2) + '\n')
  console.log(JSON.stringify({ passed: true, pages: reports.length, math: result.math_render_count, local_links: result.local_link_count, catalog: pages.length }))
} catch (error) {
  writeFileSync(resolve(output, 'failure.json'), JSON.stringify({ error: error.stack, completed: reports }, null, 2) + '\n')
  throw error
} finally {
  writeFileSync(resolve(output, 'check-part17-projects-v1.mjs'), readFileSync(import.meta.filename))
}
