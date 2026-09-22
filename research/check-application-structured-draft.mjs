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
  const file = 'research/reading/application-structured-course-candidate.md';
  const raw = fs.readFileSync(file);
  const { data, content } = matter(raw.toString('utf8'));
  const pages = collectPages();
  const byId = new Map(pages.map(p => [p.id, p]));
  if (data.id !== 'course-structured-output' || data.order !== 1503) {
    throw Error('Unexpected candidate identity');
  }
  if (byId.has(data.id)) throw Error('This phase check expects a non-integrated draft');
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
  if (JSON.stringify(sections) !== '[1,2,3]') throw Error('Unexpected partial scope');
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
    scope: 'Draft sections 1-3 only: metadata against existing catalog, strict math, Markdown rendering and local links. No whole-chapter acceptance, site integration, production build or browser run.',
    file, bytes: raw.length, sha256: crypto.createHash('sha256').update(raw).digest('hex'),
    sections, formulas: rendered,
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
