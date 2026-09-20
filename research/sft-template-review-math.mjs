import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const require = createRequire(import.meta.url);
const katex = require('katex');
const raw = readFileSync(new URL('./reading/sft-drafts/chat-templates-and-labels.md',import.meta.url),'utf8');
let content=raw.replace(/^---[\s\S]*?---/,'').replace(/```[^\n]*\n[\s\S]*?```/g,'');
let display=0,inline=0;
const validate=(math,displayMode)=>{
  if (/(?<!\\)\b(?:quad|qquad)\b/.test(math)) throw new Error('Unescaped math spacing command');
  katex.renderToString(math.trim(),{displayMode,throwOnError:true,strict:'error'});
};
content=content.replace(/\$\$([\s\S]*?)\$\$/g,(_,math)=>{validate(math,true);display++;return '';});
content=content.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g,(_,math)=>{validate(math,false);inline++;return '';});
if (/(?<!\\)\$/.test(content)) throw new Error('Unmatched math delimiter');
const summaries=[...raw.matchAll(/<summary>([\s\S]*?)<\/summary>/g)].map(x=>x[1]);
if(summaries.length!==6 || summaries.some((s,i)=>!s.startsWith(`${i+1}.`))) throw new Error('Six numbered answers expected');
const output=new URL('./reading/sft-template-review-math.json',import.meta.url);
if(existsSync(output))throw new Error('Existing review result');
const report={status:'passed',chapter_sha256:createHash('sha256').update(raw).digest('hex'),display,inline,answers:summaries.length,
scope:'Independent syntax/structure check, not site/mobile rendering acceptance'};
writeFileSync(output,JSON.stringify(report,null,2)+'\n','utf8');
console.log(JSON.stringify(report));
