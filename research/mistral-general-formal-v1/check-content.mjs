import fs from 'node:fs'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import matter from 'gray-matter'
import katex from 'katex'
import {parse,compileScript,compileTemplate} from '@vue/compiler-sfc'
import {collectPages} from '../../docs/.vitepress/content.mjs'
const D='research/mistral-general-formal-v1/',start=JSON.parse(fs.readFileSync(D+'start.json')),all=collectPages(),known=new Map(all.map(p=>[p.id,p]))
assert.equal(all.length,426);assert.equal(all.filter(p=>p.kind!=='navigation').length,419);assert.equal(known.size,426)
let formulas=0,links=0,answers=0;const pages=[]
const rec=file=>{const b=fs.readFileSync(file);return {path:file,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex')}}
for(const slug of start.slugs){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'))
 assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);answers+=6
 for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert(known.has(id),id)
 for(const p of data.prerequisites){assert.equal(p.title,known.get(p.id).title);assert.equal(p.link,known.get(p.id).link)}
 assert(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content))
 for(const m of content.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue
  const [url,anchor]=href.split('#'),target=url.startsWith('/zh-cn/')?'docs'+url+'.md':'docs/public'+url
  assert(fs.existsSync(target),href);if(anchor)assert(fs.readFileSync(target,'utf8').includes(`id="${anchor}"`),href);links++
 }
 pages.push({...rec(file),id:data.id,sections:(content.match(/^## /gm)||[]).length,answers:6})
}
const old=JSON.parse(fs.readFileSync(D+'before/docs/.vitepress/theme/data/catalog.json'))
const catalog=new Map(JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json')).map(x=>[x.id,x]))
for(const p of old)assert.deepEqual(catalog.get(p.id),p,'old catalog '+p.id)
for(const rel of start.append_only)assert(fs.readFileSync(rel).subarray(0,fs.readFileSync(D+'before/'+rel).length).equals(fs.readFileSync(D+'before/'+rel)))
assert(fs.readFileSync('docs/.vitepress/theme/index.js').equals(fs.readFileSync(D+'before/docs/.vitepress/theme/index.js')))
const components=['RevisionLedgerLab','MistralResourceLab']
for(const name of components){
 const file=`docs/.vitepress/theme/components/${name}.vue`,{descriptor,errors}=parse(fs.readFileSync(file,'utf8'),{filename:file});assert.deepEqual(errors,[])
 const script=compileScript(descriptor,{id:name}),template=compileTemplate({source:descriptor.template.content,filename:file,id:name,compilerOptions:{bindingMetadata:script.bindings}})
 assert.deepEqual(template.errors,[],name)
}
for(const [slug,component] of [['labs/revision-ledger','RevisionLedgerLab'],['models/mistral-general-models','MistralResourceLab']]){
 const text=fs.readFileSync('docs/zh-cn/'+slug+'.md','utf8');assert(text.includes('import '+component+' from'));assert(text.includes('<'+component+' />'))
}
const packagePath='docs/public/labs/revision-ledger/revision-ledger-v1.zip'
assert(fs.readFileSync(packagePath).equals(fs.readFileSync('research/revision-ledger-cpu-v1/package-v1/revision-ledger-v1.zip')))
const files=[...pages.map(x=>x.path),...start.append_only,...components.map(x=>`docs/.vitepress/theme/components/${x}.vue`),'docs/.vitepress/theme/components/mistral-general-lab.css','docs/.vitepress/theme/utils/mistral-general.mjs','docs/.vitepress/theme/data/catalog.json','tests/mistral-general.test.mjs',packagePath]
const result={passed:true,pages,sections:pages.reduce((s,p)=>s+p.sections,0),answers,strict_formulas:formulas,local_links:links,old_catalog_entries_preserved:old.length,markdown_files:426,formal_content:419,navigation:7,compiled_SFCs:2,global_theme_index_preserved:true,download_source_byte_equal:true,new_reading_credit:0,production_build_and_browser_acceptance:false}
const output=process.argv[2]||'content-check-v1.json';assert(/^content-check-v\d+\.json$/.test(output))
fs.writeFileSync(D+output,JSON.stringify(result,null,2)+'\n',{flag:'wx'})
fs.writeFileSync(D+output.replace('content-check','build').replace('.json','-source-snapshot.json'),JSON.stringify({files:files.map(rec),scope:'authored source before production build; not an acceptance claim'},null,2)+'\n',{flag:'wx'})
console.log(JSON.stringify(result))
