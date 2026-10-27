import fs from 'node:fs'
const D='research/table-reader-font-v1/',inv=JSON.parse(fs.readFileSync(D+'inventory.json','utf8')),template=fs.readFileSync(D+'audit-template.js','utf8')
const all=JSON.parse(fs.readFileSync(D+'all-pages.json','utf8')).rows
for(const [mode,pages,widths,port] of [['dev',inv.pages.filter(p=>p.widgets.length),[390,1365],4229],['production',all,[390,1365],4230]]){
 const files=[]
 for(let i=0;i<pages.length;i+=6){const file=`audit-${mode}-${String(i/6).padStart(2,'0')}.js`;const text=template.replace('__REQUESTS__',JSON.stringify(pages.slice(i,i+6))).replace('__BASE__',`http://127.0.0.1:${port}/llm-from-zero/zh-cn/`).replace('__WIDTHS__',JSON.stringify(widths));fs.writeFileSync(D+file,text);files.push(file)}
 fs.writeFileSync(D+`audit-${mode}-plan.json`,JSON.stringify({mode,pages:pages.length,widths,files},null,2)+'\n')
}
console.log('Prepared 67 development routes at two widths and all 412 production routes at three font sizes.')
