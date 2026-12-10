// Evaluate the frozen upstream navigation table for the same keys used by its pages.
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const manifest = JSON.parse(readFileSync('research/manifests/datawhalechina--easy-vibe.json'))
const root = '.references/datawhalechina/easy-vibe'
const path = 'docs/.vitepress/theme/data/relatedArticles.js'
const files = new Map(manifest.files.map(file => [file.path,file]))
assert.equal(manifest.commit,'130e9b75b28b524e8cc74e615fd9733a4e2b330d')
assert.ok(manifest.tree_complete)
function checked(name) {
  const bytes = readFileSync(resolve(root,name))
  const blob = createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')
  assert.equal(blob,files.get(name).blob_sha)
  return bytes.toString('utf8')
}
const source = checked(path)
assert.ok(source.includes('export const relatedArticlesMap = new Proxy('))
const { relatedArticlesMap } = await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'))
const locales = ['zh-cn','ar-sa','de-de','en','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw']
const records = {}
for (const locale of locales) {
  const key = locale+'/stage-1/learning-map'
  const page = checked('docs/'+key+'/index.md')
  assert.ok(page.includes("relatedArticlesMap['"+key+"']") && page.includes(':items="relatedArticles"'))
  const entries = relatedArticlesMap[key]
  assert.ok(Array.isArray(entries) && entries.length)
  const rows = entries.map(({href,title,description})=>{
    assert.ok(href.startsWith('/'+locale+'/') && title && description)
    const target = 'docs'+href.replace(/\/$/,'')+'/index.md'
    assert.ok(files.has(target),target)
    return {href,title,description_sha256:createHash('sha256').update(description).digest('hex'),target_blob:files.get(target).blob_sha}
  })
  assert.equal(new Set(rows.map(row=>row.href)).size,rows.length)
  records[locale]=rows
}
process.stdout.write(JSON.stringify({commit:manifest.commit,module:path,blob:files.get(path).blob_sha,records},null,2)+'\n')
