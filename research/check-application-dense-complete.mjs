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

const out = process.argv[2];
assert(out&&!fs.existsSync(out),'Provide a fresh report path');
const file='research/reading/application-dense-course-candidate.md';
const bytes=fs.readFileSync(file),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(bytes.toString('utf8'));
const catalog=collectPages(),byId=new Map(catalog.map(p=>[p.id,p]));
assert.equal(data.id,'course-retrieval-vectors');
assert.equal(data.order,1507);
assert(!byId.has(data.id),'Candidate is not integrated by this check');
assert(fs.existsSync(data.code));
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id));
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
for(const pattern of [/^### 练习\d：/gm,/<details>/g,/<\/details>/g,/<summary>展开完整解答<\/summary>/g])
  assert.equal((content.match(pattern)??[]).length,6);
assert(!content.includes('<!-- insert-'));
assert.equal((content.match(/^```/gm)??[]).length%2,0);
const noCode=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`\n]*`/g,'');
const formulas=[...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const match of formulas) katex.renderToString(match[1]??match[2],{
  strict:'error',throwOnError:true,displayMode:match[1]!==undefined});
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const html=md.render(content),tokens=md.parse(content,{});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
assert.equal((html.match(/<h1>/g)??[]).length,1);
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of links) assert(catalog.some(p=>p.link===link),link);
const evidence=read('research/reading/application-dense-chapter-evidence.json');
const reportBytes=fs.readFileSync(evidence.source_report.path);
assert.equal(hash(reportBytes),evidence.source_report.sha256);
const report=JSON.parse(reportBytes),base=path.dirname(evidence.source_report.path);
const manifest=new Map(report.artifacts.map(r=>[r.path,r]));
for(const relative of evidence.verified_source_artifacts){
  const raw=fs.readFileSync(path.join(base,relative)),row=manifest.get(relative);
  assert.equal(raw.length,row.bytes);assert.equal(hash(raw),row.sha256);
}
function after(marker,type){
  const i=tokens.findIndex(t=>t.type==='html_block'&&t.content.trim()===marker);
  assert(i>=0,marker);assert.equal(tokens[i+1]?.type,'fence');assert.equal(tokens[i+1]?.info,type);
  return tokens[i+1].content;
}
for(const key of ['main_request','source_trace_projection','main_projection','no_support_projection']){
  assert.deepEqual(JSON.parse(after('<!-- actual-evidence:'+key+' -->','json')),evidence[key]);
}
const tableRows=evidence.profile_comparison.filter(r=>r.query_id==='Q04');
for(const row of tableRows) assert(content.includes('| '+row.profile+' | '+row.top_id+' | '+row.top_score.toFixed(6)+' | '+row.top_four.join(', ')+' |'));
assert.equal(tokens.filter(t=>t.type==='fence'&&t.info==='json').length,4);
const geometry=read('research/results/application-dense-geometry-v1.json');
for(const row of geometry.toy_losses) assert(content.includes(row.nll.toFixed(6)));
const scaled=[...[1,0]].map(x=>x*7);
const distance=v=>v.reduce((sum,x,i)=>sum+(scaled[i]-x)**2,0);
assert.deepEqual([[1,0],[10,2],[-1,0]].map(distance),[36,13,64]);
assert(content.includes('分别为36、13、64'));
assert.equal(1000000*512*4,2048000000);
const snippet=after('<!-- actual-snippet:read-saved-vector -->','python');
const executed=spawnSync(path.resolve('.venv/Scripts/python.exe'),['-X','utf8','-B','-c',snippet],
  {encoding:'utf8',timeout:15000,maxBuffer:1024*1024});
assert.ifError(executed.error);assert.equal(executed.status,0,executed.stderr);assert.equal(executed.stderr,'');
const shown=tokens.find(t=>t.type==='fence'&&t.info==='text'&&t.content.startsWith('T05\n'));
assert.equal(shown?.content,executed.stdout.replace(/\r\n/g,'\n'));
const preparation=read('research/application-dense-model-preparation-validation.json');
assert.equal(preparation.status,'preparation_checks_passed');
assert.equal(hash(fs.readFileSync('labs/89-retrieval-vectors/prepare_model.py')),preparation.helper_sha256);
assert.equal(hash(fs.readFileSync('labs/89-retrieval-vectors/README.md')),preparation.README_sha256);
assert.equal(preparation.total_model_bytes,96377581);
const run=read('research/application-dense-run-v1.json');
assert.equal(run.returncode,0);
for(const source of run.sources.filter(s=>s.path.endsWith('.py'))) assert.equal(hash(fs.readFileSync(source.path)),source.sha256);
const result={allPassed:true,date:'2026-10-06',scope:'Complete candidate structure, KaTeX/Markdown, saved evidence projections, selected arithmetic, one read-only Python snippet, preparation and runtime-source identities. No model rerun, independent review, integration, build or browser claim.',
  file,bytes:bytes.length,sha256:hash(bytes),sections,solutions:6,formulas:formulas.length,
  displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
  codeBlocks:tokens.filter(t=>t.type==='fence').length,jsonBlocks:4,bodyLinks:links,
  sourceArtifactsVerified:evidence.verified_source_artifacts.length,
  readOnlySnippet:{exitCode:executed.status,stdout:executed.stdout,sourceSha256:hash(snippet)},
  otherPythonFragmentExecuted:false};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
