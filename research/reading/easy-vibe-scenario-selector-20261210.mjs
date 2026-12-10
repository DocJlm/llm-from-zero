// Exercise only the frozen selector's data and computed values, without mounting the upstream site.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { runInNewContext } from 'node:vm'
import { computed, ref } from 'vue'
import { createMarkdownRenderer } from 'vitepress'

const root = resolve('.references/datawhalechina/easy-vibe')
const read = p => JSON.parse(readFileSync(p,'utf8'))
const manifest = read('research/manifests/datawhalechina--easy-vibe.json')
const files = new Map(manifest.files.map(f=>[f.path,f]))
const version = read('node_modules/vitepress/package.json').version
assert.equal(version, read(resolve(root,'package-lock.json')).packages['node_modules/vitepress'].version)
assert.equal(manifest.commit,'130e9b75b28b524e8cc74e615fd9733a4e2b330d')
const md = await createMarkdownRenderer(resolve(root,'docs'))
const results = []
for (const lang of ['zh-cn','ar-sa','de-de','en','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw']) {
  const path = 'docs/'+lang+'/stage-1/appendix-consumer-scenarios/index.md'
  const raw = readFileSync(resolve(root,path))
  assert.equal(createHash('sha256').update(raw).digest('hex'),files.get(path).sha256)
  const lines = raw.toString('utf8').split(/\r?\n/)
  const numbered = lines.filter(s=>/^##\s+\d+\.\s/.test(s))
  assert.equal(numbered.length,16)
  const html = md.render(numbered.join('\n\n'),{path:resolve(root,path),relativePath:path.slice(5)})
  const ids = [...html.matchAll(/<h2\b[^>]*?\bid="([^"]+)"/g)].map(m=>'#'+m[1])
  assert.equal(ids.length,16)
  const start = lines.indexOf("import { computed, ref } from 'vue'")
  const stop = lines.findIndex(s=>s.startsWith('const scrollToAnchor'))
  assert.ok(start>0 && stop>start)
  const code = lines.slice(start+1,stop).join('\n')
  const short = /const recommendations = computed/.test(code)
  const runs=[]
  for (const random of [0.1,0.9]) {
    const math = Object.create(Math)
    math.random = () => random
    const api = runInNewContext(code+'\n;({vibePoint,feeling,vibeOptions,feelingOptions,scenarios,recommendationMap,output:'+
      (short?'recommendations':'recommendationTopics')+'})',{ref,computed,Math:math},{timeout:1500})
    assert.equal(api.output.value.length,0)
    const options = Object.values(api.scenarios)
    assert.equal(options.length,16)
    const cases = []
    for (const v of api.vibeOptions) {
      api.vibePoint.value = v.value
      for (const f of api.feelingOptions) {
        api.feeling.value = f.value
        const keys = Array.from(api.recommendationMap[v.value][f.value])
        const cards = Array.from(api.output.value)
        const count = short ? keys.length : Math.min(keys.length*(random<0.5?1:2),8)
        assert.equal(cards.length,count)
        const expected = new Set(keys.map(k=>short ? api.scenarios[k].anchor : options.find(s=>s.key===k).anchor))
        assert.ok(cards.every(x=>x.title && expected.has(x.scenarioAnchor ?? x.anchor)))
        cases.push({choice:[v.value,f.value],available:keys.length,returned:cards.length})
      }
    }
    runs.push({random,cases,anchors:options.map((s,i)=>({target:s.anchor,rendered:ids[i],matches:s.anchor===ids[i]}))})
  }
  assert.deepEqual(runs[0].anchors,runs[1].anchors)
  const {anchors} = runs[0]
  results.push({lang,path,blob:files.get(path).blob_sha,short,headings:ids.length,anchors,runs:runs.map(({random,cases})=>({random,cases}))})
}
console.log(JSON.stringify({commit:manifest.commit,vitepress:version,results},null,2))
