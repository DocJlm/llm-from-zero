// Verify the post-build edit and the exact two CSS adjustments tried in the browser.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {parse,compileScript,compileStyle,compileTemplate} from 'vue/compiler-sfc'
import {createMarkdownRenderer} from 'vitepress'
import config from '../../docs/.vitepress/config.mjs'
import {renderForSearch} from '../../docs/.vitepress/search-markdown.mjs'

const self=fileURLToPath(import.meta.url)
const receipt=self.replace(/\.mjs$/,'.json')
const root=resolve('docs')
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)))
const site=read('./selection-site-20261228.json')
const record=read('./voice-pairs-20261228.json')
const sha=raw=>createHash('sha256').update(raw).digest('hex')
assert.equal(site.build.source,record.author)
const modules={}
for(const [name,hashes] of Object.entries(site.stylePreview.files)){
  const file='docs/.vitepress/theme/components/'+name+'.vue'
  const text=readFileSync(file,'utf8')
  assert.equal(sha(text),hashes.after)
  assert.equal(site.page.modules[file],hashes.before)
  const id='data-v-example'
  const {descriptor,errors}=parse(text,{filename:file})
  assert.deepEqual(errors,[])
  assert.equal(descriptor.styles.length,1)
  assert.ok(compileScript(descriptor,{id}).content.length)
  assert.deepEqual(compileStyle({source:descriptor.styles[0].content,id,filename:file,scoped:true}).errors,[])
  assert.deepEqual(compileTemplate({source:descriptor.template.content,id,filename:file,scoped:true}).errors,[])
  modules[file]=hashes.after
}
const key='docs/zh-cn/labs/reference-voice.md'
const path=resolve(key)
const relativePath=key.slice(5)
const before=execFileSync('git',['show',record.author+':'+key],{encoding:'utf8'})
const after=readFileSync(path,'utf8')
assert.equal(sha(before),record.pages[key])
const md=await createMarkdownRenderer(root,config.markdown,config.base)
const env={relativePath,path,cleanUrls:true}
const previous=await md.renderAsync(before,{...env})
const normal=await md.renderAsync(after,{...env})
const search=await renderForSearch(after,{...env},md)
const headings=text=>[...text.matchAll(/<h[1-6][^>]+\bid="([^"]+)"/g)].map(m=>m[1])
for(const view of [normal,search]){
  assert.ok(!view.includes('katex-error'))
  const ids=headings(view)
  assert.deepEqual(ids.filter(h=>h!=='reference-pairing'),headings(previous))
  assert.equal(ids.filter(h=>h==='reference-pairing').length,1)
  for(const q of ['参考片段能透露几个线索','4096 个配对','3、7、11、15、19、23、27、31'])assert.ok(view.includes(q),q)
}
assert.equal((after.match(/<details><summary>/g)||[]).length,6)
assert.equal(after.replace(/### 参考片段能透露几个线索[\s\S]*?(?=## 3\. 密度拉宽)/,''),before)
const result={program:sha(readFileSync(self)),author:record.author,modules,pages:{[key]:{before:sha(before),after:sha(after),
  normal:sha(normal),search:sha(search),headingCount:headings(normal).length}},scope:'Markdown, search rendering, Vue compilation and identity only'}
if(process.argv[2]==='--write')writeFileSync(receipt,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
else assert.deepEqual(result,JSON.parse(readFileSync(receipt)))
console.log(result.pages,modules)
