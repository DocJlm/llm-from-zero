import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
import { collectPages } from '../docs/.vitepress/content.mjs';

const reportPath = process.argv[2];
if (!reportPath) throw Error('Provide a fresh report path');
const handle = fs.openSync(reportPath, 'wx');
try {
  const file = 'docs/zh-cn/course/15-applications/structured-output.md';
  const raw = fs.readFileSync(file);
  const { data, content } = matter(raw.toString('utf8'));
  const pages = collectPages();
  const byId = new Map(pages.map(p => [p.id, p]));
  if (data.id !== 'course-structured-output' || data.order !== 1503) {
    throw Error('Unexpected candidate identity');
  }
  if (byId.get(data.id)?.link !== '/zh-cn/course/15-applications/structured-output') throw Error('Formal page missing from catalog');
  for (const prerequisite of data.prerequisites ?? []) {
    if (byId.get(prerequisite.id)?.link !== prerequisite.link) {
      throw Error('Prerequisite mismatch: ' + prerequisite.id);
    }
  }
  for (const id of data.related ?? []) {
    if (!byId.has(id)) throw Error('Unknown related id: ' + id);
  }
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
  if (rendered !== formulas.length) throw Error('Formula count mismatch');
  if ((html.match(/<h1>/g) ?? []).length !== 1) throw Error('H1 count');
  const sections = [...content.matchAll(/^## (\d+)．/gm)].map(m => Number(m[1]));
  if (JSON.stringify(sections) !== '[1,2,3,4,5,6,7,8]') throw Error('Incomplete section sequence');
  const answers = (html.match(/<summary>展开完整解答<\/summary>/g) ?? []).length;
  if (answers !== 6) throw Error('Six full solutions required');
  if ((html.match(/<details>/g) ?? []).length !== (html.match(/<\/details>/g) ?? []).length) throw Error('Unbalanced details');
  if (!fs.existsSync(data.code)) throw Error('Missing laboratory implementation');
  const schemaFile = 'research/reading/application-structured-study-step-v1.schema.json';
  const expectedSchema = fs.readFileSync(schemaFile, 'utf8').trimEnd();
  const schemaFences = md.parse(content, {}).filter(t => t.type === 'fence' && t.info === 'json' && t.content.includes('"$schema"'));
  if (schemaFences.length !== 1 || schemaFences[0].content.trimEnd() !== expectedSchema) throw Error('Chapter schema mismatch');
  if (fs.readFileSync('labs/85-structured-output/schema.json', 'utf8').trimEnd() !== expectedSchema) throw Error('Lab schema mismatch');
  if ((content.match(/^```/gm) ?? []).length % 2) throw Error('Unclosed fence');
  let links = 0;
  for (const m of stripped.matchAll(/(?<!!)\]\(([^\s)]+)\)/g)) {
    const href = m[1];
    if (/^(https?:|mailto:|#)/.test(href)) continue;
    const clean = decodeURIComponent(href.split('#')[0].split('?')[0]);
    let target = clean.startsWith('/') ? path.join('docs', clean)
      : path.resolve('docs/zh-cn/course/15-applications', clean);
    if (!path.extname(target)) target += '.md';
    if (!fs.existsSync(target)) throw Error('Missing link: ' + href);
    links++;
  }
  const report = {
    allPassed: true,
    scope: 'Formal chapter sections 1-8 and six solutions: metadata, strict math, Markdown rendering, local links and literal chapter/lab schema agreement. Formal file checked; author review recorded separately. No independent review, production build or browser run implied by this static check.',
    file, bytes: raw.length, sha256: crypto.createHash('sha256').update(raw).digest('hex'),
    sections, answers, literalSchemaAgreement: true, formulas: rendered,
    displayFormulas: formulas.filter(f => f[1] !== undefined).length,
    tables: (html.match(/<table>/g) ?? []).length,
    codeBlocks: md.parse(content, {}).filter(t => t.type === 'fence').length,
    localLinks: links, relatedIds: data.related,
  };
  fs.writeFileSync(handle, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report, null, 2));
} finally {
  fs.closeSync(handle);
}
