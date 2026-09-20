import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const katex = require('katex')
const file = new URL('./reading/linear-state-drafts/linear-attention-and-state.md', import.meta.url)
let content = readFileSync(file, 'utf8').replace(/^---[\s\S]*?---/, '').replace(/```[^\n]*\n[\s\S]*?```/g, '')
let display = 0, inline = 0
content = content.replace(/\$\$([\s\S]*?)\$\$/g, (_, expression) => {
  katex.renderToString(expression.trim(), { displayMode: true, throwOnError: true, strict: 'error' })
  display++
  return ''
})
content = content.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g, (_, expression) => {
  katex.renderToString(expression, { displayMode: false, throwOnError: true, strict: 'error' })
  inline++
  return ''
})
if (/(?<!\\)\$/.test(content)) throw new Error('Unmatched dollar delimiter')
console.log(JSON.stringify({ status: 'passed', display, inline, scope: 'KaTeX syntax only; no browser/mobile acceptance' }, null, 2))
