// Add size information at render time, before the reader decides whether to download.
// The original URL may be redirected to a Release asset by scripts/stage-pages.mjs.
import { readFileSync } from 'node:fs'
import { isSearchRender } from './search-markdown.mjs'

const message = 'Review the ZIP, then run npm run catalog and python scripts/experiment-notices.py --write'
const integer = n => Number.isSafeInteger(n) && n >= 0

export function downloadSizes(checksums, sizes) {
  const index = new Map()
  const seen = new Set()
  for (const line of checksums.trimEnd().split(/\r?\n/)) {
    const match = /^([0-9a-f]{64})  (labs\/[a-z0-9-]+\/[a-zA-Z0-9._-]+\.zip)$/.exec(line)
    if (!match) throw new Error('Malformed ZIP entry. ' + message)
    const [, hash, path] = match
    const stats = sizes[hash]
    if (!stats || !integer(stats.download) || !stats.download || !integer(stats.unpacked) ||
        !integer(stats.files) || !stats.files || seen.has(hash) || index.has('/' + path)) {
      throw new Error('Invalid or stale size record for ' + path + '. ' + message)
    }
    index.set('/' + path, stats)
    seen.add(hash)
  }
  if (seen.size !== Object.keys(sizes).length) throw new Error('Unused ZIP size records. ' + message)
  return index
}

export function readSizes() {
  const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
  return downloadSizes(read('../public/labs/archive-checksums.txt'), JSON.parse(read('./zip-sizes.json')))
}

export function fileSize(bytes) {
  if (!integer(bytes)) throw new RangeError('Invalid byte count')
  if (bytes < 1000) return bytes + ' B'
  const [scale, unit] = bytes < 999950 ? [1e3, 'KB'] : bytes < 999950000 ? [1e6, 'MB'] : [1e9, 'GB']
  return Math.round(bytes / (scale / 10)) / 10 + ' ' + unit
}

export function zipSizes(md, sizes = readSizes()) {
  const measure = Symbol('download size')
  md.core.ruler.after('inline', 'book-zip-sizes', state => {
    if (isSearchRender(state.env) || !state.src.includes('.zip')) return
    for (const block of state.tokens) {
      if (block.type !== 'inline') continue
      let current
      for (const t of block.children) {
        if (t.type === 'link_open') current = sizes.get(t.attrGet('href'))
        if (t.type === 'link_close' && current) {
          t[measure] = current
          current = undefined
        }
      }
    }
  })
  const close = md.renderer.rules.link_close
  md.renderer.rules.link_close = (tokens, i, opts, env, self) => {
    const html = close ? close(tokens, i, opts, env, self) : self.renderToken(tokens, i, opts)
    const row = tokens[i][measure]
    if (!row) return html
    const { download, unpacked, files } = row
    const title = '下载 ' + download + ' 字节，解压后 ' + files + ' 个文件合计 ' + unpacked + ' 字节'
    return html + '<small class="zip-space" title="' + title + '">' +
      '<span>ZIP ' + fileSize(download) + '</span> <span>解压 ' + fileSize(unpacked) + '</span></small>'
  }
}
