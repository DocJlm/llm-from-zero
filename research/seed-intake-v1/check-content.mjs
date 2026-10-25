import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import matter from 'gray-matter';import katex from 'katex';import crypto from 'node:crypto'
const D='research/seed-intake-v1',files=['candidates/model-seed-thinking.md','candidates/paper-seed-thinking.md','experiment-design.md'];let formulaCount=0,localLinks=0;const records=[]
for(const name of files){
 const file=path.join(D,name),raw=fs.readFileSync(file),content=matter(raw.toString('utf8')).content,sections=(content.match(/^## /gm)||[]).length
 assert.equal(sections,8,name);assert.ok(!content.includes('\uFFFD'));assert.ok(!raw.includes(Buffer.from('\r\n')))
 const answers=(content.match(/<details class="check-question">/g)||[]).length;assert.equal(answers,name.startsWith('candidates/')?6:0)
 const prose=content.replace(/```[\s\S]*?```/g,''),display=[...prose.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m=>m[1]),inline=[...prose.replace(/\$\$[\s\S]*?\$\$/g,'').matchAll(/\$([^$\n]+)\$/g)].map(m=>m[1])
 for(const formula of [...display,...inline]){katex.renderToString(formula,{throwOnError:true,strict:'error'});formulaCount++}
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  const link=m[1];if(link.startsWith('https://'))continue
  const p=link.startsWith('/zh-cn/')?'docs'+link+'.md':path.resolve(path.dirname(file),link);assert.ok(fs.existsSync(p),link);localLinks++
 }
 records.push({path:file.replaceAll('\\','/'),bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex'),sections,answers,display_formulas:display.length,inline_formulas:inline.length})
}
const result={passed:true,candidate_pages:2,candidate_answers:12,experiment_design_sections:8,strict_formulas:formulaCount,local_links:localLinks,records,formal_pages_added:0}
fs.writeFileSync(D+'/content-check.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(result)
