import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const docs=path.join(root,'docs');
const names=['request-lifecycle','prefill-and-decode','kv-cache','cache-allocation','serving-schedule'].map(n=>'course/13-inference-deployment/'+n);
const candidates=['inference-request-lifecycle','inference-prefill-decode','inference-kv-cache','inference-cache-allocation','inference-serving-schedule'];
const isCandidate=process.argv.includes('--candidates');
const pages=[];
function walk(folder) {
  for(const entry of fs.readdirSync(folder,{withFileTypes:true})) {
    const file=path.join(folder,entry.name);
    if(entry.isDirectory())walk(file);
    else if(entry.name.endsWith('.md')) {
      const raw=fs.readFileSync(file,'utf8');
      pages.push({file,raw,...matter(raw),link:'/'+path.relative(docs,file).replaceAll('\\','/').replace(/\.md$/,'')});
    }
  }
}
walk(path.join(docs,'zh-cn'));
if(isCandidate)for(let i=0;i<names.length;i++){const file=path.join(root,'research/reading/'+candidates[i]+'-course-candidate.md');const raw=fs.readFileSync(file,'utf8');pages.push({file,raw,...matter(raw),link:'/zh-cn/'+names[i]});}
const byId=new Map();
for(const page of pages) {
  if(!page.data.id || byId.has(page.data.id))throw Error('Missing/duplicate id '+page.file);
  byId.set(page.data.id,page);
}
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const rows=[];
for(const name of names) {
  const page=pages.find(p=>p.link==='/zh-cn/'+name);
  if(!page)throw Error('Missing integrated article '+name);
  const {data,content}=page;
  for(const p of data.prerequisites??[])if(byId.get(p.id)?.link!==path.posix.normalize(path.posix.resolve(path.posix.dirname(page.link),p.link)))throw Error('Prerequisite mismatch '+p.id);
  for(const id of data.related??[])if(!byId.has(id))throw Error('Missing related '+id);
  if(data.kind==='paper' && (!data.originalTitle || !data.originalUrl))throw Error('Missing paper origin metadata '+name);
  const noCode=content.replace(/```[\s\S]*?```/g,'');
  if(/[\x00-\x08\x0B\x0C\x0E-\x1F\t]/.test(noCode))throw Error('Unexpected control character '+name);
  for(const match of content.matchAll(/!\[[^\]]*\]\(([^)]+)\)/g)){
    const href=match[1];
    if(href.startsWith('/images/')&&!fs.existsSync(path.join(docs,'public',href)))throw Error('Missing image '+href);
  }
  const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
  for(const formula of formulas) { if(/(?<![\\A-Za-z])q?quad\b/.test(formula[1]??formula[2])) throw Error('Literal spacing command '+name); }
  for(const formula of formulas)katex.renderToString(formula[1]??formula[2],{strict:'error',throwOnError:true,displayMode:formula[1]!==undefined});
  const html=md.render(content);
  const rendered=(html.match(/class="katex"/g)||[]).length;
  if(rendered!==formulas.length)throw Error(`Math not rendered: ${name} ${rendered}/${formulas.length}`);
  if((html.match(/<h1>/g)||[]).length!==1)throw Error('H1 count '+name);
  if((html.match(/<summary>展开(?:详解|解答)<\/summary>/g)||[]).length!==6 || (html.match(/<details>/g)||[]).length!==(html.match(/<\/details>/g)||[]).length)throw Error('Exercise count '+name);
  let localLinks=0;
  for(const match of noCode.matchAll(/(?<!!)\]\(([^\s)]+)(?:\s+"[^"]*")?\)/g)) {
    const href=match[1];
    if(/^(?:https?:|mailto:|#)/.test(href))continue;
    const clean=decodeURIComponent(href.split('#')[0].split('?')[0]);
    let target=clean.startsWith('/images/')?path.join(docs,'public',clean):clean.startsWith('/')?path.join(docs,clean):path.resolve(docs,'.'+path.posix.dirname(page.link),clean);
    if(!path.extname(target))target=clean.endsWith('/')?path.join(target,'index.md'):target+'.md';
    if(!fs.existsSync(target))throw Error(`Broken local link ${name} -> ${href} (${target})`);
    localLinks++;
  }
  rows.push({file:path.relative(root,page.file).replaceAll('\\','/'),id:data.id,order:data.order,
    formulas:rendered,exercises:6,localLinks,bytes:Buffer.byteLength(page.raw),sha256:crypto.createHash('sha256').update(page.raw).digest('hex')});
}
const visiting=new Set(),done=new Set();
function visit(id) {
  if(visiting.has(id))throw Error('Prerequisite cycle '+id);
  if(done.has(id))return;
  if(!byId.has(id))throw Error('Missing prerequisite '+id);
  visiting.add(id);
  for(const p of byId.get(id).data.prerequisites??[])visit(p.id);
  visiting.delete(id);done.add(id);
}
for(const id of byId.keys())visit(id);
const report={candidateMode:isCandidate,scope:'Inference opening five chapters: metadata, local links, prerequisite DAG, strict and rendered math, six exercise answers each. Candidate and browser acceptance are distinguished.',allPassed:true,rows};
if(!process.argv[2])throw Error('Pass fresh output file');
fs.writeFileSync(path.resolve(process.argv[2]),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(report,null,2));
