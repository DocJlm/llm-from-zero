import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { collectPages } from '../docs/.vitepress/content.mjs'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path = 'research/reading/multimodal-dit-course-candidate.md'
const out = 'research/dit-section8-static-v1.json'
const parent = '643167c684147441d16c99f4f5b0a43b57e98c6e'
assert.ok(!fs.existsSync(out))
const bytes = fs.readFileSync(path), { data, content } = matter(bytes.toString('utf8'))
const before = execFileSync('git', ['show', `${parent}:${path}`]).toString('utf8')
const anchor = '## 1. 同一份带噪潜数组'
assert.equal(content.slice(content.indexOf(anchor)).split('\n## 8.')[0], before.slice(before.indexOf(anchor)))
assert.equal(data.id, 'course-diffusion-transformer'); assert.equal(data.order, 1614)
const warnings = [], oldWarn = console.warn
console.warn = (...args) => warnings.push(args.join(' '))
const md = new MarkdownIt({ html: true }).use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
const html = md.render(content), tokens = md.parse(content, {})
const formulas = [...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for (const m of formulas) KaTeX.renderToString(m[1] ?? m[2], { throwOnError: true, strict: 'error', trust: false, displayMode: m[1] !== undefined })
console.warn = oldWarn
assert.deepEqual(warnings, [])
assert.equal((html.match(/class="katex"/g) || []).length, formulas.length)
const heading = n => tokens.filter(t => t.type === 'heading_open' && t.tag === `h${n}`).length
assert.equal(heading(1), 1); assert.equal(heading(2), 9); assert.equal(heading(3), 116)
const headings = [...content.matchAll(/^### (\d+)\.(\d+) /gm)]
for (const [section, count] of [[1,12],[2,13],[3,12],[4,12],[5,14],[6,16],[7,13],[8,18]]) {
  assert.deepEqual(headings.filter(x => Number(x[1]) === section).map(x => Number(x[2])), Array.from({ length: count }, (_, i) => i + 1))
}
assert.deepEqual([...content.matchAll(/^### 练习(\d)：/gm)].map(x => +x[1]), [1,2,3,4,5,6])
assert.equal((content.match(/<details>/g) || []).length, 6)
assert.equal((content.match(/<\/details>/g) || []).length, 6)
assert.equal((content.match(/<summary>展开完整解答<\/summary>/g) || []).length, 6)
const pages = collectPages(), ids = new Set(pages.map(p => p.id))
assert.equal(pages.length, 245); assert.ok(!ids.has(data.id))
for (const p of data.prerequisites) { assert.ok(ids.has(p.id)); assert.ok(fs.existsSync('docs' + p.link + '.md')) }
for (const id of data.related) assert.ok(ids.has(id), id)
const local = [...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m => m[1])
for (const link of local) assert.ok(fs.existsSync('docs' + link + '.md'))
assert.equal(data.sources.length, 24); assert.ok(fs.existsSync(data.code))
const report = {
  scope: '1614 eight authored sections and six worked answers; interactions, whole-chapter reread and formal site acceptance pending',
  parent, candidate: { path, bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') },
  sections1_7_body_preserved: true, completed_sections: 8, subsections: 110, worked_exercises: 6,
  math: formulas.length, display_math: formulas.filter(m => m[1] !== undefined).length,
  tables: tokens.filter(t => t.type === 'table_open').length, sources: data.sources.length,
  local_links: local, warnings, formal_page_absent: true, site_content_pages: 238, site_navigation_pages: 7,
  new_upstream_reading: false, browser_or_full_site_build: false
}
fs.writeFileSync(out, JSON.stringify(report, null, 2) + '\n')
console.log(JSON.stringify(report))
