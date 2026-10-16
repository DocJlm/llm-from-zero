import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import MarkdownIt from 'markdown-it'
import matter from 'gray-matter'
import { katex } from '@mdit/plugin-katex'
import { parse, compileScript, compileTemplate } from '@vue/compiler-sfc'
const path = 'docs/zh-cn/course/16-multimodal/speech-recognition.md'
const bytes = fs.readFileSync(path), source = bytes.toString('utf8')
const { content } = matter(source)
const warnings = []
const md = new MarkdownIt({ html: true }).use(katex, {
  throwOnError: true, trust: false,
  strict: (code, message) => { if (code !== 'unicodeTextInMathMode') warnings.push({ code, message }); return 'ignore' },
})
const rendered = md.render(content)
const tokens = md.parse(content, {})
const modes = [...content.matchAll(/<SpeechRecognitionLab mode="([^"]+)" \/>/g)].map(x => x[1])
assert.deepEqual(modes, ['collapse', 'paths', 'posterior', 'search', 'tokens', 'windows', 'metrics', 'coverage'])
assert.equal((content.match(/<details>/g) ?? []).length, 6)
assert.equal((content.match(/<\/details>/g) ?? []).length, 6)
assert.equal((rendered.match(/class="katex-error"/g) ?? []).length, 0)
assert.equal(warnings.length, 0)
const file = 'docs/.vitepress/theme/components/SpeechRecognitionLab.vue'
const { descriptor, errors } = parse(fs.readFileSync(file, 'utf8'), { filename: file })
assert.deepEqual(errors, [])
const script = compileScript(descriptor, { id: 'speech-recognition' })
const template = compileTemplate({ source: descriptor.template.content, filename: file,
  id: 'speech-recognition', compilerOptions: { bindingMetadata: script.bindings } })
assert.deepEqual(template.errors, [])
const report = {
  scope: '1609 author review and eight widget integration; static only',
  formal: { path, bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') },
  sfc: 'parse + compileScript + compileTemplate passed',
  math: (rendered.match(/class="katex"/g) ?? []).length,
  display_math: (rendered.match(/class="katex-display"/g) ?? []).length,
  h1: tokens.filter(t => t.type === 'heading_open' && t.tag === 'h1').length,
  numbered_h2: (content.match(/^## \d+\./gm) ?? []).length,
  answers: 6, widgets: modes, warnings,
}
assert.equal(report.h1, 1)
fs.writeFileSync('research/asr-static-formal-v1.json', JSON.stringify(report, null, 2) + '\n')
console.log(JSON.stringify(report, null, 2))
