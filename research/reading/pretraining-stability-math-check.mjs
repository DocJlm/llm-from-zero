import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const require=createRequire(import.meta.url);
const katex=require('katex');
const here=path.dirname(fileURLToPath(import.meta.url));
const results=[];
for (const name of ['training-stability.md','continued-pretraining.md']) {
  const source=fs.readFileSync(path.join(here,'pretraining-stability-drafts',name),'utf8');
  const prose=source.replace(/^---[\s\S]*?\n---\n/,'').replace(/```[\s\S]*?```/g,'').replace(/`[^`]*`/g,'');
  let count=0;
  const removed=prose.replace(/\$\$([\s\S]*?)\$\$|\$([^$\n]+?)\$/g,(_,display,inline)=>{
    katex.renderToString(display??inline,{displayMode:display!==undefined,throwOnError:true,strict:'error'});
    count++;return '';
  });
  if (removed.includes('$')) throw new Error(`unmatched math delimiter: ${name}`);
  results.push({page:name,formulas:count,katex:'parsed without errors'});
}
console.log(JSON.stringify({status:'passed',scope:'static KaTeX parsing; no browser/mobile verification',results},null,2));
