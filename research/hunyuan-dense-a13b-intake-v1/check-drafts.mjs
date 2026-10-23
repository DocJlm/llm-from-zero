import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';import {fileURLToPath} from 'node:url';import katex from 'katex';import MarkdownIt from 'markdown-it';
const D=path.dirname(fileURLToPath(import.meta.url)),R=path.resolve(D,'../..'),md=new MarkdownIt({html:true}),rows=[],links=[];let formulas=0;
for(const name of ['dense-candidate.md','a13b-candidate.md','paper-candidate.md','experiment-design.md']){
 const p=path.join(D,name),b=fs.readFileSync(p),s=b.toString('utf8'),sections=[...s.matchAll(/^## /gm)].length,answers=[...s.matchAll(/<summary>/g)].length;
 if(sections!==8||answers!==(name==='experiment-design.md'?0:6))throw Error(name+' structure');
 for(const m of s.matchAll(/\$\$([\s\S]+?)\$\$/g)){katex.renderToString(m[1],{displayMode:true,throwOnError:true,strict:'error'});formulas++}
 for(const m of s.matchAll(/\]\((\/zh-cn\/[^)]+)\)/g)){const target=path.join(R,'docs',m[1]+'.md');if(!fs.existsSync(target))throw Error(target);links.push({source:name,url:m[1],target:path.relative(R,target).replaceAll('\\','/')})}
 for(const m of s.matchAll(/<summary>([\s\S]*?)<\/summary>/g))if(m[1].includes('<'))throw Error('Raw HTML inside summary');
 if(s.includes('TODO')||s.includes('待补正文'))throw Error('placeholder');
 const html=md.render(s);if([...html.matchAll(/<details>/g)].length!==answers||[...html.matchAll(/<\/details>/g)].length!==answers)throw Error('details');
 rows.push({path:'research/hunyuan-dense-a13b-intake-v1/'+name,sections,answers,bytes:b.length,sha256:crypto.createHash('sha256').update(b).digest('hex'),markdown_rendered:true});
}
if(formulas!==4)throw Error('formula count');
const P=267*64+4*(64*(4*16+2*2*16)+(4*16)*64+9*3*64*96+64*8+2*64+2*16)+64;
if(P!==732544||16*P!==11720704||2*256*4*2*16*4!==262144)throw Error('planned arithmetic');
const result={passed:true,files:rows,strict_display_formulas:formulas,local_links:links,planned_parameter_count:P,planned_parameter_related_FP32_bytes:16*P,planned_KV_bytes:262144,arithmetic_only:true,formal_integration:false,planned_CLI_implemented:false,browser_or_build:false};
fs.writeFileSync(path.join(D,'draft-check.json'),JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result));
