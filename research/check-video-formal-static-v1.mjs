import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import MarkdownIt from 'markdown-it'
import KaTeX from 'katex'
import { katex as plugin } from '@mdit/plugin-katex'
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs'
import { collectPages } from '../docs/.vitepress/content.mjs'

const file = 'docs/zh-cn/course/16-multimodal/video-time-evidence.md'
const bytes = fs.readFileSync(file)
const { data, content } = matter(bytes.toString('utf8'))
assert.equal(data.id, 'course-video-time-evidence')
assert.equal(data.order, 1611)
const warnings = [], warn = console.warn
console.warn = (...args) => warnings.push(args.join(' '))
const md = new MarkdownIt({ html: true }).use(plugin, { throwOnError: true, trust: false, transformer: checkMathOutput })
const html = md.render(content), tokens = md.parse(content, {})
const noCode = content.replace(/^```[^\r\n]*\r?\n[\s\S]*?^```[ \t]*\r?$/gm, '')
const formulas = [...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)]
for (const m of formulas) KaTeX.renderToString(m[1] ?? m[2], { throwOnError: true, strict: 'error', trust: false, displayMode: m[1] !== undefined })
console.warn = warn
assert.equal(warnings.length, 0)
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length)
const headings = level => tokens.filter(t => t.type === 'heading_open' && t.tag === `h${level}`).length
assert.equal(headings(1), 1)
assert.equal(headings(2), 9)
assert.equal(headings(3), 104)
assert.equal((content.match(/^### [1-8]\.\d+ /gm) ?? []).length, 98)
assert.equal((html.match(/<details>/g) ?? []).length, 6)
assert.equal((html.match(/<\/details>/g) ?? []).length, 6)
assert.equal(data.sources.length, 32)
assert.equal(new Set(data.sources.map(s => s.url)).size, 32)
const pages = collectPages(), byId = new Map(pages.map(p => [p.id,p]))
assert.equal(pages.length, 243)
assert.ok(byId.has(data.id))
for (const id of data.related) assert.ok(byId.has(id), id)
for (const p of data.prerequisites) {
  assert.ok(byId.has(p.id), p.id)
  assert.ok(fs.existsSync('docs'+p.link+'.md'), p.link)
}
const localLinks = [...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(x=>x[1])
for (const url of localLinks) assert.ok(fs.existsSync('docs'+url+'.md'), url)
const modes = [...content.matchAll(/<VideoTimeLab mode="([a-z]+)" \/>/g)].map(m=>m[1])
assert.deepEqual(modes, ['sampling','alignment','layout','budget','denominator','metrics','training'])
const { parse, compileScript, compileTemplate } = await import('@vue/compiler-sfc')
const componentPath = 'docs/.vitepress/theme/components/VideoTimeLab.vue'
const componentBytes = fs.readFileSync(componentPath)
const {descriptor,errors} = parse(componentBytes.toString('utf8'),{filename:componentPath})
assert.deepEqual(errors, [])
const script = compileScript(descriptor, {id:'video-time'})
const compiled = compileTemplate({source:descriptor.template.content, filename:componentPath, id:'video-time', compilerOptions:{bindingMetadata:script.bindings}})
assert.deepEqual(compiled.errors, [])
const report = {
  modes, component: {path:componentPath,bytes:componentBytes.length,sha256:crypto.createHash('sha256').update(componentBytes).digest('hex')},
  component_compile_errors: [],
  scope: 'Formal1611 strict Markdown/math/link and seven-component validation; browser acceptance remains separate',
  candidate: { path:file, bytes:bytes.length, sha256:crypto.createHash('sha256').update(bytes).digest('hex') },
  sections:headings(2), numbered_main_sections:8, subsections:headings(3), numbered_main_subsections:98, exercise_answers:6, math:formulas.length,
  display_math:formulas.filter(m=>m[1]!==undefined).length,
  tables:tokens.filter(t=>t.type==='table_open').length,
  fenced_code_blocks:tokens.filter(t=>t.type==='fence').length,
  sources:data.sources.length, prerequisites:data.prerequisites.length, related:data.related.length,
  local_links:localLinks, warnings, formal_page_absent:false,
  site_content_pages:pages.filter(p=>p.kind!=='navigation').length,
  site_navigation_pages:pages.filter(p=>p.kind==='navigation').length,
}
const out = process.argv[2] ?? 'research/video-static-formal-v1.json'
assert.match(out, /^research\/video-static-formal-v\d+\.json$/)
assert.ok(!fs.existsSync(out), 'Preserve prior receipt rather than overwrite it')
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n')
console.log(JSON.stringify(report,null,2))
