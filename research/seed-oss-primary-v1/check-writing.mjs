import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import crypto from 'node:crypto';import matter from 'gray-matter';import katex from 'katex';
const D='research/seed-oss-primary-v1',files=['candidates/model-seed-oss.md','candidates/paper-seed-oss.md','experiment-design.md'];let formulas=0,links=0;const records=[];
for(const rel of files){
 const file=path.join(D,rel),raw=fs.readFileSync(file),{data,content}=matter(raw.toString());
 assert.equal((content.match(/^## /gm)||[]).length,8,file);
 const answers=(content.match(/<details class="check-question">/g)||[]).length;
 assert.equal(answers,rel.startsWith('candidates/')?6:0);
 assert.equal((content.match(/^# /gm)||[]).length,1);assert.ok(!content.includes('\uFFFD'));
 if(rel.startsWith('candidates/'))assert.ok(data.title&&data.description);
 const prose=content.replace(/```[\s\S]*?```/g,''),display=[...prose.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]);
 const inline=[...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)].map(m=>m[1]);
 for(const formula of [...display,...inline]){katex.renderToString(formula,{throwOnError:true,strict:'error'});formulas++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const target=m[1];if(target.startsWith('https://')){
   if(target.includes('ByteDance-Seed/seed-oss/blob/'))assert.ok(target.includes('/98e12be7c784c46ea98a4f816babb09965899ae0/'));
   if(target.includes('huggingface.co/ByteDance-Seed/'))assert.ok(target.includes('/497f1dca95ebdec98e41d517b9f060ee753c902f'));
   continue;
  }
  const p=target.startsWith('/zh-cn/')?'docs'+target+'.md':path.resolve(path.dirname(file),target);
  assert.ok(fs.existsSync(p),target);links++;
 }
 records.push({path:file.replaceAll('\\','/'),bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),sections:8,answers,formulas:display.length+inline.length});
}
const result={passed:true,records,strict_formulas:formulas,local_links:links,candidate_pages:2,candidate_answers:12,experiment_design_sections:8,formal_integration:false};
fs.writeFileSync(D+'/writing-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result);
