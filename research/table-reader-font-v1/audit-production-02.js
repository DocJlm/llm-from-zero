async page => {
 const requests=[{"path":"docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md","slug":"course/02-computer-python/functions-and-dictionaries","id":"course-python-functions-dictionaries","kind":"course","title":"函数与字典：把练习记录整理清楚","markdown_tables":2,"widgets":[],"sha256":"fdb847d7b41ed0f2c81cc13cf1d604b3739ef22ac43e63635a8545d3219ba654"},{"path":"docs/zh-cn/course/02-computer-python/git-and-reading-projects.md","slug":"course/02-computer-python/git-and-reading-projects","id":"course-python-git-reading-projects","kind":"course","title":"Git 与项目阅读：保存一次能解释清楚的改动","markdown_tables":2,"widgets":[],"sha256":"c3f5bdf9a3798a6c5581c9336e4b9f0919e18563e8119eb0192a5f11bab33f64"},{"path":"docs/zh-cn/course/02-computer-python/notebooks-and-scripts.md","slug":"course/02-computer-python/notebooks-and-scripts","id":"course-python-notebooks-scripts","kind":"course","title":"Notebook 与脚本：页面上有结果，不等于重新跑得出来","markdown_tables":2,"widgets":[],"sha256":"9df90193b8fc45c2c244183e5eeabef46b8bbfc00c5a48a6ab4b731a4da98d28"},{"path":"docs/zh-cn/course/02-computer-python/python-install-environments.md","slug":"course/02-computer-python/python-install-environments","id":"course-python-install-environments","kind":"course","title":"安装 Python、运行文件与隔离依赖","markdown_tables":3,"widgets":[],"sha256":"f19473f8137934a905dda5eebbb23d949e9b82c63180709737c5e9747cb16202"},{"path":"docs/zh-cn/course/02-computer-python/text-files-and-json.md","slug":"course/02-computer-python/text-files-and-json","id":"course-python-text-files-json","kind":"course","title":"文本文件与 JSON：把练习记录保存下来","markdown_tables":4,"widgets":[],"sha256":"519e15161c5a631bffc6ed1a919928de076bc309f54033e9564b537f21503782"},{"path":"docs/zh-cn/course/02-computer-python/variables-branches-loops.md","slug":"course/02-computer-python/variables-branches-loops","id":"course-python-variables-branches-loops","kind":"course","title":"变量、条件与循环：让程序按步骤做事","markdown_tables":6,"widgets":[],"sha256":"f0509fdbbdc2695758251bb6388938cb4fce65a9dce6a50cefc3407533e14fd2"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
