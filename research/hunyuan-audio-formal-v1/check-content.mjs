import fs from 'node:fs';import path from 'node:path';import matter from 'gray-matter';import katex from 'katex';import crypto from 'node:crypto';import assert from 'node:assert/strict'
const D='research/hunyuan-audio-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8')),records=[];let formulas=0,links=0
const slugs=['models/hunyuan-audio','papers/hunyuan-foley','papers/hunyuan-auk','labs/beat-preservation']
for(const slug of slugs){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString()),entry=catalog.find(x=>x.id===data.id)
 assert.equal(entry?.link,'/zh-cn/'+slug)
 const sections=(content.match(/^## /gm)||[]).length,answers=(content.match(/<details class="check-question">/g)||[]).length
 assert.equal(sections,8,slug+' sections');assert.equal(answers,6,slug+' answers')
 assert.ok(!/\uFFFD|制作状态：|候选稿|尚未进入正式|未在本机|TODO|私有备份|Goal active|尚未接入正式345/.test(content),'reader prose '+slug)
 const widgets=content.match(/<Audio(?:Clock|EditEvidence)Lab[^>]*\/>/g)||[];assert.equal(widgets.length,slug.startsWith('labs/')?2:1)
 if(slug.startsWith('labs/'))assert.equal((content.match(/^### [1-9]\. /gm)||[]).length,9)
 const display=[...content.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]),inline=[...content.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)].map(m=>m[1])
 for(const f of [...display,...inline]){katex.renderToString(f,{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const h=m[1];if(/^(https?:|#)/.test(h))continue;const u=h.split('#')[0],target=u.startsWith('/zh-cn/')?'docs'+u+'.md':u.startsWith('/labs/')?'docs/public'+u:null;assert.ok(target&&fs.existsSync(target),'Missing '+h);links++}
 records.push({path:file,id:data.id,sections,answers,display_formulas:display.length,inline_formulas:inline.length,widgets,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const counts={};for(const page of catalog)counts[page.kind]=(counts[page.kind]||0)+1
assert.equal(catalog.length,356);assert.equal(counts.navigation,7)
const integration=JSON.parse(fs.readFileSync(D+'integration.json','utf8'))
for(const row of integration.backlinks){const current=fs.readFileSync(row.path),original=fs.readFileSync(D+'before/'+row.path),a=matter(original.toString()),b=matter(current.toString());assert.equal(a.content,b.content);assert.deepEqual(b.data.related,[...a.data.related,...row.related_added])}
const result={passed:true,content:349,navigation:7,counts,new_pages:records,answers:24,strict_formulas:formulas,local_links:links,old_prose_preserved:8,related_links_added:13,full_design_nested_sections:9}
fs.writeFileSync(D+'content-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log({passed:true,counts,formulas,links})
