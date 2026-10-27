async page => {
 const requests=[{"path":"docs/zh-cn/course/03-math-ml/regularization-and-early-stopping.md","slug":"course/03-math-ml/regularization-and-early-stopping","id":"course-regularization-early-stopping","kind":"course","title":"正则化与早停：训练误差还在降，为什么要停下来","markdown_tables":4,"widgets":[],"sha256":"8b653b4b9d0862dccb3a396b7c1fcbe90b0909e4c2119c2e3353ec9414452e8a"},{"path":"docs/zh-cn/course/03-math-ml/tables-vectors-matrices-tensors.md","slug":"course/03-math-ml/tables-vectors-matrices-tensors","id":"course-tables-vectors-matrices-tensors","kind":"course","title":"从练习记录到向量、矩阵与张量","markdown_tables":4,"widgets":[],"sha256":"40ab1c35fc4bee4a4196f59191d5a1e4e6f15376b146c9e339d2a62d8533f63b"},{"path":"docs/zh-cn/course/04-neural-networks/activations-and-initialization.md","slug":"course/04-neural-networks/activations-and-initialization","id":"course-activations-initialization","kind":"course","title":"激活与初始化：信号为什么越传越小，或越传越大","markdown_tables":1,"widgets":[],"sha256":"fe9370d55005db09af834f90adeaa225aa486c34e908090fbecb9720683caa64"},{"path":"docs/zh-cn/course/04-neural-networks/autograd.md","slug":"course/04-neural-networks/autograd","id":"course-torch-autograd","kind":"course","title":"自动求导：让手算的链式法则变成可检查的程序","markdown_tables":0,"widgets":[],"sha256":"8c3238b05bb82ede285a2c7ac14b7015da5fc1ea843db1bd4be65ad0dc8ab10b","static_table_candidate":false},{"path":"docs/zh-cn/course/04-neural-networks/checkpoints-and-resume.md","slug":"course/04-neural-networks/checkpoints-and-resume","id":"course-checkpoints-resume","kind":"course","title":"保存了权重，为什么还接不上：检查点与训练恢复","markdown_tables":3,"widgets":[],"sha256":"faa9a8bf53a37912c44a57616909658aeeb19cd6d0fa16a006ecb2424b9d5733"},{"path":"docs/zh-cn/course/04-neural-networks/cpu-to-gpu.md","slug":"course/04-neural-networks/cpu-to-gpu","id":"course-cpu-to-gpu","kind":"course","title":"从 CPU 搬到 GPU：先核对计算，再比较速度","markdown_tables":2,"widgets":[],"sha256":"d02ebe625d2bc1bc31cd2bf8841e8158204e7d805d1a045bb6137e0073cc7846"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
