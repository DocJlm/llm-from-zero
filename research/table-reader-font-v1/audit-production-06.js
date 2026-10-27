async page => {
 const requests=[{"path":"docs/zh-cn/course/04-neural-networks/data-and-batches.md","slug":"course/04-neural-networks/data-and-batches","id":"course-data-and-batches","kind":"course","title":"数据怎样分批：Dataset、DataLoader 与最后一小批","markdown_tables":2,"widgets":[],"sha256":"557d3d2ea892f5a97503777e4549be1c037bb83908874629889f0f4d84a75bba"},{"path":"docs/zh-cn/course/04-neural-networks/debugging-a-training-loop.md","slug":"course/04-neural-networks/debugging-a-training-loop","id":"course-debugging-training-loop","kind":"course","title":"模型为什么不学习：从一小批数据开始排查","markdown_tables":2,"widgets":[],"sha256":"0d88eaee364cc112b352a220e61e7a87ca3e2323a7b9ffd1c40c215431538a3f"},{"path":"docs/zh-cn/course/04-neural-networks/loss-input-contracts.md","slug":"course/04-neural-networks/loss-input-contracts","id":"course-loss-input-contracts","kind":"course","title":"损失函数：分数、标签与平均分母","markdown_tables":3,"widgets":[],"sha256":"dc9c283acca71aa99cad634227569912cb084f4fc047f6150f6e6129f75269aa"},{"path":"docs/zh-cn/course/04-neural-networks/modules-and-parameters.md","slug":"course/04-neural-networks/modules-and-parameters","id":"course-torch-modules-parameters","kind":"course","title":"把权重放进模型：Module、Linear 与参数注册","markdown_tables":1,"widgets":[],"sha256":"b575755006adf3477322237b4817aaf10ac5d58dfa7fe6a7a62c4c7389076a9b"},{"path":"docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md","slug":"course/04-neural-networks/optimizers-and-learning-rate","id":"course-optimizers-learning-rate","kind":"course","title":"梯度之后怎样走：优化器、学习率与梯度累积","markdown_tables":1,"widgets":[],"sha256":"15a87c31ff8f0f102b776198151e0c48b5a20b91f0a76867bc68cefb6d362f55"},{"path":"docs/zh-cn/course/04-neural-networks/torch-tensors.md","slug":"course/04-neural-networks/torch-tensors","id":"course-torch-tensors","kind":"course","title":"从 NumPy 到 Tensor：形状、类型、设备与存储","markdown_tables":0,"widgets":[],"sha256":"c381960b8c0d02f70249e3736936aeec0dcd3661275dc66d64c53aba0cf66ff5","static_table_candidate":false}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
