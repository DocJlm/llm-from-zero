import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const output = process.argv[2];
assert(output && !fs.existsSync(output), 'Provide a fresh report path');
const file = 'research/reading/application-sparse-course-candidate.md';
const raw = fs.readFileSync(file);
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const read = name => JSON.parse(fs.readFileSync(name));
const {data, content} = matter(raw.toString('utf8'));
const catalog = new Map(collectPages().map(page=>[page.id,page]));
assert.equal(data.id,'course-lexical-retrieval');
assert.equal(data.order,1506);
assert(!catalog.has(data.id), 'Complete candidate is not yet integrated');
assert(fs.existsSync(data.code));
for (const item of data.prerequisites) assert.equal(catalog.get(item.id)?.link,item.link);
for (const id of data.related) assert(catalog.has(id));
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(match=>Number(match[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
for (const pattern of [/^### 练习\d：/gm, /<details>/g, /<\/details>/g, /<summary>展开完整解答<\/summary>/g]) {
  assert.equal((content.match(pattern)??[]).length,6);
}
const stripped = content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas = [...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const match of formulas) katex.renderToString(match[1]??match[2],{
  strict:'error',throwOnError:true,displayMode:match[1]!==undefined,
});
const md = new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html = md.render(content);
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const tokens = md.parse(content,{});
const fences = tokens.filter(token=>token.type==='fence');
const jsonBlocks = fences.filter(token=>token.info==='json');
const values = jsonBlocks.map(token=>JSON.parse(token.content));
assert.equal(values.length,6);
assert.deepEqual(values[0],['学习率','参数','更新','次数','初值','说明']);
const coordinateText = 'GPU-2 学习率0.1';
for (const row of values[1]) assert.equal([...coordinateText].slice(row.start,row.end).join(''),row.surface);
const base = 'labs/88-lexical-retrieval/results/reference-v1';
const validation = read('research/application-sparse-lab-validation.json');
assert(validation.all_passed);
for (const record of [validation.test_report,validation.cli_report]) {
  const bytes=fs.readFileSync(record.path);
  assert.equal(bytes.length,record.bytes);
  assert.equal(hash(bytes),record.sha256);
}
const tests = read(validation.test_report.path);
assert.equal(tests.exit_code,0);
for (const record of tests.identities) {
  const bytes=fs.readFileSync(record.path);
  assert.equal(bytes.length,record.bytes);
  assert.equal(hash(bytes),record.sha256);
}
const report = read(base+'/report.json');
const savedManifest = new Map(report.artifacts.map(row=>[row.path,row]));
const inspected = new Set();
function saved(relative) {
  const bytes=fs.readFileSync(base+'/'+relative), record=savedManifest.get(relative);
  assert(record,relative);
  assert.equal(bytes.length,record.bytes);
  assert.equal(hash(bytes),record.sha256);
  inspected.add(relative);
  return JSON.parse(bytes);
}
const main = saved('toy/main/response.json'), mainView=saved('toy/main/view.json');
assert.deepEqual(values[2],mainView.postings);
const evidence = read('research/reading/application-sparse-chapter-evidence.json');
assert.equal(hash(fs.readFileSync(evidence.source_report.path)),evidence.source_report.sha256);
function fencedAfter(marker, type) {
  const position=tokens.findIndex(token=>token.type==='html_block'&&token.content.trim()===marker);
  assert(position>=0,marker);
  assert.equal(tokens[position+1]?.type,'fence');
  assert.equal(tokens[position+1]?.info,type);
  return tokens[position+1].content;
}
for (const [marker,actual] of Object.entries({
  'main-scoring':mainView.descriptor.scoring,'main-request':main.request,'main-d1-complete':main.ranked[0],
})) assert.deepEqual(JSON.parse(fencedAfter('<!-- actual-evidence:'+marker+' -->','json')),actual);
assert.deepEqual(evidence.main_request,main.request);
assert.deepEqual(evidence.main_d1_complete,main.ranked[0]);
function tableAfter(marker) {
  const after=content.split(marker)[1];
  assert(after,marker);
  const lines=after.trimStart().split('\n');
  const end=lines.findIndex(line=>line.trim()==='');
  return lines.slice(0,end<0?lines.length:end).slice(2).map(line=>line.split('|').slice(1,-1).map(cell=>cell.trim()));
}
const fixed = n => n.toFixed(6);
assert.deepEqual(tableAfter('<!-- actual-table:main-scores -->'),main.ranked.map(row=>[
  row.doc_id,...row.contributions.map(c=>fixed(c.contribution)),fixed(row.score),
]));
const s3=saved('lab87/S3-learner/response.json'), s3View=saved('lab87/S3-learner/view.json');
assert.deepEqual(tableAfter('<!-- actual-table:s3-scores -->'),s3.ranked.map(row=>[
  row.provenance.body.source.doc_id,String(row.length),String(row.contributions[0].tf),fixed(row.score),
]));
assert.deepEqual([s3View.statistics.N,s3View.statistics.total_length],[17,598]);
const visibleNames=['private-before-learner','private-after-learner','private-before-teacher','private-after-teacher'];
const labels=['learner修改前','learner修改后','teacher修改前','teacher修改后'];
const visible=visibleNames.map(name=>({view:saved('toy/'+name+'/view.json'),response:saved('toy/'+name+'/response.json')}));
assert.deepEqual(tableAfter('<!-- actual-table:visible-updates -->'),visible.map(({view,response},i)=>[
  labels[i],String(view.statistics.N),fixed(view.statistics.average_length),String(view.statistics.df['更新']),
  response.ranked.map(row=>row.doc_id+' '+fixed(row.score)).join('；'),
]));
assert.equal(visible[0].view.descriptor.policy_id,visible[1].view.descriptor.policy_id);
assert.notEqual(visible[0].view.descriptor.index_id,visible[1].view.descriptor.index_id);
const parameterCases=['length-default','length-b-zero','length-b-one','length-k1-zero'];
assert.deepEqual(tableAfter('<!-- actual-table:length-parameters -->'),parameterCases.map(name=>{
  const view=saved('toy/'+name+'/view.json'), response=saved('toy/'+name+'/response.json');
  const scores=new Map(response.ranked.map(row=>[row.doc_id,row.score]));
  return [String(view.descriptor.scoring.k1),String(view.descriptor.scoring.b),fixed(scores.get('A-long')),
          fixed(scores.get('B-short')),response.ranked.map(row=>row.doc_id).join('、')];
}));
assert.deepEqual(tableAfter('<!-- authored-table:idf-comparison -->'),evidence.authored_idf_comparison.map(row=>[
  String(row.df),fixed(row.classic),fixed(row.positive),fixed(row.rsj),
]));
const prior=read('research/application-sparse-draft-static-v1.json');
const python=fences.filter(token=>token.info==='python');
assert.equal(python.length,2);
assert.equal(hash(Buffer.from(python[0].content)),prior.pythonSnippet.sourceSha256);
assert(fences.some(token=>token.info==='text'&&token.content===prior.pythonSnippet.stdout));
const snippet=fencedAfter('<!-- saved-artifact-check:lexical-scores -->','python');
const run=spawnSync(path.resolve('.venv/Scripts/python.exe'),['-X','utf8','-B','-c',snippet],{
  encoding:'utf8',timeout:10000,
});
assert.ifError(run.error);
assert.equal(run.status,0,run.stderr);
assert.equal(run.stderr,'');
const stdout=run.stdout.replace(/\r\n/g,'\n');
assert.equal(stdout,'D1 1.215584\nD2 1.133093\nD4 0.313874\n');
assert(fences.some(token=>token.info==='text'&&token.content===stdout));
let internalLinks=0;
for (const match of stripped.matchAll(/(?<!!)\]\(([^\s)]+)\)/g)) {
  const href=match[1];
  if (/^(https?:|mailto:|#)/.test(href)) continue;
  const clean=decodeURIComponent(href.split('#')[0].split('?')[0]);
  let target=clean.startsWith('/')?path.join('docs',clean):path.resolve('docs/zh-cn/course/15-applications',clean);
  if (!path.extname(target)) target+='.md';
  assert(fs.existsSync(target),'Missing link: '+href);
  internalLinks++;
}
const result={
  allPassed:true,date:'2026-10-05',
  scope:'Complete candidate metadata/Markdown/math, six solutions, exact selected saved objects and tables, inherited unchanged counting snippet, one actual read-only saved-result snippet. No Lab rerun, independent review, site build or browser verification.',
  file,bytes:raw.length,sha256:hash(raw),sections,solutions:6,
  formulas:formulas.length,displayFormulas:formulas.filter(match=>match[1]!==undefined).length,
  tables:(html.match(/<table>/g)??[]).length,codeBlocks:fences.length,jsonExamples:jsonBlocks.length,internalLinks,
  actualSavedObjectsEqual:3,actualTablesEqual:4,authoredFormulaTableEqual:true,
  savedFilesVerified:[...inspected].sort(),
  inheritedCountingSnippetSha256:prior.pythonSnippet.sourceSha256,
  readOnlySnippet:{sha256:hash(Buffer.from(snippet)),exitCode:run.status,stdout,stderr:run.stderr},
};
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
