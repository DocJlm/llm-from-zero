import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const katex = require('katex')
const names = ['mixture-of-experts', 'multi-token-prediction']
const result = []
for (const name of names) {
  const file = new URL(`./reading/moe-mtp-drafts/${name}.md`, import.meta.url)
  let content = readFileSync(file, 'utf8').replace(/^---[\s\S]*?---/, '').replace(/```[^\n]*\n[\s\S]*?```/g, '')
  let display = 0
  let inline = 0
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
  if (/(?<!\\)\$/.test(content)) throw new Error(`Unmatched dollar delimiter in ${name}`)
  result.push({ file: name, display, inline })
}
console.log(JSON.stringify({ status: 'passed', pages: result, scope: 'KaTeX syntax only; no browser/mobile visual acceptance' }, null, 2))
