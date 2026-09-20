// Assigned drafts only; does not modify docs or shared catalog/build.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import katex from 'katex';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const specs = [
  ['model', 'models/gemma-history', 'model-gemma-history', 113],
  ['paper-gemma-1', 'papers/gemma-1', 'paper-gemma-1', 115],
  ['paper-gemma-2', 'papers/gemma-2', 'paper-gemma-2', 116],
  ['paper-gemma-3', 'papers/gemma-3', 'paper-gemma-3', 117],
  ['lab', 'labs/gemma-history', 'lab-gemma-history', 115],
];
const walk = dir => fs.readdirSync(dir, {withFileTypes:true}).flatMap(e => e.isDirectory() ? walk(path.join(dir,e.name)) : [path.join(dir,e.name)]);
const known = new Map();
for (const f of walk(path.join(root,'docs/zh-cn')).filter(f=>f.endsWith('.md'))) {
  const {data} = matter(fs.readFileSync(f,'utf8'));
  if (data.id) known.set(data.id,'/'+path.relative(path.join(root,'docs'),f).split(path.sep).join('/').replace(/\.md$/,''));
}
const virtual = new Set();
for (const [,target,id] of specs) { known.set(id,`/zh-cn/${target}`); virtual.add(`/zh-cn/${target}`); }
const missing = /(?<!\\)\b(?:operatorname|mathbb|mathrm|mathcal|mathbf|mathit|text|frac|sqrt|begin|end|widetilde|overline|underbrace)\s*\{/g;
const pages = [];
for (const [name,target,id,order] of specs) {
  const relative = `research/reading/gemma-history-drafts/${name}.md`;
  const source = fs.readFileSync(path.join(root,relative),'utf8');
  const {data,content} = matter(source);
  if (data.id!==id || data.order!==order) throw Error(`ID/order mismatch ${relative}`);
  for (const pattern of [/<details>/g, /<\/details>/g, /<summary>展开解答<\/summary>/g]) if ((content.match(pattern)||[]).length!==6) throw Error(`Expected six folded answers ${relative}`);
  for (const item of data.related||[]) if (!known.has(item)) throw Error(`Unknown ID ${item}`);
  for (const p of data.prerequisites||[]) if (known.get(p.id)!==p.link) throw Error(`Prerequisite mismatch ${p.id} ${p.link}`);
  const links = [...content.matchAll(/\]\(([^)]+)\)/g)].map(m=>m[1]);
  for (const p of data.prerequisites||[]) links.push(p.link);
  for (const link of links) {
    if (/^(https?:|#)/.test(link)) continue;
    const clean=link.split('#')[0];
    const resolved=clean.startsWith('/')?clean:path.posix.normalize(`/zh-cn/${path.posix.dirname(target)}/${clean}`);
    if (!virtual.has(resolved) && !fs.existsSync(path.join(root,'docs',resolved+'.md'))) throw Error(`Missing link ${link}`);
  }
  let count=0;
  const check=(formula,displayMode)=>{ missing.lastIndex=0; if(missing.test(formula)) throw Error(`Missing math backslash ${relative}: ${formula}`); katex.renderToString(formula.trim(),{displayMode,throwOnError:true,strict:'error'}); count++; };
  let prose=content.replace(/```[\s\S]*?```/g,'');
  prose=prose.replace(/\$\$([\s\S]*?)\$\$/g,(_,f)=>{check(f,true);return '';});
  for (const [,f] of prose.matchAll(/(?<!\\)\$([^\n$]+)(?<!\\)\$/g)) check(f,false);
  pages.push({path:relative,intendedPath:`docs/zh-cn/${target}.md`,id,order,exercises:6,mathExpressions:count,bytes:Buffer.byteLength(source),sha256:crypto.createHash('sha256').update(source).digest('hex')});
}
const result={allPassed:true,scope:'Five assigned drafts: metadata, actual known prerequisite IDs/paths, links, six folded answers each, KaTeX plus missing-backslash checks. No shared build/browser/mobile QA.',pages};
fs.writeFileSync(path.join(root,'research/reading/gemma-history-topic-static-check.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result,null,2));
