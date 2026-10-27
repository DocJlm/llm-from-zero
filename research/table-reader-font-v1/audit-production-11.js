async page => {
 const requests=[{"path":"docs/zh-cn/course/08-data-pretraining/training-stability.md","slug":"course/08-data-pretraining/training-stability","id":"course-training-stability","kind":"course","title":"训练突然不对劲，先检查哪几个数","markdown_tables":3,"widgets":[],"sha256":"b2b9565078188ded7d6f16f549aad03453939eb66bdb1580e18de876ec3a9457"},{"path":"docs/zh-cn/course/09-modern-architectures/architecture-budgets.md","slug":"course/09-modern-architectures/architecture-budgets","id":"course-architecture-budgets","kind":"course","title":"模型变大之前，先把预算和对照算清","markdown_tables":3,"widgets":[],"sha256":"d5ff352511433c08f7da0ed8a2861a61238206a10cc2aa979a6c1b28bf18511a"},{"path":"docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md","slug":"course/09-modern-architectures/diffusion-language-models","id":"course-diffusion-language-models","kind":"course","title":"不只从左到右生成：掩码、去噪与扩散语言模型","markdown_tables":11,"widgets":[],"sha256":"7b0897e9fb07aa6ac2160ac9a006b575acd95e8fdc7974018be1deedd61b4c1c"},{"path":"docs/zh-cn/course/09-modern-architectures/hybrid-attention.md","slug":"course/09-modern-architectures/hybrid-attention","id":"course-hybrid-attention","kind":"course","title":"每层看多远：局部、全局与真正的缓存","markdown_tables":3,"widgets":[],"sha256":"3264ed3312fd3e0d31012f37f5aa14b7275c272d6c1567c189a44e365b0e1b8e"},{"path":"docs/zh-cn/course/09-modern-architectures/latent-attention.md","slug":"course/09-modern-architectures/latent-attention","id":"course-latent-attention","kind":"course","title":"把历史存成一份小表示：逐步拆开 MLA","markdown_tables":2,"widgets":[],"sha256":"820215bc6cf546b6cac077c6f78354f0231024410f80e3df7db2e0f7913652eb"},{"path":"docs/zh-cn/course/09-modern-architectures/linear-attention-and-state.md","slug":"course/09-modern-architectures/linear-attention-and-state","id":"course-linear-attention-state","kind":"course","title":"不逐条保存历史，怎样继续读：线性注意力与状态更新","markdown_tables":2,"widgets":[],"sha256":"7092955563ae3a182c6dc580631b11cb24edbfe86b73ee00e0ea9653f41610ea"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
