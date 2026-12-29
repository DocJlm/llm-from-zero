import test from 'node:test'
import assert from 'node:assert/strict'
import { resolve } from 'node:path'
import { createMarkdownRenderer } from 'vitepress'
import config from '../docs/.vitepress/config.mjs'
import { readFile, readdir } from 'node:fs/promises'
import reader from '../docs/.vitepress/theme/data/reader-catalog.data.js'
import { labEntries, findLabs } from '../docs/.vitepress/theme/utils/lab-directory.mjs'

const full = JSON.parse(await readFile('docs/.vitepress/theme/data/catalog.json','utf8'))
const compact = await reader.load(['docs/.vitepress/theme/data/catalog.json'])
const extra = JSON.parse(await readFile('docs/.vitepress/theme/data/course-labs.json','utf8'))
const labs = labEntries(compact, extra)

test('Every numbered source experiment has exactly one directory entry', async () => {
  const roots = (await readdir('labs', {withFileTypes:true})).filter(e => e.isDirectory() && /^\d+-/.test(e.name))
  const order = names => names.sort((a,b) => a-b)
  assert.deepEqual(order(labs.map(row=>row.lab)), order(roots.map(row=>Number(row.name.split('-')[0]))))
  assert.equal(labs.length,204)
  assert.equal(new Set(labs.map(row=>row.link)).size,labs.length)
  for(const row of labs) {
    const root = roots.find(r => Number(r.name.split('-')[0]) === row.lab)
    const code = 'labs/' + root.name
    if(row.lesson) {
      const page = full.find(r => r.kind === 'course' && r.order === row.lesson)
      assert.ok(row.link.startsWith(page.link + '#') && !row.link.endsWith('#'))
      const body = await readFile('docs/zh-cn/'+page.slug+'.md','utf8')
      assert.ok(body.includes(root.name) ||
        new RegExp('(?:lab|实验)\\s*0*'+row.lab+'(?!\\d)','i').test(body),code)
      assert.ok(body.includes('](/labs/') && body.includes('.zip)'),code)
    } else {
      const page = full.find(r => r.id === row.id)
      assert.ok(page.code === code || page.code.startsWith(code + '/'),code)
    }
  }
})

test('every embedded experiment opens an actual anchor in its rendered lesson', async () => {
  const md = await createMarkdownRenderer(resolve('docs'), config.markdown, config.base)
  const articles = new Map()
  const embedded = labs.filter(row => row.lesson)
  assert.equal(embedded.length, 87)
  for (const row of embedded) {
    const article = full.find(r => r.kind === 'course' && r.order === row.lesson)
    const relativePath = 'zh-cn/' + article.slug + '.md'
    if (!articles.has(relativePath)) {
      const raw = await readFile('docs/' + relativePath, 'utf8')
      const html = await md.renderAsync(raw, { relativePath, cleanUrls: true })
      articles.set(relativePath, [...html.matchAll(/<[a-z][^>]*?\sid="([^"]+)"/gi)].map(m => m[1]))
    }
    const target = decodeURIComponent(row.link.split('#')[1])
    const hits = articles.get(relativePath).filter(id => id === target)
    assert.equal(hits.length, 1, 'Lab ' + row.lab + ' → ' + row.link)
  }
})

test('Separate embedded sections from standalone pages without losing either',()=>{
  assert.equal(findLabs(labs,'standalone','').length,117)
  assert.equal(findLabs(labs,'course','').length,87)
  assert.deepEqual(findLabs(labs,'standalone','Lab 85'),[])
  assert.equal(findLabs(labs,'course','lab85')[0].lesson,1503)
  assert.equal(findLabs(labs,'standalone','实验 204')[0].id,'lab-tool-queues')
  assert.ok(findLabs(labs,'course','梯度').length>0)
})

test('Lookup handles full-width digits, padded numbers and keywords',()=>{
  for(const row of labs) {
    for(const q of [String(row.lab),'Lab'+row.lab,'Lab '+String(row.lab).padStart(3,'0')]) {
      assert.deepEqual(findLabs(labs,'',q),[row])
    }
  }
  assert.equal(findLabs(labs,'','Ｌａｂ　８５ 结构化')[0].lesson,1503)
  assert.equal(findLabs(labs,'','13 初始化')[0].lesson,406)
  assert.equal(findLabs(labs,'','85 初始化').length,0)
  assert.equal(findLabs(labs,'','Lab 999').length,0)
})

test('The directory rejects incorrect cross-references and duplicate numbers',()=>{
  const entry=extra[0]
  for(const bad of [{lab:1},{lesson:9999},{fragment:''},{fragment:'a/b'},{title:''}]) {
    assert.throws(()=>labEntries(compact,[{...entry,...bad}]))
  }
  assert.throws(()=>labEntries(compact,[entry,entry]))
})
