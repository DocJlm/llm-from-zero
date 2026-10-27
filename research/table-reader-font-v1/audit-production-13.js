async page => {
 const requests=[{"path":"docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md","slug":"course/10-finetuning/chat-templates-and-labels","id":"course-chat-templates-labels","kind":"course","title":"一段对话怎样变成训练样本：角色、模板与回答标签","markdown_tables":4,"widgets":[],"sha256":"40814d11a512c7e3b77a386cad0347f4c576df5fd911afa743a6253b052a28a8"},{"path":"docs/zh-cn/course/10-finetuning/checking-retained-abilities.md","slug":"course/10-finetuning/checking-retained-abilities","id":"course-checking-retained-abilities","kind":"course","title":"适配以后，原来的能力还在吗","markdown_tables":9,"widgets":[],"sha256":"d19d8f4ef71b52940e768ef09627c24e5182348314ad61a346de13fed8aae1d8"},{"path":"docs/zh-cn/course/10-finetuning/choosing-adaptation.md","slug":"course/10-finetuning/choosing-adaptation","id":"course-choosing-adaptation","kind":"course","title":"想让现成模型做好一件事，先决定改哪里","markdown_tables":3,"widgets":[],"sha256":"6bd29d67b1fab1528503221987f84132dabbfb1bebc5d0367346f291dc0b7b38"},{"path":"docs/zh-cn/course/10-finetuning/combining-adapted-models.md","slug":"course/10-finetuning/combining-adapted-models","id":"course-combining-adapted-models","kind":"course","title":"已经有几份适配权重，怎样合成一份模型","markdown_tables":4,"widgets":[],"sha256":"64646f63bd8a5c9e20bcebabc4f087cdb3c8020d61833a9cecc107a566c2d454"},{"path":"docs/zh-cn/course/10-finetuning/direct-preference-optimization.md","slug":"course/10-finetuning/direct-preference-optimization","id":"course-direct-preference-optimization","kind":"course","title":"不单独训练奖励模型：DPO 怎样直接学习偏好","markdown_tables":5,"widgets":[],"sha256":"5f2b570345ccae1d02eb57be09dd447a079083ed14dc1dc4465ee73196f598c3"},{"path":"docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md","slug":"course/10-finetuning/learning-from-a-teacher","id":"course-learning-from-a-teacher","kind":"course","title":"跟着教师学：示范、概率分布与学生自己的前缀","markdown_tables":5,"widgets":[],"sha256":"ad1bc1b2eaed7789c13681beb05d4378d1ae2faa38d230938028982b4b1b24d9"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
