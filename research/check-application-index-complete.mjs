import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
import { collectPages } from '../docs/.vitepress/content.mjs';

const output = process.argv[2];
assert(output && !fs.existsSync(output), 'Provide a fresh report path');
const file = 'research/reading/application-index-course-candidate.md';
const raw = fs.readFileSync(file);
const {data, content} = matter(raw.toString('utf8'));
const catalog = new Map(collectPages().map(page=>[page.id,page]));
assert.equal(data.id, 'course-traceable-index');
assert.equal(data.order, 1505);
assert(!catalog.has(data.id), 'Candidate not yet formally integrated');
for (const item of data.prerequisites) assert.equal(catalog.get(item.id)?.link, item.link);
for (const id of data.related) assert(catalog.has(id));
assert(fs.existsSync(data.code));
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(match=>Number(match[1]));
assert.deepEqual(sections, [1,2,3,4,5,6,7,8]);
assert.equal((content.match(/^### 练习\d：/gm) ?? []).length, 6);
assert.equal((content.match(/<details>/g) ?? []).length, 6);
assert.equal((content.match(/<\/details>/g) ?? []).length, 6);
assert.equal((content.match(/<summary>展开完整解答<\/summary>/g) ?? []).length, 6);
const stripped = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
const formulas = [...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const match of formulas) katex.renderToString(match[1] ?? match[2], {
  strict:'error',throwOnError:true,displayMode:match[1] !== undefined,
});
const md = new MarkdownIt({html:true}).use(plugin, {
  throwOnError:true,trust:false,transformer:checkMathOutput,
});
const html = md.render(content);
assert.equal((html.match(/class="katex"/g) ?? []).length, formulas.length);
assert.equal((html.match(/<h1>/g) ?? []).length, 1);
assert.equal((content.match(/^```/gm) ?? []).length % 2, 0);
const tokens = md.parse(content, {});
const fences = tokens.filter(token=>token.type==='fence');
const jsonBlocks = fences.filter(token=>token.info==='json');
const values = jsonBlocks.map(token=>JSON.parse(token.content));
const schema = fs.readFileSync('research/reading/application-index-location-v1.schema.json');
const embedded = jsonBlocks.filter(token=>JSON.parse(token.content)?.$schema);
assert.equal(embedded.length, 1);
assert(Buffer.from(embedded[0].content).equals(schema));
assert(fs.readFileSync('labs/87-traceable-index/location.schema.json').equals(schema));
const examples = JSON.parse(fs.readFileSync('research/reading/application-index-examples/coordinates.json'));
assert.deepEqual(values.find(value=>value?.schema_version==='source-span-v1'), examples.learning_rate_span);
assert.equal(values.find(value=>typeof value==='string'), examples.coordinate_demo.raw_text);
const boundaryTables = values.filter(value=>Array.isArray(value));
assert.equal(boundaryTables.length, 2);
for (const value of boundaryTables) assert.deepEqual(value, examples.coordinate_demo.boundaries);
const textBlocks = fences.filter(token=>token.info==='text');
assert.equal(textBlocks[0].content, examples.sources[0].normalized_text);
assert.equal(textBlocks[1].content, examples.sources[1].normalized_text);
assert.equal(textBlocks[2].content, examples.search_text_example);
const checks = JSON.parse(fs.readFileSync('research/application-index-coordinate-check-v1.json'));
assert(checks.all_passed);
const hash = bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
for (const record of checks.files) {
  const current = fs.readFileSync(record.path);
  assert.equal(current.length, record.bytes);
  assert.equal(hash(current), record.sha256);
}
let links = 0;
for (const match of stripped.matchAll(/(?<!!)\]\(([^\s)]+)\)/g)) {
  const href = match[1];
  if (/^(https?:|mailto:|#)/.test(href)) continue;
  const clean = decodeURIComponent(href.split('#')[0].split('?')[0]);
  let target = clean.startsWith('/') ? path.join('docs', clean)
    : path.resolve('docs/zh-cn/course/15-applications', clean);
  if (!path.extname(target)) target += '.md';
  assert(fs.existsSync(target), 'Missing link: '+href);
  links++;
}
const root = 'labs/87-traceable-index/results/reference-v1';
const read = relative=>JSON.parse(fs.readFileSync(relative));
const evidence = read('research/reading/application-index-chapter-evidence.json');
const report = read(root+'/report.json');
assert.equal(hash(fs.readFileSync(root+'/report.json')), evidence.source_report_sha256);
const snapshot0 = read(root+'/stages/S0/index.json');
const originals = {
  c01_s0_complete_chunk: snapshot0.chunks.find(c=>c.body.source.doc_id==='C01'),
  s1_update_complete: read(root+'/stages/S1/update.json'),
  s1_learner_request: read(root+'/stages/S1/candidate-pools.json').learner.request,
  s3_active_pointer: read(root+'/active.json'),
  pipeline_p1: read('labs/87-traceable-index/pipeline.json').profiles.P1,
};
function fencedAfter(marker, type) {
  const pos = tokens.findIndex(t=>t.type==='html_block' && t.content.trim()===marker);
  assert(pos >= 0, 'Missing evidence marker '+marker);
  const token = tokens[pos+1];
  assert.equal(token?.type, 'fence');
  assert.equal(token.info, type);
  return token.content;
}
for (const [key, original] of Object.entries(originals)) {
  assert.deepEqual(evidence[key], original, key+' extraction');
  assert.deepEqual(JSON.parse(fencedAfter('<!-- actual-evidence:'+key+' -->','json')), original, key+' chapter');
}
assert.deepEqual(values.find(value=>value?.learner && value?.teacher), read('labs/87-traceable-index/profiles.json').actors);
const notes = read(root+'/stages/S0/source-artifacts.json').find(row=>row.source.doc_id==='NOTES');
assert.equal(fencedAfter('<!-- authored-source:notes-first-paragraph -->','text'),
  Array.from(notes.normalized.text).slice(15,177).join(''));
const tableRaw = fs.readFileSync('labs/87-traceable-index/sources/TABLE-v1.md','utf8');
assert.equal(fencedAfter('<!-- authored-source:table-prefix -->','text'), tableRaw.split('\n').slice(0,6).join('\n')+'\n');
function tableAfter(marker) {
  const after = content.split(marker)[1];
  assert(after, 'Missing table '+marker);
  return after.trimStart().split('\n').filter((line,index,lines)=> {
    const firstBlank=lines.findIndex(v=>v.trim()==='');
    return line.startsWith('|') && (firstBlank<0 || index<firstBlank);
  }).slice(2).map(line=>line.split('|').slice(1,-1).map(cell=>cell.trim()));
}
assert.deepEqual(tableAfter('<!-- actual-table:stage-counts -->'), report.stages.map(s=>[
  s.stage, String(s.source_count), String(s.chunks), s.parse_calls+' / '+s.parse_hits, s.chunk_calls+' / '+s.chunk_hits,
]));
assert.deepEqual(tableAfter('<!-- actual-table:candidate-counts -->'), report.stages.map(s=>{
  const pools=read(root+'/stages/'+s.stage+'/candidate-pools.json');
  return [s.stage, String(s.chunks), ...['learner','teacher','visitor'].map(actor=>String(pools[actor].chunk_ids.length))];
}));
const validation = read('research/application-index-lab-validation.json');
for (const row of validation.files) {
  const bytes=fs.readFileSync(row.path);
  assert.equal(bytes.length,row.bytes);
  assert.equal(hash(bytes),row.sha256);
}
const snippet = fencedAfter('<!-- saved-artifact-check:roundtrip-snippet -->','python');
const execution = spawnSync(path.resolve('.venv/Scripts/python.exe'), ['-X','utf8','-B','-c',snippet], {
  cwd:process.cwd(), encoding:'utf8', timeout:10000,
});
assert.equal(execution.error, undefined);
assert.equal(execution.status,0,execution.stderr);
assert.equal(execution.stdout.replace(/\r\n/g,'\n'),'card-v1 30 118\n');
assert(textBlocks.some(t=>t.content===execution.stdout.replace(/\r\n/g,'\n')));
const result = {
  allPassed:true,
  scope:'Complete candidate static checks, literal contracts, selected actual Lab87 objects/count tables, and one read-only chapter source-roundtrip snippet. No new Lab run, editorial/independent review, integration, build or browser acceptance.',
  file, bytes:raw.length, sha256:hash(raw), sections, solutions:6,
  formulas:formulas.length, displayFormulas:formulas.filter(match=>match[1] !== undefined).length,
  tables:(html.match(/<table>/g) ?? []).length, codeBlocks:fences.length, jsonExamples:jsonBlocks.length,
  internalLinks:links, schemaBytesEqual:true, coordinateExamplesEqual:true,
  fullSavedObjectExamplesEqual:Object.keys(originals), actualCountTablesEqual:2,
  originalTextSelectionsEqual:['C01-v1','C01-v2','heading-learning-rate-combination','NOTES first paragraph','TABLE first six lines'],
  inheritedCoordinateChecks:checks.checks.length,
  inheritedInvalidNormalizationChecks:checks.invalid_normalization_inputs.length,
  inheritedLabFileIdentitiesMatched:validation.files.length,
  snippet:{sha256:hash(Buffer.from(snippet)),exitCode:execution.status,stdout:execution.stdout,stderr:execution.stderr},
};
fs.writeFileSync(output, JSON.stringify(result,null,2)+'\n', {flag:'wx'});
console.log(JSON.stringify(result,null,2));
