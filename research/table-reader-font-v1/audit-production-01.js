async page => {
 const requests=[{"path":"docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md","slug":"course/01-understanding-models/prompt-retrieval-finetuning","id":"course-prompt-retrieval-finetuning","kind":"course","title":"提示词、检索与微调：一本新手册应该放在哪里","markdown_tables":4,"widgets":[],"sha256":"d36b8308a9c502a2e54b3a3fe749ce0e7ca1d9f522393306183ecaf95e469ca2"},{"path":"docs/zh-cn/course/01-understanding-models/text-and-next-token.md","slug":"course/01-understanding-models/text-and-next-token","id":"course-text-next-token","kind":"course","title":"文字怎样变成预测任务","markdown_tables":3,"widgets":[],"sha256":"b38d5aac2dcdab15cdb30103e21b4c51c59c648202fd05024ea4e2f7ebf67a95"},{"path":"docs/zh-cn/course/02-computer-python/classes-and-objects.md","slug":"course/02-computer-python/classes-and-objects","id":"course-python-classes-objects","kind":"course","title":"类与对象：让每个人有一本独立的练习记录","markdown_tables":1,"widgets":[],"sha256":"1488e325a4cd1ba370a0f3fd2b77e7cef8c87930d978b40ac3b67020bf3bc60c"},{"path":"docs/zh-cn/course/02-computer-python/command-line-and-config.md","slug":"course/02-computer-python/command-line-and-config","id":"course-python-command-config","kind":"course","title":"命令行与配置：换一次实验，不改一遍源码","markdown_tables":1,"widgets":[],"sha256":"684cc3e2f78a9ccabe2e0b039cc63c213138590b82c18d1dea809aaf6f5dc702"},{"path":"docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md","slug":"course/02-computer-python/exceptions-and-debugging","id":"course-python-exceptions-debugging","kind":"course","title":"异常与调试：从报错找到出错的那一步","markdown_tables":2,"widgets":[],"sha256":"7f8d3c6c2bc1ac64c0698f584e39af73c6eeefd4ffdeb307e38c4dc6abf71643"},{"path":"docs/zh-cn/course/02-computer-python/files-paths-terminal.md","slug":"course/02-computer-python/files-paths-terminal","id":"course-files-paths-terminal","kind":"course","title":"文件、路径与终端：让电脑找到你的东西","markdown_tables":4,"widgets":[],"sha256":"e420216e931716320d398dfef22118ed8223a3c2ae1c01810820b6fa07b06b83"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
 const take=async(size)=>page.evaluate(size=>{
  const doc=document.querySelector('.vp-doc');if(!doc)return {size,readerAvailable:false,viewport:innerWidth,tables:[]};const docRect=doc.getBoundingClientRect();
  const tables=[...doc.querySelectorAll('table')].map((t,index)=>{
   const cells=[...t.querySelectorAll('th,td')],textNodes=new Set();
   for(const cell of cells){const walker=document.createTreeWalker(cell,NodeFilter.SHOW_TEXT);let n;while(n=walker.nextNode())if(n.textContent.replace(/[\u200B-\u200D\uFEFF]/g,'').trim()&&!n.parentElement.closest('svg,math'))textNodes.add(n.parentElement)}
   const box=t.getBoundingClientRect(),localScroll=[];
   for(let p=t;p&&p!==doc;p=p.parentElement){const s=getComputedStyle(p);if(['auto','scroll'].includes(s.overflowX)){const r=p.getBoundingClientRect();localScroll.push({tag:p.tagName,class:p.className,width:r.width,left:r.left,right:r.right,scroll:p.scrollWidth,client:p.clientWidth})}}
   const context=t.closest('section')?.className??t.parentElement.className;
   return {index,context,tableClass:t.className,caption:(t.caption?.textContent||cells.slice(0,3).map(x=>x.textContent.trim()).join(' | ')).slice(0,100),
    visible:box.width>0&&box.height>0,tableFont:parseFloat(getComputedStyle(t).fontSize),
    cellFonts:cells.map(e=>parseFloat(getComputedStyle(e).fontSize)),textFonts:[...textNodes].map(e=>parseFloat(getComputedStyle(e).fontSize)),
    textTags:[...textNodes].map(e=>e.tagName+'.'+e.className),
    box:{left:box.left,right:box.right,width:box.width,scroll:t.scrollWidth,client:t.clientWidth},localScroll,
    escaped:box.width>0&&(box.left<docRect.left-2||box.right>docRect.right+2)&&!localScroll.some(r=>r.left>=docRect.left-2&&r.right<=docRect.right+2)
   }
  });
  return {size,readerAvailable:true,rootPx:getComputedStyle(document.documentElement).fontSize,readerPx:getComputedStyle(doc).fontSize,doc:{left:docRect.left,right:docRect.right,width:docRect.width},viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,tables}
 },size);
 for(const request of requests){
  try{
   const response=await page.goto(base+request.slug,{timeout:60000});if(!response||response.status()>=400)throw Error('route HTTP '+response?.status());await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);if(request.kind!=='navigation')await page.locator('.reading-toolbar').waitFor({timeout:60000});await page.waitForLoadState('networkidle',{timeout:30000});
   for(const width of widths){
    await page.setViewportSize({width,height:900});const states=[];
    for(const size of [16,18,22]){
     await page.evaluate(size=>document.documentElement.style.setProperty('--ev-doc-font-size',size+'px'),size);
     await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));states.push(await take(size));
    }
    const issues=[],first=states[0];
    if(first.tables.length<request.markdown_tables)issues.push({type:'missing_static_tables',expected:request.markdown_tables,seen:first.tables.length});
    for(const state of states){
     if(state.readerAvailable&&Math.abs(parseFloat(state.readerPx)-state.size)>.01)issues.push({type:'reader_font_not_applied',expected:state.size,actual:state.readerPx});
     if(state.tables.length!==first.tables.length){issues.push({type:'unstable_table_count',size:state.size});continue}
     for(const t of state.tables){
      const b=first.tables[t.index];
      if(t.escaped)issues.push({type:'table_outside_document_without_local_scroll',size:state.size,index:t.index,context:t.context,caption:t.caption,box:t.box});
      for(const key of ['cellFonts','textFonts']){
       if(t[key].length!==b[key].length){issues.push({type:'unstable_text_count',index:t.index,key});continue}
       if(state.size===16)continue;
       for(let i=0;i<t[key].length;i++)if(Math.abs(t[key][i]-b[key][i]*state.size/16)>.06)issues.push({type:'font_not_proportional',size:state.size,index:t.index,context:t.context,caption:t.caption,key,element:i,tag:key==='textFonts'?t.textTags[i]:null,at16:b[key][i],actual:t[key][i],expected:b[key][i]*state.size/16});
      }
     }
    }
    const summaries=states.map(s=>({...s,tables:s.tables.map(t=>({...t,cellCount:t.cellFonts.length,textCount:t.textFonts.length,cellFonts:[...new Set(t.cellFonts)],textFonts:[...new Set(t.textFonts)],textTags:undefined}))}));
    rows.push({slug:request.slug,width,markdown_tables:request.markdown_tables,source_widget_instances:request.widgets.length,states:summaries,issues,passed:issues.length===0});
   }
  }catch(e){errors.push({slug:request.slug,message:String(e)})}
 }
 return {passed:errors.length===0&&rows.every(x=>x.passed),request_count:requests.length,route_width_states:rows.length,issue_count:rows.reduce((s,x)=>s+x.issues.length,0),errors,rows};
}
