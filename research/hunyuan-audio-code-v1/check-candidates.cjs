const fs = require('node:fs');
const path = require('node:path');
const katex = require('katex');
const dir = __dirname;
const rows = fs.readdirSync(path.join(dir, 'candidates')).filter(f => f.endsWith('.md')).map(name => {
  const body = fs.readFileSync(path.join(dir, 'candidates', name), 'utf8');
  const sections = [...body.matchAll(/^## (\d+)\./gm)].map(m => +m[1]);
  if (JSON.stringify(sections) !== JSON.stringify([1,2,3,4,5,6,7,8])) throw Error(name + ' sections');
  const practice = body.split('## 8.')[1];
  const [questions, answers] = practice.split('<details>');
  for (const part of [questions, answers]) {
    const ids = [...part.matchAll(/^(\d+)\. /gm)].map(m => +m[1]);
    if (JSON.stringify(ids) !== JSON.stringify([1,2,3,4,5,6])) throw Error(name + ' question/answer');
  }
  const formulas = [...body.matchAll(/\$\$([\s\S]*?)\$\$/g)].map(m => m[1]);
  for (const math of formulas) katex.renderToString(math, {throwOnError:true, displayMode:true, strict:'error'});
  if (body.includes('\uFFFD')) throw Error(name+' replacement character');
  return {name, sections:sections.length, questions:6, answers:6, formulas:formulas.length, status:'candidate_structure_and_math_syntax_only'};
});
const result = {passed:true, candidates:rows, formula_total:rows.reduce((n,r)=>n+r.formulas,0), formal_site_build:false, model_execution:false};
fs.writeFileSync(path.join(dir, 'candidate-check.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify(result));
