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
const file=process.argv[3]??'research/reading/application-task-state-course-candidate.md';
const formal=file.startsWith('docs/');
const bytes=fs.readFileSync(file),hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>JSON.parse(fs.readFileSync(p));
const {data,content}=matter(bytes.toString('utf8'));
assert.equal(data.id,'course-task-state-and-memory'); assert.equal(data.order,1512);
const catalog=collectPages(),byId=new Map(catalog.map(p=>[p.id,p]));
assert.equal(byId.has(data.id),formal);
for(const p of data.prerequisites) {
  assert.equal(byId.get(p.id)?.link,p.link);
  assert.equal(byId.get(p.id)?.title,p.title);
}
for(const id of data.related) assert(byId.has(id),id);
const links=[...content.matchAll(/\]\((\/zh-cn\/[^)#]+)(?:#[^)]*)?\)/g)].map(m=>m[1]);
for(const link of links) assert(catalog.some(p=>p.link===link),link);
const sections=[...content.matchAll(/^## (\d+)[.．]/gm)].map(m=>Number(m[1]));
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
const jsonFences=fences.filter(t=>t.info==='json').map(t=>JSON.parse(t.content));
const lab='labs/94-task-state/';
assert.deepEqual(jsonFences.map(v=>Object.keys(v).includes('memory_id')?'memory':Object.keys(v).includes('citations')?'claim':'hypothetical_state'),
                 ['hypothetical_state','memory','claim']);
assert.deepEqual(jsonFences[1],read(lab+'memories.json')[0]);
const s02=read(lab+'results/reference-v2/scenarios/S02/result.json');
const s02Request=JSON.parse(Buffer.from(s02.diagnostic.artifacts[0].content_hex,'hex').toString('utf8'));
assert.deepEqual(jsonFences[2],s02Request.answer.claims[0]);
const mermaid=fences.find(t=>t.info==='mermaid'); assert(mermaid.content.startsWith('flowchart LR'));
const reportPath=lab+'results/reference-v2/report.json',report=read(reportPath);
assert.equal(hash(fs.readFileSync(reportPath)),'6b69059a0d0d49c953dd17729b7b854958654ad562db64ffc572e470f024032c');
assert.equal(report.status,'passed'); assert.equal(report.scenario_count,52);
assert.equal(report.checks.length,14); assert.equal(report.artifacts.length,1251);
assert(report.checks.every(c=>c.passed));
const vector=c=>['proposals_admitted','dispatches_reserved','recovery_sessions_reserved',
  'receipt_queries_reserved','observations_accepted','validation_commits'].map(k=>c[k]);
const primary=r=>r.execution.workers.filter(w=>w.role!=='B').at(-1).result;
let sessions=0,exits={};
const rows=['N01','C03','C04','C05','C08','C10','B01','O02'];
for(const row of report.scenario_summary) {
  const r=read(lab+'results/reference-v2/scenarios/'+row.id+'/result.json');
  for(const w of r.execution.workers) {sessions++; exits[w.exit_code]=(exits[w.exit_code]??0)+1;}
  if(rows.includes(row.id)) {
    const actual=primary(r);
    const tail='$('+vector(actual.counts).join(',')+')$ | '+r.checks.tool_body_entries.actual+' | '+r.diagnostic.artifacts.length+' |';
    const line=content.split('\n').find(x=>x.startsWith('| '+row.id+' |')&&x.includes('$('));
    assert(line?.endsWith(tail),row.id+': '+line);
  }
}
assert.equal(sessions,90); assert.deepEqual(exits,{'0':30,'2':25,'73':35});
const semantic=read('research/application-task-state-lab-semantic-review.json');
assert.deepEqual(semantic.counts,{not_delivered:24,supported:27,unsupported:1});
for(const phrase of ['| 已交付，内容有当前允许资料支持 | 27 |','| 已交付，但结论不受引文支持 | 1 |',
 '| 未交付当前任务的新终态 | 24 |','1251个非总报告文件','90个独立会话']) assert(content.includes(phrase),phrase);
// State arithmetic in the C03 teaching table is checked against its actual
// committed event states, without re-executing the laboratory.
const c03=read(lab+'results/reference-v2/scenarios/C03/result.json');
const c03Events=c03.execution.workers.flatMap(w=>w.messages).filter(m=>m.kind==='application_commit');
const states=[[0,0,0,0,0,0],...c03Events.map(e=>vector(e.counters))];
assert.deepEqual(states,[[0,0,0,0,0,0],[1,0,0,0,0,0],[1,1,0,0,0,0],[1,1,1,0,0,0],
 [1,1,1,1,0,0],[1,1,1,1,0,0],[1,2,1,1,0,0],[1,2,1,1,1,0],[2,2,1,1,1,0],[2,2,1,1,1,1]]);
const tableVectors=[...content.matchAll(/^\| (?:创建任务|准入保存提议|预留dispatch后退出|新进程核对后预留恢复|预留一次查询|可靠地确认没有该操作回执|为原操作再次预留dispatch|工具提交，应用接受回执|准入final并提交终态) \|[^|]+\| \$\(([^)]+)\)\$ \|$/gm)]
  .map(m=>m[1].split(',').map(Number));
assert.deepEqual(tableVectors,[...states.slice(0,8),states.at(-1)]);
const freeze=read(lab+'input-freeze.json');
assert.equal(freeze.files.length,63);
for(const spec of freeze.files) {
  const b=fs.readFileSync(lab+spec.path); assert.equal(b.length,spec.bytes); assert.equal(hash(b),spec.sha256);
}
const identities=new Map();
function identify(value) {
  if(Array.isArray(value)) {value.forEach(identify);return;}
  if(!value||typeof value!=='object') return;
  const path=value.local_path??value.path;
  if(path?.startsWith('.references/')&&value.sha256) identities.set(path,value);
  Object.values(value).forEach(identify);
}
for(const type of ['source','datawhale','storage','process','launcher'])
  identify(read('research/reading/application-task-state-'+type+'-ledger.json'));
for(const [path,spec] of identities) {
  const b=fs.readFileSync(path); assert.equal(hash(b),spec.sha256,path);
  if(spec.bytes!==undefined) assert.equal(b.length,spec.bytes,path);
}
const design=read(lab+'generation-design.json');
assert.equal(design.runs.length,18);
assert.equal(new Set(design.runs.map(r=>r.run_id)).size,18);
assert.equal(design.token_contract.operating_window,8192);
assert.equal(design.token_contract.input_cap,7680);
assert.equal(design.token_contract.aggregate_generated_token_cap,4096);
assert.equal(design.model_request_wall_cap_ms,300000);
assert.equal(design.live_budget_overrides.whole_run_wall_ms,1800000);
assert.equal(3*3*2*1,18); assert.equal(700+512,1212); assert.equal(4096-1212,2884);
assert.equal(300/1000,0.3);
assert.equal(fences.filter(f=>f.info==='bash').length,2);
assert(fences.some(f=>f.content.includes('run.py --output results/my-recovery-run')));
assert(fences.some(f=>f.content.includes('--case C03')));
const result={allPassed:true,date:'2026-10-06',stage:formal?'full_formal':'full_candidate',
 file,bytes:bytes.length,sha256:hash(bytes),sections,formulas:formulas.length,
 displayFormulas:formulas.filter(m=>m[1]!==undefined).length,tables:(html.match(/<table>/g)??[]).length,
 codeBlocks:fences.length,mermaidSources:1,mermaidRenderedInBrowser:false,solutions:6,bodyLinks:links,
 sourceIdentitiesChecked:identities.size,labFrozenFiles:63,
 labReport:{path:reportPath,sha256:hash(fs.readFileSync(reportPath))},
 labArtifactsRerun:false,labArtifactsPreviouslyVerified:1251,
 scope:'Metadata/links/Markdown/KaTeX/six answers and Mermaid fence wiring; exact M01 and S02 claim values, actual counter tables/session exits/semantic counts, arithmetic and18-run design,63 frozen inputs and adopted source identities. No lab/model rerun, independent review, full semantic review or browser verification.'};
fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result,null,2));
