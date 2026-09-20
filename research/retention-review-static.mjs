import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import katex from 'katex';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const file = path.join(root, 'research/reading/retention-drafts/checking-retained-abilities.md');
const raw = fs.readFileSync(file, 'utf8');
const text = raw.replace(/^```[^\n]*\n[\s\S]*?^```/gm, '');
const formulas = [...text.matchAll(/\$\$([\s\S]*?)\$\$|(?<!\$)\$([^\n$]+)\$(?!\$)/g)];
const errors = [];
for (const [i,m] of formulas.entries()) {
  try { katex.renderToString(m[1] ?? m[2], {throwOnError:true, strict:'error', displayMode:Boolean(m[1])}); }
  catch(e) { errors.push({index:i, formula:m[1] ?? m[2], error:String(e)}); }
}
const links = [...new Set([...raw.matchAll(/(?:link: |\]\()\/zh-cn\/([^\s)]+)/g)].map(m=>m[1]))];
const missing = links.filter(p=>!fs.existsSync(path.join(root, 'docs/zh-cn', p+'.md')));
const result = {status:errors.length || missing.length ? 'failed' : 'passed',
  chapter_sha256:createHash('sha256').update(fs.readFileSync(file)).digest('hex'),
  script_sha256:createHash('sha256').update(fs.readFileSync(fileURLToPath(import.meta.url))).digest('hex'),
  math_expressions:formulas.length, display_math:formulas.filter(m=>m[1]).length,
  math_errors:errors, local_links:links, missing_local_links:missing,
  scope:'KaTeX syntax and existing local prerequisite links. No browser, width, mobile, navigation or final site acceptance.'};
if(process.argv.length>2) {
  if(process.argv.length!==4 || process.argv[2]!=='--output') throw new Error('Usage: [--output NEW_FILE]');
  fs.writeFileSync(process.argv[3], JSON.stringify(result,null,2)+'\n', {flag:'wx'});
}
console.log(JSON.stringify(result));
if(result.status!=='passed') process.exitCode=1;
