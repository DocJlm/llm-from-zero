// Parse the frozen Markdown and Notebook prose as data, without evaluating fenced code or HTML.
import { readFileSync } from 'node:fs'
import { posix } from 'node:path'
import { createRequire } from 'node:module'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({ html: true })
const version = createRequire(import.meta.url)('markdown-it/package.json').version
const { targets, sources } = JSON.parse(readFileSync(0, 'utf8'))
const rows = new Map(targets)
const refs = []

function inspect(text, path, cell) {
  function capture(url, kind, line) {
    if (!url || /^(?:[a-z][a-z\d+.-]*:|\/|#)/i.test(url)) return
    let local
    try { local = decodeURIComponent(url.split(/[?#]/)[0]) } catch { return }
    const target = posix.normalize(posix.join(posix.dirname(path), local))
    if (rows.has(target)) refs.push({ row: rows.get(target), path, cell, line, kind })
  }
  const visit = (tokens, parent) => {
    for (const t of tokens) {
      const line = t.map ? t.map[0] + 1 : parent
      if (t.type === 'image') capture(t.attrGet('src'), 'image', line)
      if (t.type === 'link_open') capture(t.attrGet('href'), 'link', line)
      if (t.type === 'html_inline' || t.type === 'html_block') {
        for (const match of t.content.matchAll(/<(img|video|source|audio)\b[^>]*?\ssrc\s*=\s*(["'])(.*?)\2/gi)) {
          capture(match[3], match[1].toLowerCase(), line)
        }
      }
      if (t.type === 'inline') visit(t.children, line)
    }
  }
  visit(md.parse(text, {}), 1)
}

for (const { path, cell, text } of sources) inspect(text, path, cell)
process.stdout.write(JSON.stringify({ version, refs }))
