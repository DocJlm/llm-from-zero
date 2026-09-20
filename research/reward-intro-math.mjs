import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const require = createRequire(import.meta.url);
const katex = require('katex');
const file = new URL('./reading/preference-drafts/preferences-and-reward-models.md', import.meta.url);
const out = new URL('./reading/reward-intro-math.json', import.meta.url);
const raw = readFileSync(file,'utf8');
let content = raw.replace(/^---[\s\S]*?---/,'').replace(/```[^\n]*\n[\s\S]*?```/g,'');
let display=0, inline=0;
function validate(expression, displayMode) {
  if (/(?<!\\)\b(?:quad|qquad)\b/.test(expression)) throw new Error('Bare spacing command');
  katex.renderToString(expression.trim(),{displayMode,throwOnError:true,strict:'error'});
}
content=content.replace(/\$\$([\s\S]*?)\$\$/g,(_,expression)=>{validate(expression,true);display++;return '';});
content=content.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g,(_,expression)=>{validate(expression,false);inline++;return '';});
if (/(?<!\\)\$/.test(content)) throw new Error('Unmatched math delimiter');
const answers=[...raw.matchAll(/<summary>查看解答<\/summary>/g)].length;
if (answers!==6 || [...raw.matchAll(/<\/details>/g)].length!==6) throw new Error('Six complete answers required');
const report={passed:true,display,inline,answers,
  chapter_sha256:createHash('sha256').update(raw).digest('hex'),
  scope:'KaTeX syntax, spacing commands and answer structure; no website/mobile acceptance'};
const encoded=JSON.stringify(report,null,2)+'\n';
if(existsSync(out)) {
  if(readFileSync(out,'utf8')!==encoded) throw new Error('Existing math record differs; preserve it.');
} else writeFileSync(out,encoded,'utf8');
console.log(encoded);
