import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import katex from 'katex';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const chapter = path.join(root, 'research/reading/distillation-drafts/learning-from-a-teacher.md');
const raw = fs.readFileSync(chapter, 'utf8');
const text = raw.replace(/^```[^\n]*\n[\s\S]*?^```/gm, '');
const formulas = [...text.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^\n$]+)\$(?!\$)/g)];
const errors = [];
for (const [index, match] of formulas.entries()) {
  try { katex.renderToString(match[1] ?? match[2], { throwOnError: true, displayMode: Boolean(match[1]), strict: 'error' }); }
  catch (error) { errors.push({index, formula:match[1] ?? match[2], error:String(error)}); }
}
const targetPaths = [...new Set([...raw.matchAll(/(?:link: |\]\()\/zh-cn\/([^\s)]+)/g)].map(m => m[1]))];
const missing = targetPaths.filter(p => !fs.existsSync(path.join(root, 'docs/zh-cn', p + '.md')));
const result = {
  status: errors.length || missing.length ? 'failed' : 'passed',
  chapter_sha256: createHash('sha256').update(fs.readFileSync(chapter)).digest('hex'),
  script_sha256: createHash('sha256').update(fs.readFileSync(fileURLToPath(import.meta.url))).digest('hex'),
  math_expressions: formulas.length,
  display_math: formulas.filter(m => m[1]).length,
  inline_math: formulas.filter(m => m[2]).length,
  math_errors: errors, local_links: targetPaths, missing_local_links: missing,
  scope: 'KaTeX syntax and local prerequisite paths only; no browser/mobile/formula-width verification.'
};
if (process.argv.length > 2) {
  if (process.argv.length !== 4 || process.argv[2] !== '--output') throw new Error('Usage: [--output NEW_FILE]');
  fs.writeFileSync(process.argv[3], JSON.stringify(result, null, 2) + '\n', {flag:'wx'});
}
console.log(JSON.stringify(result));
if (result.status !== 'passed') process.exitCode = 1;
