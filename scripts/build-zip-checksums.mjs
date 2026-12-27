import { createHash, randomUUID } from 'node:crypto'
import { createReadStream } from 'node:fs'
import { readdir, readFile, rename, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const docs = fileURLToPath(new URL('../docs/', import.meta.url))
const distribution = new URL('./pages-downloads.json', import.meta.url)

async function* zipPaths(root, folder) {
  for (const entry of await readdir(join(root, folder), { withFileTypes: true })) {
    const path = folder + '/' + entry.name
    if (entry.isDirectory()) yield* zipPaths(root, path)
    else if (entry.isFile() && entry.name.toLowerCase().endsWith('.zip')) yield path
  }
}

export async function checksumText(publicDir, history, release = []) {
  const excluded = new Set(history.map(item => item.path))
  const paths = []
  for await (const path of zipPaths(publicDir, 'labs')) {
    if (!excluded.has(path)) paths.push(path)
  }
  // A sparse checkout can omit every ZIP. Never replace a valid catalog
  // with an empty one or omit attachments required by the release plan.
  const present = new Set(paths)
  const missing = release.filter(item => !present.has(item.path))
  if (missing.length) {
    throw new Error('缺少已登记的实验包 ' + missing[0].path + ' 等 ' + missing.length +
      ' 份，原校验表未写入。若已按需收起 ZIP，请按 HANDOFF.md 的说明恢复后重试。')
  }
  const lines = []
  for (const path of paths.sort()) {
    const hash = createHash('sha256')
    for await (const chunk of createReadStream(join(publicDir, path))) hash.update(chunk)
    lines.push(hash.digest('hex') + '  ' + path)
  }
  return lines.join('\n') + '\n'
}

export async function writeZipChecksums() {
  const { history, release } = JSON.parse(await readFile(distribution, 'utf8'))
  const text = await checksumText(join(docs, 'public'), history, release)
  const output = join(docs, 'public', 'labs', 'archive-checksums.txt')
  try {
    if (await readFile(output, 'utf8') === text) return
  } catch (error) {
    if (error.code !== 'ENOENT') throw error
  }
  // Keep partial output outside the public tree, including during concurrent builds.
  const temporary = join(docs, '.vitepress', '.archive-checksums-' + randomUUID() + '.tmp')
  try {
    await writeFile(temporary, text, {flag:'wx'})
    await rename(temporary, output)
  } finally {
    await rm(temporary, {force:true})
  }
}
