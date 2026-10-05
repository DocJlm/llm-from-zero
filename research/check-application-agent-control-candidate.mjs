import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import {katex as plugin} from '@mdit/plugin-katex';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
import {mermaidFences} from '../docs/.vitepress/mermaid-fence.mjs';
import {collectPages} from '../docs/.vitepress/content.mjs';

const out=process.argv[2]; assert(out&&!fs.existsSync(out));
const file=process.argv[3]??'research/reading/application-agent-control-course-candidate.md';
const formal=file.startsWith('docs/');
const bytes=fs.readFileSync(file),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(bytes.toString('utf8'));
assert.equal(data.id,'course-agent-control-loop'); assert.equal(data.order,1511);
const catalog=collectPages(),byId=new Map(catalog.map(p=>[p.id,p]));
assert.equal(byId.has(data.id),formal); assert.equal(catalog.length,formal?229:228);
for(const p of data.prerequisites) assert.equal(byId.get(p.id)?.link,p.link);
for(const id of data.related) assert(byId.has(id));
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of links) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)．/gm)].map(m=>Number(m[1]));
assert.deepEqual(sections,[1,2,3,4,5,6,7,8]);
const md=new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
md.use(mermaidFences);
const tokens=md.parse(content,{}),html=md.render(content);
const formulas=[...content.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for(const m of formulas) katex.renderToString(m[1]??m[2],{throwOnError:true,strict:'error',displayMode:m[1]!==undefined});
assert.equal((html.match(/class="katex"/g)??[]).length,formulas.length);
for(const [regex,count] of [[/<h1>/g,1],[/<details>/g,6],[/<summary>/g,6],[/<\/details>/g,6],[/<MermaidDiagram /g,1]])
  assert.equal((html.match(regex)??[]).length,count);
assert.deepEqual([...content.matchAll(/^### 练习(\d+)：/gm)].map(m=>Number(m[1])),[1,2,3,4,5,6]);
const fences=tokens.filter(t=>t.type==='fence');
assert.deepEqual(fences.map(t=>t.info),['json','mermaid','json','json','powershell','python','text']);
const lab='labs/93-agent-control/';
for(const [fenceIndex,path] of [[0,'raw/S01/d01.txt'],[2,'raw/S12/d02.txt'],[3,'raw/S48/d02.txt']])
  assert.deepEqual(JSON.parse(fences[fenceIndex].content),read(lab+path),path);
assert.equal(fences[1].content.trim().split('\n')[0],'flowchart TD');
const reportPath=lab+'results/reference-v1/report.json',report=read(reportPath);
assert.equal(hash(fs.readFileSync(reportPath)),'e3989669239c5e2254931aa3eec8b2dd2d990471dd8e460a31917b69d1147012');
assert.equal(report.runs.length,70); assert.equal(report.artifacts.length,639);
assert.deepEqual(report.author_review_summary,{applied:24,accepted:19,not_accepted:5,not_scored:46,
  scope:'Authored semantic judgments, no model quality estimate.'});
assert.equal(report.invalid_diagnostics.matches_design,20);
const actual=sid=>read(lab+'results/reference-v1/runs/'+sid+'/run.json');
for(const [origin,label] of [['authored_replay','67个作者场景'],['code_workflow','3个固定代码流程']]) {
  const c=report.groups[origin].counter_totals;
  const keys=['decisions_started','tool_attempts_started','tool_body_calls','tool_body_returns',
    'observations_accepted','retry_attempts_started','replays','model_requests_started'];
  const row='| '+label+' | '+keys.map(k=>c[k]).join(' | ')+' |';
  assert(content.includes(row),row);
}
const corpus=read(lab+'corpus.json');
for(const id of ['T01','T03','T05']) {
  const doc=corpus.documents.find(d=>d.doc_id===id);
  assert(content.includes('| '+id+' | '+doc.text+' |'));
}
const s13=actual('S13');
const descriptions=['进入适配层后、工具体前明确失败','同ID重播失败','新ID显式重试，读到T01','final机械通过'];
for(const [i,e] of s13.events.entries()) {
  const c=e.counters_after;
  const row='| '+(i+1)+' | '+descriptions[i]+' | '+[
    c.decisions_started,c.tool_attempts_started,c.tool_body_calls,
    c.retry_attempts_started,c.replays,c.consecutive_no_progress].join(' | ')+' |';
  assert(content.includes(row),row);
}
assert.deepEqual(actual('S01').requests.map(r=>r.message_identity.bytes),[4450,4825,5559]);
assert(content.includes('14834'));
assert.equal(4450+4825+5559,14834);
assert.equal(8*400+60*8*7/2,4880); assert.equal(400+7*60,820); assert.equal(8*512,4096);
const expectedOutput=['S12','S48','S67'].map(sid=>{
  const r=actual(sid),c=r.counters;
  return [sid,c.decisions_started,c.tool_attempts_started,c.tool_body_calls,c.observations_accepted,r.stop_reason,r.final_check].join(' ');
}).join('\n')+'\n';
assert.equal(fences[6].content,expectedOutput);
assert(fences[4].content.includes('labs/93-agent-control/replay.py --output labs/93-agent-control/results/my-run'));
assert(fences[5].content.includes('read_text(encoding="utf-8")'));
const freeze=read('research/application-agent-control-lab-freeze.json');
assert.equal(freeze.files.length,179);
for(const spec of freeze.files.concat(freeze.source_bindings)) {
  const b=fs.readFileSync(spec.path); assert.equal(b.length,spec.bytes); assert.equal(hash(b),spec.sha256);
}
for(const spec of report.artifacts) {
  const b=fs.readFileSync(lab+'results/reference-v1/'+spec.path);
  assert.equal(b.length,spec.bytes); assert.equal(hash(b),spec.sha256);
}
let sourceIdentities=0;
for(const name of ['source','code','datawhale']) {
  const ledger=read('research/reading/application-agent-control-'+name+'-ledger.json');
  for(const spec of ledger.entries) {
    const b=fs.readFileSync(spec.path); assert.equal(hash(b),spec.sha256); sourceIdentities++;
  }
}
const design=read(lab+'generation-design.json');
assert.equal(design.tasks.length*design.conditions.length*design.seeds.length,6);
assert.equal(design.token_contract.operating_window,8192);
assert.equal(design.token_contract.input_cap,7680);
assert.equal(design.token_contract.aggregate_generated_token_cap,4096);
assert.equal(design.live_budget_overrides.run_deadline_ms,1800000);
assert.equal(design.live_time_contract.per_model_request_wall_cap_ms,300000);
const result={allPassed:true,date:'2026-10-06',stage:formal?'full_formal':'full_candidate',
  file,bytes:bytes.length,sha256:hash(bytes),sections,formulas:formulas.length,
  displayFormulas:formulas.filter(m=>m[1]!==undefined).length,
  tables:(html.match(/<table>/g)??[]).length,codeBlocks:fences.length,
  mermaidSources:1,mermaidRenderedInBrowser:false,solutions:6,bodyLinks:links,
  sourceIdentitiesChecked:sourceIdentities,labFrozenFiles:179,labArtifactsVerified:639,
  labReport:{path:reportPath,sha256:hash(fs.readFileSync(reportPath))},
  scope:'Full metadata/links/Markdown/KaTeX/six answers, Mermaid fence wiring only; original proposal JSON, saved counter tables, arithmetic and byte totals, source/freeze/artifact identities, declared model budgets. Reader Python execution checked separately. Not independent review, full semantic audit, Mermaid browser rendering, model performance or publication.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
