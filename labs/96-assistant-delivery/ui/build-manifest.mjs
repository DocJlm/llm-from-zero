// Run only after Vite has successfully produced the static build.
import { readdir, readFile, writeFile } from 'node:fs/promises'
import { createHash } from 'node:crypto'
const root = new URL('../src/llm_study_assistant/', import.meta.url)
const paths = ['index.html', ...(await readdir(new URL('web/assets/', root))).sort().map(x => 'assets/' + x)]
const media = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8' }
const entries = []
for (const path of paths) {
  const media_type = media[path.split('.').at(-1)]
  if (!media_type) throw new Error('Unrecognized asset type: ' + path)
  const raw = await readFile(new URL('web/' + path, root))
  entries.push({ path, bytes: raw.length, sha256: createHash('sha256').update(raw).digest('hex'), media_type })
}
await writeFile(new URL('web-assets-manifest.json', root), JSON.stringify({ schema_version: 'lab96.web-assets.v1', files: entries }, null, 2) + '\n')
console.log('Recorded ' + entries.length + ' actual static assets.')
