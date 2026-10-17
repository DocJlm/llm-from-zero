import fs from 'node:fs'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex as plugin } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const file = 'research/reading/multimodal-video-experiments-candidate-v1.md'
const bytes = fs.readFileSync(file), content = bytes.toString('utf8')
const warnings = [], warn = console.warn
console.warn = (...args) => warnings.push(args.join(' '))
const md = new MarkdownIt({ html: true }).use(plugin, { throwOnError: true, trust: false, transformer: checkMathOutput })
const html = md.render(content), tokens = md.parse(content, {})
const noCode = content.replace(/^~~~[^\r\n]*\r?\n[\s\S]*?^~~~[ \t]*\r?$/gm, '')
const formulas = [...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for (const m of formulas) KaTeX.renderToString(m[1] ?? m[2], { throwOnError: true, strict: 'error', trust: false, displayMode: m[1] !== undefined })
console.warn = warn
assert.equal(warnings.length, 0)
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length)
const headings = level => tokens.filter(t => t.type === 'heading_open' && t.tag === `h${level}`).length
assert.equal(headings(1), 1)
assert.equal(headings(2), 2)
assert.equal(headings(3), 18)
for (let i = 1; i <= 12; i++) assert.ok(content.includes(`### 8.${i} `))
for (let i = 1; i <= 6; i++) assert.ok(content.includes(`### 练习${i}：`))
assert.equal((html.match(/<details>/g) ?? []).length, 6)
assert.equal((html.match(/<\/details>/g) ?? []).length, 6)
assert.equal((html.match(/<summary>展开完整解答<\/summary>/g) ?? []).length, 6)
const urls = [...content.matchAll(/\]\((https:\/\/[^)]+)\)/g)].map(m => m[1])
assert.equal(urls.length, 4)
const pages = collectPages()
assert.equal(pages.length, 242)
assert.ok(!pages.some(p => p.id === 'course-video-time-evidence'))
const report = {
  scope: 'Separate section8.1-8.12 and six complete exercise answers; strict static math/Markdown only, not browser/model/fullchapter acceptance',
  candidate: { path: file, bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') },
  main_subsections: 12, exercise_answers: 6, math: formulas.length,
  display_math: formulas.filter(m => m[1] !== undefined).length,
  tables: tokens.filter(t => t.type === 'table_open').length,
  fenced_code_blocks: tokens.filter(t => t.type === 'fence').length,
  source_urls: urls, warnings, formal_page_absent: true,
  site_content_pages: pages.filter(p => p.kind !== 'navigation').length,
  site_navigation_pages: pages.filter(p => p.kind === 'navigation').length,
}
const out = process.argv[2] ?? 'research/video-experiments-static-v1.json'
assert.match(out, /^research\/video-experiments-static-v\d+\.json$/)
fs.writeFileSync(out, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' })
console.log(JSON.stringify(report, null, 2))
