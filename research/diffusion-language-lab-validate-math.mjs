import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const require = createRequire(import.meta.url);
const katex = require('katex');
const file = new URL('./reading/diffusion-language-drafts/diffusion-language-models.md', import.meta.url);
const raw = readFileSync(file,'utf8');
let content = raw.replace(/^---[\s\S]*?---/,'').replace(/```[^\n]*\n[\s\S]*?```/g,'');
let display=0, inline=0;
function validate(expression, displayMode) {
  if (/(?<!\\)\b(?:quad|qquad)\b/.test(expression)) throw new Error('Bare quad/qquad in math');
  katex.renderToString(expression.trim(),{displayMode,throwOnError:true,strict:'error'});
}
content=content.replace(/\$\$([\s\S]*?)\$\$/g,(_,expression)=>{validate(expression,true);display++;return '';});
content=content.replace(/(?<!\\)\$([^\n$]*?)(?<!\\)\$/g,(_,expression)=>{validate(expression,false);inline++;return '';});
if (/(?<!\\)\$/.test(content)) throw new Error('Unmatched math delimiter');
const answers=[...raw.matchAll(/^::: details 解答$/gm)].length;
if (answers!==6 || [...raw.matchAll(/^### [1-6]\. /gm)].length!==6) throw new Error('Six answers required');
console.log(JSON.stringify({passed:true,display,inline,answers,
  chapter_sha256:createHash('sha256').update(raw).digest('hex'),
  scope:'KaTeX syntax, bare spacing-command check and answer structure; no website/mobile acceptance'},null,2));
