async page => {
 const requests=[{"path":"docs/zh-cn/course/12-training-systems/sharded-training-state.md","slug":"course/12-training-systems/sharded-training-state","id":"course-sharded-training-state","kind":"course","title":"把训练状态分开存，怎样完成同一次更新","markdown_tables":12,"widgets":[],"sha256":"b472678cf8b67ebfe8d13b68d2752367bcb5fc0d6cb4cdef3c09a922c6232bd3"},{"path":"docs/zh-cn/course/12-training-systems/tensor-sequence-context-parallel.md","slug":"course/12-training-systems/tensor-sequence-context-parallel","id":"course-tensor-sequence-context-parallel","kind":"course","title":"一层太宽，怎样拆开算同一个结果","markdown_tables":11,"widgets":[],"sha256":"c43de94865e5fab35587a042636f135712e3c0108a75923033a85b0abc3d4893"},{"path":"docs/zh-cn/course/12-training-systems/training-memory-lifecycle.md","slug":"course/12-training-systems/training-memory-lifecycle","id":"course-training-memory-lifecycle","kind":"course","title":"为什么能加载，却不能完成一次更新","markdown_tables":8,"widgets":[],"sha256":"08d2b338e55af1c7ef59b2a6bcbdb79cfcfba7b5723ca5e4d28db54de762568b"},{"path":"docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md","slug":"course/12-training-systems/training-plan-and-recovery","id":"course-training-plan-and-recovery","kind":"course","title":"选一套能训练、也能接着训练的方案","markdown_tables":8,"widgets":[],"sha256":"379645d26c1bb08b81bfc61366a85b43542457ae27194b25c40fb49c0d2fb063"},{"path":"docs/zh-cn/course/12-training-systems/training-precision.md","slug":"course/12-training-systems/training-precision","id":"course-training-precision","kind":"course","title":"把数存得更短，更新为什么还能积起来","markdown_tables":3,"widgets":[],"sha256":"dd742d369fe0a998b1b6b444d35a50e9252e75c5449b571ba8bd7719ffd15c38"},{"path":"docs/zh-cn/course/12-training-systems/training-profiling.md","slug":"course/12-training-systems/training-profiling","id":"course-training-profiling","kind":"course","title":"一次更新慢在哪里，怎样把时间量清楚","markdown_tables":12,"widgets":[],"sha256":"cbf3adaf3aecf101f1c027bee133da91c9dcbac4abb8f9408f5aa1ee5829882e"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
