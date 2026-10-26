import fs from 'node:fs';import assert from 'node:assert/strict';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex'
const D='research/seed-code-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'));let formulas=0,links=0,added=0;const pages=[]
for(const [slug,widget] of [['models/seed-code','SeedCodeFilterLab'],['papers/seed-coder','SeedCodeFillingLab'],['papers/seed-diffusion','SeedCodeDiffusionLab']]){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString());assert.equal(catalog.find(x=>x.id===data.id).link,'/zh-cn/'+slug)
 assert.equal((content.match(/^## /gm)||[]).length,8);assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);assert.equal((content.match(new RegExp('<'+widget+' />','g'))||[]).length,1)
 assert.ok(!/\uFFFD|候选稿|制作状态：|未在本机|TODO|私有备份/.test(content))
 const prose=content.replace(/```[\s\S]*?```/g,'');for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;const u=href.split('#')[0],target=u.startsWith('/zh-cn/')?'docs'+u+'.md':u.startsWith('/labs/')?'docs/public'+u:null;assert.ok(target&&fs.existsSync(target),href);links++}
 pages.push({file,id:data.id,sections:8,answers:6,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
for(const rel of ['docs/zh-cn/models/seed-2x-agents.md','docs/zh-cn/course/08-data-pretraining/data-mixtures.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md']){
 const a=matter(fs.readFileSync(D+'before/'+rel,'utf8')),b=matter(fs.readFileSync(rel,'utf8'));assert.equal(a.content,b.content);assert.deepEqual(b.data.related.slice(0,a.data.related.length),a.data.related);added+=b.data.related.length-a.data.related.length
}
const counts={};for(const x of catalog)counts[x.kind]=(counts[x.kind]||0)+1;assert.equal(catalog.length,387);assert.equal(counts.navigation,7);assert.equal(added,4)
const out={passed:true,formal_content:380,navigation:7,counts,pages,strict_formulas:formulas,local_links:links,old_prose_preserved:3,related_added:4,new_full_papers_read:0,new_Datawhale_read:0}
fs.writeFileSync(D+'content-check.json',JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(out)
