import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import MarkdownIt from 'markdown-it';
import {katex as plugin} from '@mdit/plugin-katex';
import katex from 'katex';
import matter from 'gray-matter';
import {checkMathOutput} from '../docs/.vitepress/math-output.mjs';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const md = new MarkdownIt({html:true}).use(plugin,{throwOnError:true,trust:false,transformer:checkMathOutput});
const results=[];
for(const name of ['mixture-of-experts','multi-token-prediction']){
  const filename = path.join(root,'research/reading/moe-mtp-drafts',name+'.md');
  const raw=fs.readFileSync(filename,'utf8');
  const {content}=matter(raw);
  const prose=content.replace(/```[\s\S]*?```/g,'').replace(/`[^`]*`/g,'');
  let formulas=0;
  const rest=prose.replace(/\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g,(_,display,inline)=>{
    katex.renderToString(display??inline,{displayMode:display!==undefined,throwOnError:true,strict:'error'});
    formulas++;return '';
  });
  if(rest.includes('$'))throw Error('unmatched dollars '+name);
  const html=md.render(content);
  const rendered=(html.match(/class="katex"/g)||[]).length;
  if(rendered!==formulas)throw Error(`${name}: ${rendered} rendered != ${formulas} authored`);
  results.push({name,sha256:crypto.createHash('sha256').update(raw).digest('hex'),formulas,rendered,
    details:(content.match(/<details>/g)||[]).length,exercises:(content.match(/^### [1-6]\. /gm)||[]).length});
}
const result={scope:'Actual MarkdownIt plus site KaTeX plugin rendering; no full VitePress/browser acceptance.',results};
const output=path.join(root,'research/reading/moe-mtp-independent-render-v1.json');
fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n',{encoding:'utf8',flag:'wx'});
console.log(JSON.stringify(result,null,2));
