import fs from 'node:fs';
const D='research/hunyuan-hy4-formal-v1',files=fs.readdirSync(D).filter(n=>n.startsWith('pw-')&&n.endsWith('.js'));
for(const name of files){const fn=new Function('return ('+fs.readFileSync(D+'/'+name,'utf8')+')')();if(typeof fn!=='function')throw Error(name)}
fs.writeFileSync(D+'/browser-script-syntax.json',JSON.stringify({passed:true,files,executed:false,scope:'Parse helper functions only; browser results are separate'},null,2)+'\n',{flag:'wx'});console.log({passed:true,functions:files.length});
