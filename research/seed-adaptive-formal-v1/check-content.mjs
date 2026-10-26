import fs from 'node:fs';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';import assert from 'node:assert/strict'
const D='research/seed-adaptive-formal-v1/',catalog=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/catalog.json','utf8'));let formulas=0,links=0;const pages=[]
for(const slug of ['models/seed-adaptive','papers/seed-adaptive','labs/belief-query']){
 const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString())
 assert.equal(catalog.find(x=>x.id===data.id).link,'/zh-cn/'+slug)
 assert.equal((content.match(/^## /gm)||[]).length,8);assert.equal((content.match(/<details class="check-question">/g)||[]).length,6)
 assert.ok(!/\uFFFD|候选稿|制作状态：|未在本机|TODO|私有备份/.test(content));assert.equal((content.match(/<Seed(?:AdaptiveChoice|BeliefEvidence|BeliefBudget)Lab\s*\/>/g)||[]).length,1)
 const prose=content.replace(/```[\s\S]*?```/g,'')
 for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const h=m[1];if(/^(https?:|#)/.test(h))continue
  const u=h.split('#')[0],target=u.startsWith('/zh-cn/')?'docs'+u+'.md':u.startsWith('/labs/')?'docs/public'+u:null
  assert.ok(target&&fs.existsSync(target),'Missing '+h);links++
 }
 pages.push({file,id:data.id,sections:8,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')})
}
const old=['models/seed-oss','course/09-modern-architectures/mixture-of-experts','course/11-reinforcement/reasoning-model-pipeline','course/15-applications/limited-tools','course/17-independent-research/writing-research-reports']
let added=0
for(const p of old){const a=matter(fs.readFileSync(D+'before/docs/zh-cn/'+p+'.md','utf8')),b=matter(fs.readFileSync('docs/zh-cn/'+p+'.md','utf8'));assert.equal(a.content,b.content);assert.deepEqual(b.data.related.slice(0,a.data.related.length),a.data.related);added+=b.data.related.length-a.data.related.length}
const counts={};for(const x of catalog)counts[x.kind]=(counts[x.kind]||0)+1
assert.equal(catalog.length,382);assert.equal(counts.navigation,7)
const out={passed:true,content:375,navigation:7,counts,pages,strict_formulas:formulas,local_links:links,old_prose_preserved:5,related_links_added:added,new_papers_read:0,new_datawhale_read:0}
fs.writeFileSync(D+'content-check.json',JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(out)
