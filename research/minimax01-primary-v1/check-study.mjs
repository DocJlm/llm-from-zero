import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import MarkdownIt from 'markdown-it';import katex from 'katex';
const p='research/minimax01-primary-v1/paper-candidate.md',bytes=fs.readFileSync(p),s=bytes.toString('utf8');
if((s.match(/^## /gm)||[]).length!==8||(s.match(/<details>/g)||[]).length!==6||s.includes('\ufffd'))throw new Error('Candidate structure');
if(!new MarkdownIt({html:true}).render(s))throw new Error('Markdown render failed');
let formulas=0;for(const m of s.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
if(formulas!==2)throw new Error('Unexpected formula count');
const out='research/minimax01-primary-v1/static-study.json';
fs.writeFileSync(out,JSON.stringify({passed:true,path:p,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex'),sections:8,answers:6,strict_formulas:formulas,formal_integration:false},null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({candidate_passed:true,sections:8,answers:6,formulas}));
