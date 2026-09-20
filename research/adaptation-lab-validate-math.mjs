import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const katex = require('katex')
const reports = []
for (const name of ['lora-low-rank-updates', 'qlora-quantized-base']) {
  const file = new URL(`./reading/adaptation-drafts/${name}.md`, import.meta.url)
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
  if (/(?<!\\)\$/.test(text)) throw new Error(`Unmatched delimiter in ${name}`)
  reports.push({ name, display, inline })
}
console.log(JSON.stringify({ status: 'passed', reports, scope: 'KaTeX syntax only, no browser/width acceptance' }, null, 2))
