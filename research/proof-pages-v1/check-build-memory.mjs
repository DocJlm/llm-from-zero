import assert from 'node:assert/strict'
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'vite'
import { bookBuildMemory } from '../../docs/.vitepress/book-build-memory.mjs'

const evidence = fileURLToPath(new URL('.', import.meta.url))
const scratch = resolve(evidence, '../../.references/proof-pages-v1')
const root = await mkdtemp(resolve(scratch, 'build-probe-'))
await mkdir(resolve(root,'public'))
await writeFile(resolve(root,'entry.js'), "import index from '@localSearchIndex'; export const payload = index")
await writeFile(resolve(root,'public/download.txt'),'reader data')
const runs = []
for (const ssr of [false,true]) {
  const outDir = resolve(root,ssr ? 'server' : 'client')
  let loads = 0
  const search = {
    name:'sample-index',
    resolveId(id) { if (id === '@localSearchIndex') return '\0browser-index' },
    load(id) {
      if (id === '\0browser-index') {
        loads++
        return 'export default { example: "search-hit-in-browser" }'
      }
    }
  }
  const result = await build({
    root, configFile:false, logLevel:'silent', plugins:[bookBuildMemory,search],
    build:{ssr, outDir, minify:false, rollupOptions:{
      input:resolve(root,'entry.js'), preserveEntrySignatures:'strict'
    }}
  })
  const chunk = result.output.find(file=>file.type==='chunk' && file.isEntry)
  assert(chunk.moduleIds.some(id=>id.endsWith('/entry.js')))
  assert.equal(Object.keys(chunk.modules).length,0)
  const code = await readFile(resolve(outDir,chunk.fileName),'utf8')
  assert.equal(code,chunk.code)
  assert.equal(code.includes('search-hit-in-browser'),!ssr)
  assert.equal(loads,ssr ? 0 : 1)
  assert.equal(existsSync(resolve(outDir,'download.txt')),!ssr)
  runs.push({ssr, realIndexLoads:loads, chunkIds:chunk.moduleIds.length,
    retainedModuleBodies:Object.keys(chunk.modules).length, publicCopied:!ssr, diskMatchesChunk:true})
}
await writeFile(resolve(evidence,'build-probe.json'),JSON.stringify(runs,null,2)+'\n')
console.log(runs)
