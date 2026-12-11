// Local packaging only. Never uploads assets, creates a tag or changes repository visibility.
import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { setTimeout as delay } from 'node:timers/promises'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, copyFileSync, statSync,
  writeFileSync, constants } from 'node:fs'
import { basename, dirname, isAbsolute, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../', import.meta.url))
const source = join(root, 'docs/public')
const base = '/llm-from-zero/'
const sha = data => createHash('sha256').update(data).digest('hex')
const need = (ok, message) => { if (!ok) throw new Error(message) }

export function planDownloads(tag, { release, history }) {
  need(typeof tag === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$/.test(tag) &&
    !tag.includes('..') && !tag.endsWith('.') && !tag.endsWith('.lock'), 'invalid release tag')
  need(release.length > 0 && release.length <= 1000, 'invalid asset count')
  const seen = new Set(), names = new Set(), moves = new Map()
  for (const item of [...release, ...history]) {
    need(/^labs\/[a-z0-9-]+\/[a-zA-Z0-9_-][a-zA-Z0-9._-]*\.zip$/.test(item.path) &&
      !seen.has(item.path), 'bad or duplicate path: ' + item.path)
    seen.add(item.path)
    need(Number.isSafeInteger(item.bytes) && item.bytes > 0 && item.bytes < 2 ** 31 &&
      /^[a-f0-9]{64}$/.test(item.sha256), 'bad size or digest: ' + item.path)
  }
  for (const item of release) {
    const name = basename(item.path)
    need(!names.has(name.toLowerCase()) && !name.includes('..'), 'ambiguous asset name: ' + name)
    names.add(name.toLowerCase())
    moves.set('/' + item.path, { ...item, name,
      url: 'https://github.com/DocJlm/llm-from-zero/releases/download/' + tag + '/' + name })
  }
  return { moves, excluded: seen }
}

export function verifyFile(data, item) {
  need(data.length === item.bytes && sha(data) === item.sha256, 'file changed: ' + item.path)
}

// Hook into the pinned VitePress link renderer before it prepends the site base.
// Emit the same URLs in SSR and Vue chunks, keeping Vite's content hashes valid.
export function redirectDownloads(md, moves) {
  const original = md.renderer.rules.link_open
  need(typeof original === 'function', 'missing link renderer')
  md.renderer.rules.link_open = (tokens, index, ...args) => {
    const token = tokens[index]
    const target = moves.get(token.attrGet('href'))
    if (target) token.attrSet('href', target.url)
    return original(tokens, index, ...args)
  }
}

function* tree(folder, prefix = '') {
  for (const entry of readdirSync(folder, { withFileTypes: true })) {
    const name = prefix + entry.name
    if (entry.isDirectory()) yield* tree(join(folder, entry.name), name + '/')
    else {
      need(entry.isFile(), 'unexpected directory entry: ' + name)
      yield name
    }
  }
}

// VitePress 2.0.0-alpha.16 ends the input stream without waiting for
// sitemap.xml's file stream to finish. Yield before doing any synchronous IO.
export async function waitForSitemap(file, attempts = 600) {
  for (let i = 0; i < attempts; i++) {
    try {
      const text = await readFile(file, 'utf8')
      if (text.trimEnd().endsWith('</urlset>')) return
    } catch (error) {
      if (error.code !== 'ENOENT') throw error
    }
    await delay(50)
  }
  throw new Error('sitemap.xml missing or incomplete')
}

async function stage(tag) {
  const manifest = JSON.parse(readFileSync(join(root, 'scripts/pages-downloads.json'), 'utf8'))
  const { moves, excluded } = planDownloads(tag, manifest)
  // The review can live on a different volume. Always create a new child.
  const work = process.env.LLM_BOOK_REVIEW_DIR || join(root, 'tmp')
  need(isAbsolute(work), 'LLM_BOOK_REVIEW_DIR must be absolute')
  mkdirSync(work, { recursive: true })
  const folder = mkdtempSync(join(work, 'pages-'))
  const outDir = join(folder, 'pages')
  const assets = join(folder, 'release')
  mkdirSync(assets)
  console.log('Staging:', folder)
  for (const item of [...moves.values(), ...manifest.history]) {
    const data = readFileSync(join(source, item.path))
    verifyFile(data, item)
    if (item.name) writeFileSync(join(assets, item.name), data, { flag: 'wx' })
  }
  const { build } = await import('vitepress')
  await build(join(root, 'docs'), {
    outDir, copyPublicDir: false,
    onAfterConfigResolve(config) {
      need(config.site.base === base, 'unexpected Pages base')
      const configure = config.markdown.config
      config.markdown.config = async md => {
        await configure(md)
        redirectDownloads(md, moves)
      }
    }
  })
  await waitForSitemap(join(outDir, 'sitemap.xml'))
  for (const name of tree(source)) {
    if (excluded.has(name)) continue
    const to = join(outDir, name)
    mkdirSync(dirname(to), { recursive: true })
    copyFileSync(join(source, name), to, constants.COPYFILE_EXCL)
  }
  for (const name of excluded) need(!existsSync(join(outDir, name)), 'unexpected public copy: ' + name)

  const releaseURLs = new Set([...moves.values()].map(r => r.url))
  const hits = new Set()
  let bytes = 0, files = 0
  for (const name of tree(outDir)) {
    const file = join(outDir, name)
    bytes += statSync(file).size
    files++
    if (!name.endsWith('.html')) continue
    const html = readFileSync(file, 'utf8')
    for (const [, href] of html.matchAll(/<a\b[^>]*?\shref="([^"]+)"/g)) {
      if (releaseURLs.has(href)) hits.add(href)
      const url = new URL(href, 'https://docjlm.github.io' + base + name)
      if (url.origin === 'https://docjlm.github.io' && url.pathname.startsWith(base) &&
          url.pathname.toLowerCase().endsWith('.zip')) {
        const local = decodeURIComponent(url.pathname.slice(base.length))
        need(!excluded.has(local) && existsSync(join(outDir, local)), 'missing ZIP on ' + name + ': ' + href)
      }
    }
  }
  for (const url of releaseURLs) need(hits.has(url), 'missing reader link: ' + url)
  need(bytes <= 1_000_000_000, 'Pages site exceeds 1 GB: ' + bytes)
  const report = { tag, files, bytes, releaseBytes: manifest.release.reduce((n, r) => n + r.bytes, 0),
    release: [...moves.values()], historicalOnly: manifest.history, uploaded: false }
  writeFileSync(join(folder, 'manifest.json'), JSON.stringify(report, null, 2) + '\n', { flag: 'wx' })
  console.log({ folder, files, bytes, assets: hits.size, uploaded: false })
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  need(process.argv.length === 3, 'usage: npm run stage:pages -- <release-tag>')
  await stage(process.argv[2])
}
