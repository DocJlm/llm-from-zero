import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path = 'research/reading/multimodal-video-generation-course-candidate.md'
const output = process.argv[2] ?? 'research/video-generation-candidate-static-v1.json'
assert.ok(!fs.existsSync(output), 'Preserve previous check result')
const raw = fs.readFileSync(path)
const report = {
  scope: 'candidate sections1-2 only; no production integration or browser claim',
  candidate: { path, bytes: raw.length, sha256: crypto.createHash('sha256').update(raw).digest('hex') },
}
try {
  const { data, content } = matter(raw.toString('utf8'))
  assert.equal(data.id, 'course-video-generation')
  assert.equal(data.order, 1616)
  assert.ok(content.includes('当前仅完成第1—2节候选'))
  assert.ok(!fs.existsSync('docs/zh-cn/course/16-multimodal/video-generation.md'))
  const warnings = [], oldWarn = console.warn
  let html, tokens, formulas
  try {
    console.warn = (...args) => warnings.push(args.join(' '))
    const md = new MarkdownIt({ html: true }).use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
    html = md.render(content)
    tokens = md.parse(content, {})
    formulas = [...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for (const match of formulas) KaTeX.renderToString(match[1] ?? match[2], {
      displayMode: match[1] !== undefined, throwOnError: true, strict: 'error', trust: false,
    })
  } finally { console.warn = oldWarn }
  assert.deepEqual(warnings, [])
  assert.equal((html.match(/class="katex"/g) || []).length, formulas.length)
  const headings = level => tokens.filter(t => t.type === 'heading_open' && t.tag === `h${level}`).length
  assert.equal(headings(1), 1)
  assert.equal(headings(2), 2)
  assert.equal(headings(3), 18)
  const numbers = [...content.matchAll(/^### ([12]\.\d+) /gm)].map(m => m[1])
  assert.deepEqual(numbers, [1, 2].flatMap(i => Array.from({ length: 9 }, (_, j) => `${i}.${j + 1}`)))
  const catalog = JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json'))
  const ids = new Set(catalog.map(p => p.id))
  assert.ok(!ids.has(data.id))
  for (const prerequisite of data.prerequisites) {
    assert.ok(ids.has(prerequisite.id))
    assert.ok(fs.existsSync('docs' + prerequisite.link + '.md'))
  }
  for (const id of data.related) assert.ok(ids.has(id))
  const links = [...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m => m[1])
  for (const link of links) assert.ok(fs.existsSync('docs' + link + '.md'))
  assert.ok(fs.existsSync(data.code))
  assert.equal(data.sources.length, 1)
  Object.assign(report, {
    passed: true, sections: 2, subsections: 18, math: formulas.length,
    display_math: formulas.filter(m => m[1] !== undefined).length,
    tables: tokens.filter(t => t.type === 'table_open').length, warnings, local_links: links,
    site_content_pages: catalog.filter(p => p.kind !== 'navigation').length,
    site_navigation_pages: catalog.filter(p => p.kind === 'navigation').length,
    formal_page_present: false, build_run: false, browser_run: false,
  })
} catch (error) {
  report.passed = false
  report.error = String(error.stack)
  process.exitCode = 1
}
fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' })
console.log(JSON.stringify(report))
