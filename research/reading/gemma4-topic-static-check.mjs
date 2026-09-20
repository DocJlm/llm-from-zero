import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const folder=path.join(root,'research/reading/gemma4-topic-drafts');
const pages=[];
const md=new MarkdownIt({html:true});
for(const file of ['model.md','paper.md','lab.md']) {
  const absolute=path.join(folder,file),raw=fs.readFileSync(absolute,'utf8');
  const {data,content}=matter(raw);
  const noCode=content.replace(/```[\s\S]*?```/g,'');
  const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
  for(const match of formulas) {
    const tex=match[1]??match[2];
    if(/(?<!\\)\b(?:operatorname|mathrm|mathbf|mathbb|sqrt|frac|tanh)\s*\{/.test(tex)) throw Error(`bare TeX command in ${file}: ${tex}`);
    katex.renderToString(tex,{throwOnError:true,strict:'error',displayMode:match[1]!==undefined});
  }
  const exercises=(content.match(/<details><summary>展开解答<\/summary>/g)||[]).length;
  if(exercises!==6 || (content.match(/<\/details>/g)||[]).length!==6) throw Error(`${file}: exercise count`);
  for(const match of content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)) {
    const target=path.join(root,'docs',match[1].slice(1)+'.md');
    const expected=['/zh-cn/models/gemma-4','/zh-cn/papers/gemma-4','/zh-cn/labs/gemma-4'];
    if(!fs.existsSync(target)&&!expected.includes(match[1])) throw Error(`missing ${target}`);
  }
  if(!md.render(content).includes('<details>')) throw Error('markdown rendering');
  pages.push({path:path.relative(root,absolute).replaceAll('\\','/'),id:data.id,order:data.order,
    exercises,mathExpressions:formulas.length,bytes:Buffer.byteLength(raw),sha256:crypto.createHash('sha256').update(raw).digest('hex')});
}
const output=path.join(root,'research/reading/gemma4-topic-static-check.json');
const record=JSON.stringify({allPassed:true,scope:'Three drafts only; no shared catalog/build/browser',pages},null,2)+'\n';
if(fs.existsSync(output)) {
  if(fs.readFileSync(output,'utf8')!==record) throw Error('Existing static record no longer matches; preserve it and review draft changes.');
} else fs.writeFileSync(output,record,{flag:'wx'});
console.log(JSON.stringify(pages,null,2));
