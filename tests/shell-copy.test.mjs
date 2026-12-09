import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import MarkdownIt from 'markdown-it'

// VitePress 2.0.0-alpha.16 copyCode.js drops a leading "> " in shell fences.
// Write 1> for stdout redirected on a new line. A prompt in a transcript can use text.
const shell = new Set(['shellscript', 'shell', 'bash', 'sh', 'zsh'])
const md = new MarkdownIt()
function risks(text) {
  if (!/^ *> /m.test(text)) return []
  return md.parse(text, {}).flatMap(token => {
    if (token.type !== 'fence' || !shell.has(token.info.trim().split(/\s/)[0])) return []
    return token.content.split('\n').flatMap((s,i) => /^ *> /.test(s) ? [token.map[0]+2+i] : [])
  })
}

test('detect a redirect that would be stripped as a continuation prompt', () => {
  const sample = ['~~~bash', 'command \\', '   > run.log 2>&1', '~~~'].join('\n')
  assert.deepEqual(risks(sample), [3])
  assert.deepEqual(risks(sample.replace('> run', '1> run')), [])
  assert.deepEqual(risks(sample.replace('bash', 'text')), [])
})

test('published shell examples retain stdout redirection when copied', () => {
  const pages=JSON.parse(readFileSync(new URL('../docs/.vitepress/theme/data/catalog.json',import.meta.url)))
  const errors=[]
  for (const {slug} of pages) {
    const text=readFileSync(new URL('../docs/zh-cn/'+slug+'.md',import.meta.url),'utf8')
    for (const n of risks(text)) errors.push(slug+'.md:'+n)
  }
  assert.deepEqual(errors, [])
})
