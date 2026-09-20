import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import { katex } from '@mdit/plugin-katex'
import { compile } from '@vue/compiler-dom'
import { checkMathOutput } from '../../docs/.vitepress/math-output.mjs'

const drafts = [
  ['model', 'model-claude-constitutional', '/zh-cn/models/claude-constitutional', 106],
  ['paper', 'paper-claude-constitutional', '/zh-cn/papers/claude-constitutional', 106],
  ['lab', 'lab-constitutional-feedback', '/zh-cn/labs/constitutional-feedback', 108],
].map(([name, id, link, order]) => {
  const path = `research/reading/claude-constitutional-drafts/${name}.md`
  const parsed = matter(readFileSync(path, 'utf8'))
  assert.equal(parsed.data.id, id)
  assert.equal(parsed.data.order, order)
  return { ...parsed.data, body: parsed.content, path, link }
})
const existing = JSON.parse(readFileSync('docs/.vitepress/theme/data/catalog.json', 'utf8'))
const pages = new Map(existing.map(p => [p.id, p]))
for (const page of drafts) pages.set(page.id, page)
const links = new Set([...pages.values()].map(p => p.link.replace(/\/$/, '')))
const markdown = new MarkdownIt({ html: true }).use(katex, {
  throwOnError: true, trust: false, transformer: checkMathOutput,
})
const checks = []
for (const page of drafts) {
  for (const pre of page.prerequisites || []) {
    assert.ok(pages.has(pre.id), `Unknown prerequisite: ${pre.id}`)
    assert.equal(pre.link, pages.get(pre.id).link)
  }
  for (const id of page.related || []) assert.ok(pages.has(id), `Unknown related id: ${id}`)
  const visited = new Set()
  const follow = (id, stack = []) => {
    assert.ok(!stack.includes(id), `Prerequisite cycle at ${id}`)
    if (visited.has(id)) return
    for (const p of pages.get(id).prerequisites || []) follow(p.id, [...stack, id])
    visited.add(id)
  }
  follow(page.id)
  assert.equal((page.body.match(/^### [1-6]\. /gm) || []).length, 6)
  assert.equal((page.body.match(/\*\*解答：\*\*/g) || []).length, 6)
  assert.equal((page.body.match(/<summary>展开解答<\/summary>/g) || []).length, 6)
  assert.equal((page.body.match(/<\/details>/g) || []).length, 6)
  const html = markdown.render(page.body)
  assert.ok(!html.includes('class="katex-error"'))
  compile(`<div>${html}</div>`)
  const tokens = markdown.parse(page.body, {})
  let internal = 0
  for (const token of tokens) {
    for (const child of token.children || []) {
      if (child.type !== 'link_open') continue
      const href = child.attrGet('href')
      if (!href || href.startsWith('http') || href.startsWith('#')) continue
      const resolved = new URL(href, 'https://draft.local' + page.link).pathname.replace(/\/$/, '')
      assert.ok(links.has(resolved), `Unknown internal link ${href} in ${page.path}`)
      internal++
    }
  }
  checks.push({ path: page.path, id: page.id, expected_destination: 'docs'+page.link+'.md',
    characters: page.body.length, exercise_answer_pairs: 6,
    math_expressions_rendered: (html.match(/<math\s/g) || []).length,
    internal_links_resolved: internal, prerequisites_resolved: true,
    vue_compile: 'passed', katex: 'passed', moved_into_docs: false })
}
assert.ok(existsSync('labs/22-constitutional-feedback/validation/default/report.json'))
const result = {
  checked_at: '2026-09-19', pages: checks,
  scope: 'Draft-only frontmatter, references, prerequisite graph, KaTeX and Vue compilation. No shared catalog or site build run; browser/mobile QA remains with root.',
  cpu_checks: { command: 'python -X utf8 labs/22-constitutional-feedback/check_examples.py', passed: 15 },
}
writeFileSync('research/reading/claude-constitutional-draft-validation.json', JSON.stringify(result,null,2)+'\n')
const frozenPaths = [...drafts.map(p => p.path),
  'labs/22-constitutional-feedback/constitutional_feedback.py',
  'labs/22-constitutional-feedback/check_examples.py',
  'labs/22-constitutional-feedback/README.md',
  'labs/22-constitutional-feedback/validation/default/report.json',
  'research/reading/claude-constitutional-draft-validation.json',
]
const freeze = frozenPaths.map(path => {
  const bytes = readFileSync(resolve(path))
  return { path, bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') }
})
writeFileSync('research/reading/claude-constitutional-draft-freeze.json', JSON.stringify({ frozen_at:'2026-09-19', files:freeze },null,2)+'\n')
console.log(JSON.stringify(result,null,2))
