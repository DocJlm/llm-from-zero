import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import matter from 'gray-matter';
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import { katex as plugin } from '@mdit/plugin-katex';
import { checkMathOutput } from '../docs/.vitepress/math-output.mjs';
import { collectPages } from '../docs/.vitepress/content.mjs';

const targets = [
  'course/14-evaluation-reliability/comparing-uncertain-scores',
  'course/14-evaluation-reliability/checking-model-judges',
  'course/14-evaluation-reliability/checking-answer-evidence',
];
const allPages = collectPages();
const byId = new Map(allPages.map(p => [p.id, p]));
const md = new MarkdownIt({ html: true }).use(plugin, {
  throwOnError: true, trust: false, transformer: checkMathOutput,
});
const rows = [];
for (const slug of targets) {
  const file = `docs/zh-cn/${slug}.md`;
  const raw = fs.readFileSync(file);
  const { data, content } = matter(raw.toString('utf8'));
  if (byId.get(data.id)?.slug !== slug) throw Error(`Missing page identity: ${slug}`);
  for (const prerequisite of data.prerequisites ?? []) {
    const expected = byId.get(prerequisite.id)?.link;
    const actual = new URL(prerequisite.link, `https://course.invalid/zh-cn/${slug}`).pathname;
    if (actual !== expected) throw Error(`Prerequisite mismatch: ${prerequisite.id}`);
  }
  for (const id of data.related ?? []) if (!byId.has(id)) throw Error(`Unknown related id: ${id}`);
  const noCode = content.replace(/```[\s\S]*?```/g, '');
  const formulas = [...noCode.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)/g)];
  for (const f of formulas) katex.renderToString(f[1] ?? f[2], {
    strict: 'error', throwOnError: true, displayMode: f[1] !== undefined,
  });
  const html = md.render(content);
  const rendered = (html.match(/class="katex"/g) ?? []).length;
  if (rendered !== formulas.length) throw Error(`Formula mismatch: ${slug}`);
  if ((html.match(/<h1>/g) ?? []).length !== 1) throw Error(`H1 count: ${slug}`);
  const answers = (html.match(/<summary>(?:展开|查看)(?:完整)?(?:详解|解答)<\/summary>/g) ?? []).length;
  if (answers !== 6 || (html.match(/<details>/g) ?? []).length !== (html.match(/<\/details>/g) ?? []).length) throw Error(`Answers: ${slug}`);
  if (/[\x00-\x08\x0B\x0C\x0E-\x1F\t]/.test(noCode)) throw Error(`Control character: ${slug}`);
  let localLinks = 0;
  for (const m of noCode.matchAll(/(?<!!)\]\(([^\s)]+)(?:\s+"[^"]*")?\)/g)) {
    const href = m[1];
    if (/^(?:https?:|mailto:|#)/.test(href)) continue;
    const clean = decodeURIComponent(href.split('#')[0].split('?')[0]);
    let target = clean.startsWith('/') ? path.join('docs', clean) : path.resolve(path.dirname(file), clean);
    if (!path.extname(target)) target = clean.endsWith('/') ? path.join(target, 'index.md') : target + '.md';
    if (!fs.existsSync(target)) throw Error(`Broken link: ${slug} -> ${href}`);
    localLinks++;
  }
  rows.push({ file, id: data.id, order: data.order, bytes: raw.length,
    sha256: crypto.createHash('sha256').update(raw).digest('hex'), formulas: rendered,
    displayFormulas: formulas.filter(f => f[1] !== undefined).length, answers, localLinks,
    codeBlocks: (content.match(/^```[^\n]*\n/gm) ?? []).length / 2,
    tables: (html.match(/<table>/g) ?? []).length,
  });
}
const output = process.argv[2];
if (!output) throw Error('Provide a fresh report path');
const report = { allPassed: true, scope: '1406 and 1407 plus the 1405 related-link addition: metadata, local links, strict/rendered math, six solutions. Site-wide ids and prerequisite DAG are checked separately by the normal catalog build. No browser or model execution.', rows };
fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
console.log(JSON.stringify(report, null, 2));
