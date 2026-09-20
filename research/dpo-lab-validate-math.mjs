import { readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const katex = require('katex')
const file = new URL('./reading/dpo-drafts/direct-preference-optimization.md', import.meta.url)
let text = readFileSync(file, 'utf8').replace(/^---[\s\S]*?---/, '').replace(/```[^\n]*\n[\s\S]*?```/g, '')
let display = 0, inline = 0
text = text.replace(/\$\$([\s\S]*?)\$\$/g, (_, expression) => {
  katex.renderToString(expression.trim(), { displayMode: true, throwOnError: true, strict: 'error' })
  display++; return ''
})
text = text.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g, (_, expression) => {
  katex.renderToString(expression, { displayMode: false, throwOnError: true, strict: 'error' })
  inline++; return ''
})
if (/(?<!\\)\$/.test(text)) throw new Error('Unmatched math delimiter')
const report = { status: 'passed', display, inline, scope: 'Strict KaTeX syntax only; no browser or mobile-width acceptance' }
const payload = JSON.stringify(report, null, 2) + '\n'
if (process.argv[2]) writeFileSync(process.argv[2], payload, { flag: 'wx' })
console.log(payload)
