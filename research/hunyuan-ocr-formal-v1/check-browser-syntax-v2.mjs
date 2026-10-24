import fs from 'node:fs'
import vm from 'node:vm'
const root='research/hunyuan-ocr-formal-v1'
const files=fs.readdirSync(root).filter(n=>n.startsWith('browser-')&&n.endsWith('.js'))
for(const name of files)new vm.Script('('+fs.readFileSync(root+'/'+name,'utf8')+')',{filename:name})
fs.writeFileSync(root+'/browser-script-syntax-v2.json',JSON.stringify({passed:true,files},null,2)+'\n',{flag:'wx'})
console.log({passed:true,files})
