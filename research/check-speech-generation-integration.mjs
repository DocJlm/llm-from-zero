import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex as plugin } from '@mdit/plugin-katex'
import { parse, compileScript, compileTemplate, compileStyle } from '@vue/compiler-sfc'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const file = 'docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md'
const bytes = fs.readFileSync(file), raw = bytes.toString('utf8')
const candidate = fs.readFileSync('research/reading/multimodal-speech-generation-course-candidate.md', 'utf8')
const placements = [
  ['condition','### 1.5 '], ['history','### 2.5 '], ['duration','### 3.5 '], ['codec','### 5.6 '],
  ['playback','### 6.8 '], ['cancel','### 7.10 '], ['quality','### 8.11 '], ['training','### 9.10 '],
]
let expected = candidate.replace(/^> 制作状态：[^\r\n]*\r?\n/m, '')
for (const [mode, heading] of placements) expected = expected.replace(heading, '<SpeechGenerationLab mode="' + mode + '" />\n\n' + heading)
assert.equal(raw, expected)
const { data, content } = matter(raw)
assert.deepEqual(data, matter(candidate).data)
assert.equal((content.match(/<SpeechGenerationLab /g) ?? []).length, 8)
assert.equal((content.match(/<details>/g) ?? []).length, 6)
const warnings = [], oldWarn = console.warn
console.warn = (...items) => warnings.push(items.join(' '))
const md = new MarkdownIt({ html: true }).use(plugin, { throwOnError: true, trust: false, transformer: checkMathOutput })
const html = md.render(content), tokens = md.parse(content, {})
const noCode = content.replace(/^```[^\r\n]*\r?\n[\s\S]*?^```[ \t]*\r?$/gm, '')
const formulas = [...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for (const m of formulas) KaTeX.renderToString(m[1] ?? m[2], { throwOnError: true, strict: 'error', trust: false, displayMode: m[1] !== undefined })
console.warn = oldWarn
assert.equal(warnings.length, 0)
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length)
assert.equal(formulas.length, 476)
assert.equal(tokens.filter(t => t.type === 'heading_open' && t.tag === 'h1').length, 1)
const sfc = 'docs/.vitepress/theme/components/SpeechGenerationLab.vue'
const { descriptor, errors } = parse(fs.readFileSync(sfc, 'utf8'), { filename: sfc })
assert.deepEqual(errors, [])
const script = compileScript(descriptor, { id: 'speech-generation' })
const template = compileTemplate({ source: descriptor.template.content, filename: sfc,
  id: 'speech-generation', compilerOptions: { bindingMetadata: script.bindings } })
assert.deepEqual(template.errors, [])
for (const style of descriptor.styles) assert.deepEqual(compileStyle({ source: style.content, filename: sfc, id: 'data-v-speech-generation', scoped: style.scoped }).errors, [])
const pages = collectPages(), current = pages.find(p => p.id === data.id)
assert.equal(pages.length, 242)
assert.equal(current.order, 1610)
for (const id of ['course-audio-inputs','course-speech-recognition'])
  assert.ok(pages.find(p => p.id === id).related.includes(data.id))
const report = {
  scope: 'Formal1610 eight-widget integration: exact reader body, strict math, SFC and links; not browser acceptance',
  formal: { path: file, bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') },
  candidate_reader_unchanged_except_widgets_and_removed_production_note: true,
  widgets: placements.map(p => p[0]), main_sections: 9, main_subsections: 88, exercise_answers: 6,
  math: formulas.length, display_math: formulas.filter(m => m[1] !== undefined).length,
  sfc: 'parse/script/template/scoped CSS passed', pages: pages.length,
  content_pages: pages.filter(p => p.kind !== 'navigation').length,
  navigation_pages: pages.filter(p => p.kind === 'navigation').length, warnings,
}
fs.writeFileSync('research/speech-generation-static-formal-v1.json', JSON.stringify(report, null, 2) + '\n')
console.log(JSON.stringify(report, null, 2))
