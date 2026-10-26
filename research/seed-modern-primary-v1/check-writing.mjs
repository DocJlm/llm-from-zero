import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import matter from 'gray-matter';
import katex from 'katex';
const D='research/seed-modern-primary-v1';
const files=['candidates/model-seed-adaptive-agent.md','candidates/paper-seed-adaptive-agent.md','experiment-design.md','mathematical-notes.md'];
let formulas=0,links=0; const records=[];
for(const rel of files){
  const file=path.join(D,rel),raw=fs.readFileSync(file),{data,content}=matter(raw.toString());
  const sections=(content.match(/^## /gm)||[]).length;
  assert.equal(sections,rel==='mathematical-notes.md'?5:8,file);
  const answers=(content.match(/<details class="check-question">/g)||[]).length;
  assert.equal(answers,rel.startsWith('candidates/')?6:0);
  assert.equal((content.match(/^# /gm)||[]).length,1); assert.ok(!content.includes('\uFFFD'));
  if(rel.startsWith('candidates/'))assert.ok(data.title&&data.description);
  const prose=content.replace(/```[\s\S]*?```/g,'');
  const display=[...prose.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]);
  const inline=[...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)].map(m=>m[1]);
  for(const formula of [...display,...inline]){katex.renderToString(formula,{throwOnError:true,strict:'error'});formulas++;}
  for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
    const target=m[1]; if(target.startsWith('https://'))continue;
    const p=target.startsWith('/zh-cn/')?'docs'+target+'.md':path.resolve(path.dirname(file),target);
    assert.ok(fs.existsSync(p),target); links++;
  }
  records.push({path:file.replaceAll('\\','/'),bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),sections,answers,formulas:display.length+inline.length});
}
assert.ok(fs.readFileSync('.references/seed-modern-primary-v1/pages/livecodebench-pro-v1.html','utf8').includes('id="S7.SS2"'));
const result={passed:true,records,strict_formulas:formulas,local_links:links,cached_primary_external_anchors:1,candidate_pages:2,candidate_answers:12,experiment_design_sections:8,formal_integration:false};
fs.writeFileSync(D+'/writing-check-v1.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'}); console.log(result);
