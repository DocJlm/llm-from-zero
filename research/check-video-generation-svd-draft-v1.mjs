import fs from 'node:fs'
import crypto from 'node:crypto'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'

const path = 'research/reading/multimodal-video-generation-course-candidate.md'
const output = 'research/video-generation-svd-draft-static-v1.json'
const parent = 'c7b133a49e3d2940602c0dc7878426be36cd5ecc'
assert.ok(!fs.existsSync(output))
const identity = p => { const b = fs.readFileSync(p); return { path: p, bytes: b.length, sha256: crypto.createHash('sha256').update(b).digest('hex') } }
const report = { scope: 'sections1-2 plus partial3.1-3.10; no complete section3/formal page claim', parent, candidate: identity(path) }
try {
  const { data, content } = matter(fs.readFileSync(path, 'utf8'))
  const previous = matter(execFileSync('git', ['show', `${parent}:${path}`]).toString('utf8')).content
  const oldBody = previous.slice(previous.indexOf('# 怎样让生成'))
  const body = content.slice(content.indexOf('# 怎样让生成'))
  assert.equal(body.slice(0, oldBody.length), oldBody)
  assert.ok(content.includes('第3节前半3.1—3.10'))
  assert.equal(data.order, 1616)
  const warnings = [], oldWarn = console.warn
  let html, tokens, formulas
  try {
    console.warn = (...a) => warnings.push(a.join(' '))
    const md = new MarkdownIt({ html: true }).use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
    html = md.render(content); tokens = md.parse(content, {})
    formulas = [...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
    for (const m of formulas) KaTeX.renderToString(m[1] ?? m[2], { displayMode: m[1] !== undefined, throwOnError: true, strict: 'error', trust: false })
  } finally { console.warn = oldWarn }
  assert.deepEqual(warnings, [])
  assert.equal((html.match(/class="katex"/g) || []).length, formulas.length)
  const count = n => tokens.filter(t => t.type === 'heading_open' && t.tag === `h${n}`).length
  assert.equal(count(1), 1); assert.equal(count(2), 3); assert.equal(count(3), 28)
  assert.deepEqual([...content.matchAll(/^### ([123]\.\d+) /gm)].map(m => m[1]),
    [1,2,3].flatMap(i => Array.from({length: i === 3 ? 10 : 9}, (_, j) => `${i}.${j+1}`)))
  assert.equal(data.sources.length, 7)
  const catalog = JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json'))
  const ids = new Set(catalog.map(p => p.id))
  assert.ok(!ids.has(data.id) && !fs.existsSync('docs/zh-cn/course/16-multimodal/video-generation.md'))
  for (const p of data.prerequisites) { assert.ok(ids.has(p.id)); assert.ok(fs.existsSync('docs'+p.link+'.md')) }
  for (const id of data.related) assert.ok(ids.has(id))
  const links = [...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m => m[1])
  for (const link of links) assert.ok(fs.existsSync('docs'+link+'.md'))
  assert.ok(fs.existsSync(data.code))
  Object.assign(report, { passed: true, complete_sections: [1,2], partial_section: {section:3,subsections:10},
    subsections:28, math:formulas.length, display_math:formulas.filter(m=>m[1]!==undefined).length,
    tables:tokens.filter(t=>t.type==='table_open').length, warnings, local_links:links,
    prior_body_bytes_preserved:Buffer.byteLength(oldBody), site_content_pages:240, site_navigation_pages:7,
    formal_page_present:false, build_run:false, browser_run:false })
} catch (error) { report.passed=false; report.error=String(error.stack); process.exitCode=1 }
fs.writeFileSync(output, JSON.stringify(report,null,2)+'\n', {flag:'wx'})
console.log(JSON.stringify(report))
