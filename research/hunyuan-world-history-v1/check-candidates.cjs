const fs=require('node:fs'),path=require('node:path'),katex=require('katex');
const root=path.resolve(__dirname,'../..'),dir=path.join(__dirname,'candidates');let rows=[];
for(const name of fs.readdirSync(dir).filter(x=>x.endsWith('.md'))){
 const file=path.join(dir,name),text=fs.readFileSync(file,'utf8');
 const sections=(text.match(/^## /gm)||[]).length,answers=(text.match(/<details class="check-question">/g)||[]).length;
 if(sections!==8||answers!==6)throw Error(name+' structure');
 let formulas=0;for(const m of text.matchAll(/\$\$([\s\S]*?)\$\$/g)){katex.renderToString(m[1],{throwOnError:true,strict:'error',displayMode:true});formulas++}
 let local=0;for(const m of text.matchAll(/\]\(([^)]+)\)/g)){if(m[1].startsWith('http'))continue;const target=path.resolve(dir,m[1]);if(!fs.existsSync(target))throw Error('missing '+target);local++}
 rows.push({path:path.relative(root,file).replaceAll('\\','/'),sections,answers,formulas,local_links:local,bytes:fs.statSync(file).size});
}
const result={passed:true,candidates:rows,formal_pages_added:0};fs.writeFileSync(path.join(__dirname,'candidate-check.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
