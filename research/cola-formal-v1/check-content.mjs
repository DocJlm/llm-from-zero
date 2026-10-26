import fs from 'node:fs';import assert from 'node:assert/strict';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';import MarkdownIt from 'markdown-it'
const D='research/cola-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'))
const pages=[];let formulas=0,links=0
for(const [slug,widgets] of [['models/seed-continuous',[]],['papers/cola',['ColaProbabilityLab','ColaBlockLab']]]){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString())
 assert.equal(catalog.find(x=>x.id===data.id).link,'/zh-cn/'+slug);assert.equal((content.match(/^## /gm)||[]).length,8)
 assert.equal((content.match(/<details class="check-question">/g)||[]).length,6)
 for(const name of widgets)assert.equal((content.match(new RegExp('<'+name+' />','g'))||[]).length,1)
 assert.ok(!/\uFFFD|候选稿|未在本机|TODO|私有备份/.test(content))
 const prose=content.replace(/```[\s\S]*?```/g,'');for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const u=m[1].split('#')[0];if(/^(https?:|#)/.test(m[1]))continue;const target=u.startsWith('/zh-cn/')?'docs'+u+'.md':u.startsWith('/labs/')?'docs/public'+u:null;assert.ok(target&&fs.existsSync(target),m[1]);links++}
 pages.push({file,id:data.id,sections:8,answers:6,widgets,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
let relatedAdded=0
for(const [rel,extra] of [
 ['docs/zh-cn/models/seed-code.md',['model-seed-continuous','paper-cola']],
 ['docs/zh-cn/papers/stable-diffcoder.md',['model-seed-continuous','paper-cola']],
 ['docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md',['model-seed-continuous','paper-cola']],
 ['docs/zh-cn/course/13-inference-deployment/kv-cache.md',['paper-cola']]]){
 const before=matter(fs.readFileSync(D+'before/'+rel,'utf8')),after=matter(fs.readFileSync(rel,'utf8'))
 assert.equal(before.content,after.content);assert.deepEqual(after.data.related,[...before.data.related,...extra]);relatedAdded+=extra.length
 const a={...before.data},b={...after.data};delete a.related;delete b.related;assert.deepEqual(a,b)
}
const counts={};for(const x of catalog)counts[x.kind]=(counts[x.kind]||0)+1;assert.equal(catalog.length,390);assert.equal(counts.navigation,7)
const zip=fs.readFileSync('docs/public/labs/cola/cola-companion-v1.zip');assert.equal(crypto.createHash('sha256').update(zip).digest('hex'),'51451bf2e46d1fdf74983ac202ace509dbc771382abbf7f11395761d5d734474')
const result={passed:true,formal_content:383,navigation:7,counts,pages,strict_formulas:formulas,local_links:links,related_links_added:relatedAdded,download_bytes:zip.length,new_full_reading_credit:0}
fs.writeFileSync(D+'content-check.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result)
