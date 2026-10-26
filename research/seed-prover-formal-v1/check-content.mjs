import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import crypto from 'node:crypto';
import matter from 'gray-matter';import katex from 'katex';
const D='research/seed-prover-formal-v1/',files=['models/seed-formal-math','papers/seed-prover','papers/seed-prover-15'];
const known=new Map();let total=0;
function walk(dir){for(const e of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,e.name);if(e.isDirectory())walk(p);else if(p.endsWith('.md')){total++;const {data}=matter(fs.readFileSync(p,'utf8'));if(data.id){assert(!known.has(data.id),data.id);known.set(data.id,data)}}}}
walk('docs/zh-cn');assert.equal(total,393);
let formulas=0,links=0,answers=0;const pages=[];
for(const slug of files){const file='docs/zh-cn/'+slug+'.md',raw=fs.readFileSync(file),{data,content}=matter(raw.toString('utf8'));
 assert.equal((content.match(/<details class="check-question">/g)||[]).length,6);answers+=6;
 for(const id of [...data.related,...data.prerequisites.map(x=>x.id)])assert(known.has(id),id);
 for(const p of data.prerequisites)assert.equal(p.title,known.get(p.id).title,'prerequisite title');
 assert(!/\uFFFD|TODO|未在本机|候选稿|私有备份/.test(content));
 const prose=content.replace(/```[\s\S]*?```/g,'');for(const m of [...prose.matchAll(/\$\$([\s\S]*?)\$\$/g),...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)]){katex.renderToString(m[1],{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){const href=m[1];if(/^(https?:|#)/.test(href))continue;
  const url=href.split('#')[0],target=url.startsWith('/zh-cn/')?'docs'+url+'.md':'docs/public'+url;assert(fs.existsSync(target),href);links++}
 pages.push({file,id:data.id,sections:(content.match(/^## /gm)||[]).length,answers:6,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
assert(fs.readFileSync('docs/zh-cn/papers/seed-prover.md','utf8').includes('<div id="proof-budget">\n\n<ProofBudgetLab />\n\n</div>'));
assert(fs.readFileSync('docs/zh-cn/papers/seed-prover-15.md','utf8').includes('<div id="proof-dependencies">\n\n<ProofDependencyLab />\n\n</div>'));
const kinds={};for(const d of known.values())if(d.kind)kinds[d.kind]=(kinds[d.kind]??0)+1;
const result={passed:true,pages,strict_formulas:formulas,local_links:links,answers,markdown_files:total,kinds,formal_integration:true,new_reading_credit:0};
fs.writeFileSync(D+(process.argv[2]??'content-check.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result,null,2));
