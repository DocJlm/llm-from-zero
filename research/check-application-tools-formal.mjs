import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
import { collectPages } from '../docs/.vitepress/content.mjs';

const reportPath = process.argv[2];
if (!reportPath) throw Error('Provide a fresh report path');
const file = 'docs/zh-cn/course/15-applications/limited-tools.md';
const raw = fs.readFileSync(file);
const { data, content } = matter(raw.toString('utf8'));
const pages = collectPages();
const byId = new Map(pages.map(p => [p.id, p]));
assert.equal(data.id, 'course-limited-tools');
assert.equal(data.order, 1504);
assert.equal(byId.get(data.id)?.link, '/zh-cn/course/15-applications/limited-tools');
for (const prerequisite of data.prerequisites ?? []) {
  assert.equal(byId.get(prerequisite.id)?.link, prerequisite.link);
}
for (const id of data.related ?? []) assert(byId.has(id), 'Unknown related id');
assert(fs.existsSync(data.code));
const stripped = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]*`/g, '');
const formulas = [...stripped.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
for (const f of formulas) {
  katex.renderToString(f[1] ?? f[2], {
    strict: 'error', throwOnError: true, displayMode: f[1] !== undefined,
  });
}
const md = new MarkdownIt({html: true}).use(plugin, {
  throwOnError: true, trust: false, transformer: checkMathOutput,
});
const html = md.render(content);
const rendered = (html.match(/class="katex"/g) ?? []).length;
if (rendered !== formulas.length) {
  const annotations = [...html.matchAll(/<annotation encoding="application\/x-tex">([\s\S]*?)<\/annotation>/g)].map(m => m[1].trim());
  console.error(JSON.stringify({unmatchedFormulaSources: formulas.map(f => (f[1] ?? f[2]).trim())
    .filter(source => !annotations.includes(source)), rendered, expected: formulas.length}, null, 2));
}
assert.equal(rendered, formulas.length);
assert.equal((html.match(/<h1>/g) ?? []).length, 1);
const sections = [...content.matchAll(/^## (\d+)．/gm)].map(m => Number(m[1]));
assert.deepEqual(sections, [1,2,3,4,5,6,7,8]);
assert.equal((content.match(/^### 练习\d：/gm) ?? []).length, 6);
assert.equal((content.match(/<details>/g) ?? []).length, 6);
assert.equal((content.match(/<\/details>/g) ?? []).length, 6);
assert.equal((content.match(/<summary>展开完整解答<\/summary>/g) ?? []).length, 6);
assert.equal((content.match(/^```/gm) ?? []).length % 2, 0);
let links = 0;
for (const m of stripped.matchAll(/(?<!!)\]\(([^\s)]+)\)/g)) {
  const href = m[1];
  if (/^(https?:|mailto:|#)/.test(href)) continue;
  const clean = decodeURIComponent(href.split('#')[0].split('?')[0]);
  let target = clean.startsWith('/') ? path.join('docs', clean)
    : path.resolve('docs/zh-cn/course/15-applications', clean);
  if (!path.extname(target)) target += '.md';
  assert(fs.existsSync(target), 'Missing link: ' + href);
  links++;
}
const fences = md.parse(content, {}).filter(t => t.type === 'fence');
const jsonFences = fences.filter(t => t.info.trim() === 'json');
const objects = jsonFences.map(t => JSON.parse(t.content));
const contractPath = 'research/reading/application-tools-parameters-v1.json';
const contractRaw = fs.readFileSync(contractPath);
const contract = JSON.parse(contractRaw);
const schemaFences = jsonFences.filter(t => {
  const obj = JSON.parse(t.content);
  return obj.get_course_card && obj.gradient_step;
});
assert.equal(schemaFences.length, 1);
assert(Buffer.from(schemaFences[0].content).equals(contractRaw));
assert(fs.readFileSync('labs/86-limited-tools/parameters.json').equals(contractRaw));
const card = objects.find(obj => obj.source_id && obj.record);
const oaCall = objects.find(obj => obj.type === 'function_call');
const oaResult = objects.find(obj => obj.type === 'function_call_output');
const claudeCall = objects.find(obj => obj.type === 'tool_use');
const claudeResult = objects.find(obj => obj.role === 'user').content[0];
assert.equal(oaCall.call_id, oaResult.call_id);
assert.notEqual(oaCall.id, oaCall.call_id);
assert.deepEqual(JSON.parse(oaCall.arguments), claudeCall.input);
assert.equal(claudeCall.id, claudeResult.tool_use_id);
assert.deepEqual(JSON.parse(oaResult.output), {ok: true, card});
assert.deepEqual(JSON.parse(claudeResult.content), {ok: true, card});
const savedReplay = JSON.parse(fs.readFileSync('labs/86-limited-tools/results/reference-v1/cases/T14-run-1.json'));
const replaySnippet = objects.find(obj => obj.replayed === true);
assert.deepEqual(replaySnippet, Object.fromEntries(
  ['proposal_index', 'execution', 'replayed', 'reused_proposal_index'].map(key => [key, savedReplay.events[1][key]])
));
// The schema hasn't changed: inherit its existing 33-case check, don't rerun the old probes.
const oldContractCheck = JSON.parse(fs.readFileSync('research/application-tools-contract-check-v1.json'));
assert(oldContractCheck.all_passed);
assert.equal(oldContractCheck.files.find(f => f.path === contractPath).sha256,
  crypto.createHash('sha256').update(contractRaw).digest('hex'));
const labValidation = JSON.parse(fs.readFileSync('research/application-tools-lab-validation.json'));
for (const item of labValidation.files) {
  assert.equal(crypto.createHash('sha256').update(fs.readFileSync(item.path)).digest('hex'), item.sha256);
}
const report = {
  allPassed: true,
  scope: 'Formal chapter static checks and saved-evidence alignment; author review recorded separately. No independent review, production build or browser verification implied.',
  file, bytes: raw.length, sha256: crypto.createHash('sha256').update(raw).digest('hex'),
  sections, solutions: 6, formulas: rendered,
  displayFormulas: formulas.filter(f => f[1] !== undefined).length,
  tables: (html.match(/<table>/g) ?? []).length, codeBlocks: fences.length,
  jsonExamplesParsed: objects.length, localLinks: links, relatedIds: data.related,
  embeddedSchemaAndLabBytesEqual: true, inheritedUnchangedSchemaCases: 33,
  protocolExamplePayloadsEqual: true, actualReplayProjectionMatches: true,
  inheritedLabFileIdentitiesMatched: labValidation.files.length,
};
fs.writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n', {flag: 'wx'});
console.log(JSON.stringify(report, null, 2));
