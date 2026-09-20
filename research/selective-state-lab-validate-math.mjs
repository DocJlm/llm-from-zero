import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const require = createRequire(import.meta.url);
const katex = require('katex');
const file = new URL('./reading/selective-state-drafts/selective-state-spaces.md', import.meta.url);
const raw = readFileSync(file,'utf8');
let content = raw.replace(/^---[\s\S]*?---/,'').replace(/```[^\n]*\n[\s\S]*?```/g,'');
let display=0,inline=0;
content=content.replace(/\$\$([\s\S]*?)\$\$/g,(_,expression)=>{
  katex.renderToString(expression.trim(),{displayMode:true,throwOnError:true,strict:'error'});
  display++; return '';
});
content=content.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g,(_,expression)=>{
  katex.renderToString(expression,{displayMode:false,throwOnError:true,strict:'error'});
  inline++; return '';
});
if (/(?<!\\)\$/.test(content)) throw new Error('Unmatched math delimiter');
const answers=[...raw.matchAll(/<details><summary>查看解答<\/summary>/g)].length;
if (answers!==6 || [...raw.matchAll(/^### [1-6]\. /gm)].length!==6) throw new Error('Six answers required');
console.log(JSON.stringify({passed:true,display,inline,answers,
  chapter_sha256:createHash('sha256').update(raw).digest('hex'),
  scope:'KaTeX syntax and answer structure only; no website/browser acceptance'},null,2));
