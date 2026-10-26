import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import matter from 'gray-matter';
import katex from 'katex';
const D='research/seed-prover-companion-v1/';
const mapping={
 '/zh-cn/models/seed-formal-math':D+'candidates/seed-formal-math.md',
 '/zh-cn/papers/seed-prover':D+'candidates/seed-prover.md',
 '/zh-cn/papers/seed-prover-15':D+'candidates/seed-prover-15.md'
};
const known=new Set();
function visit(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){
 const p=path.join(dir,e.name);if(e.isDirectory())visit(p);else if(p.endsWith('.md')){
 const {data}=matter(fs.readFileSync(p,'utf8'));if(data.id)known.add(data.id);
 }}}
visit('docs/zh-cn');
for(const file of Object.values(mapping)){const {data}=matter(fs.readFileSync(file,'utf8'));assert(!known.has(data.id));known.add(data.id);}
let formulas=0,links=0;const pages=[];
for(const [route,file] of Object.entries(mapping)){
 const raw=fs.readFileSync(file);const {data,content}=matter(raw.toString('utf8'));
 assert.equal((content.match(/<details(?: class="check-question")?>/g)||[]).length,6);
 assert.equal((content.match(/<\/details>/g)||[]).length,6);
 assert(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content));
 for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert(known.has(id),id);
 for(const p of data.prerequisites)assert(mapping[p.link]||fs.existsSync('docs'+p.link+'.md'),p.link);
 const prose=content.replace(/```[\s\S]*?```/g,'');
 for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){
  katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++;
 }
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const href=m[1];if(/^(https?:|#)/.test(href))continue;
  const u=href.split('#')[0];assert(mapping[u]||fs.existsSync('docs'+u+'.md'),href);links++;
 }
 pages.push({file,route,id:data.id,sections:(content.match(/^## /gm)||[]).length,answers:6,
             bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const result={passed:true,pages,strict_formulas:formulas,candidate_local_links:links,
             formal_integration:false,unique_paper_credit_added:0};
fs.writeFileSync(D+'content-check.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
