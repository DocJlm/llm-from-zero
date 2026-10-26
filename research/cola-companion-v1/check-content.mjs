import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import matter from 'gray-matter';
import katex from 'katex';

const D='research/cola-companion-v1/';
const mapping={
 '/zh-cn/models/seed-continuous':D+'candidates/model-seed-continuous.md',
 '/zh-cn/papers/cola':D+'candidates/paper-cola.md'
};
const knownIds=new Set();
function visit(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,e.name);if(e.isDirectory())visit(p);else if(p.endsWith('.md')){const x=matter(fs.readFileSync(p,'utf8')).data;if(x.id)knownIds.add(x.id);}}}
visit('docs/zh-cn');
for(const f of Object.values(mapping))knownIds.add(matter(fs.readFileSync(f,'utf8')).data.id);
let formulas=0,links=0,packageLinks=0;const pages=[];
for(const [route,file] of Object.entries(mapping)){
 const raw=fs.readFileSync(file),{data,content}=matter(raw.toString());
 assert.equal((content.match(/^## /gm)||[]).length,8);
 assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);
 assert.equal((content.match(/<\/details>/g)||[]).length,6);
 assert.ok(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content));
 for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert.ok(knownIds.has(id),id);
 const prose=content.replace(/```[\s\S]*?```/g,'');
 for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){
  katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++;
 }
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue;
  const u=href.split('#')[0],target=mapping[u]||(u.startsWith('/zh-cn/')?'docs'+u+'.md':null);
  assert.ok(target&&fs.existsSync(target),href);links++;
 }
 pages.push({file,planned_route:route,id:data.id,sections:8,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const P='labs/52-diffusion-language/cola-companion-v1/';
for(const name of ['README.md','CONTRACT.md','TRAINING_DESIGN.md','SOURCES.md','LICENSE.md']){
 const content=fs.readFileSync(P+name,'utf8');
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue;
  assert.ok(fs.existsSync(path.resolve(P,href)),href);packageLinks++;
 }
}
const result={passed:true,pages,strict_formulas:formulas,candidate_local_links:links,package_local_links:packageLinks,
 formal_integration:false,unique_paper_credit_added:0};
fs.writeFileSync(D+'content-check.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
