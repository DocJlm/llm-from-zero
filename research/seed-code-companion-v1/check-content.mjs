import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';
const D='research/seed-code-companion-v1/',mapping={
 '/zh-cn/models/seed-code':D+'candidates/model-seed-code.md',
 '/zh-cn/papers/seed-coder':D+'candidates/paper-seed-coder.md',
 '/zh-cn/papers/seed-diffusion':D+'candidates/paper-seed-diffusion.md'
};let formulas=0,links=0;const pages=[];const ids=new Set();
for(const [route,file] of Object.entries(mapping)){
 const raw=fs.readFileSync(file),{data,content}=matter(raw.toString());assert.ok(!ids.has(data.id));ids.add(data.id);
 assert.equal((content.match(/^## /gm)||[]).length,8);assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);
 assert.ok(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content));
 const prose=content.replace(/```[\s\S]*?```/g,'');
 for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++;}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue;
  const u=href.split('#')[0],target=mapping[u]||(u.startsWith('/zh-cn/')?'docs'+u+'.md':null);assert.ok(target&&fs.existsSync(target),href);links++;
 }
 pages.push({file,planned_route:route,id:data.id,sections:8,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const P='labs/34-data-pipeline/seed-code-companion-v1/';let packageLinks=0;
for(const name of ['README.md','SOURCES.md','LICENSE.md','EXPERIMENT_DESIGN.md','THIRD_PARTY_NOTICES.md']){
 const file=P+name,content=fs.readFileSync(file,'utf8');for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;assert.ok(fs.existsSync(path.resolve(P,href)),[file,href].join(':'));packageLinks++;}
}
const out={passed:true,pages,strict_formulas:formulas,local_candidate_links:links,package_local_links:packageLinks,formal_integration:false,new_full_paper_credit:0};
fs.writeFileSync(D+'content-check.json',JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(out);
