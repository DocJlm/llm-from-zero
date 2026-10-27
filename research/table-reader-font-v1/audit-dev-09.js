async page => {
 const requests=[{"path":"docs/zh-cn/papers/hunyuan-hy3.md","slug":"papers/hunyuan-hy3","id":"paper-hunyuan-hy3","kind":"paper","title":"带读Hy3发布材料：同一行分数，先问它怎样得到","markdown_tables":0,"widgets":[{"name":"DraftVerificationLab","attributes":"/"}],"sha256":"ce68f71830b9652c406615f7e589ff14b358970c7af10281d01cc0b89dd4cab0"},{"path":"docs/zh-cn/papers/hunyuan-image30.md","slug":"papers/hunyuan-image30","id":"paper-hunyuan-image30","kind":"paper","title":"读HunyuanImage 3.0：文字与图像共用主干后，哪些规则仍不同","markdown_tables":1,"widgets":[{"name":"ImageConditionMaskLab","attributes":"initial-mode=\"published\" /"}],"sha256":"db7ebe1a483090dc528d919b44b43e55e2cd246169b0294cf3d1c7b303bf4bf8"},{"path":"docs/zh-cn/papers/hunyuan-ocr15.md","slug":"papers/hunyuan-ocr15","id":"paper-hunyuan-ocr15","kind":"paper","title":"带读HunyuanOCR1.5：熟悉的词为什么会盖过眼前的字","markdown_tables":0,"widgets":[{"name":"OcrDraftRoundLab","attributes":"/"}],"sha256":"83d574162c1811644185fec846bf7cd5147600102f5933345850170da0b49787"},{"path":"docs/zh-cn/papers/hyper-bagel.md","slug":"papers/hyper-bagel","id":"paper-hyper-bagel","kind":"paper","title":"Hyper-BAGEL带读：文字与图像怎样分别加速","markdown_tables":0,"widgets":[{"name":"ImageAccelerationLab","attributes":"/"}],"sha256":"45cc8b0e8fb896552992c2c291af1ab9c5b31178077db9f509bc4af486150a8b"},{"path":"docs/zh-cn/papers/mhc.md","slug":"papers/mhc","id":"paper-mhc","kind":"paper","title":"带读mHC：多路残差为什么要约束混合","markdown_tables":0,"widgets":[{"name":"MhcMixingLab","attributes":"/"}],"sha256":"6faba8d92bffc437c81da5a4d174b46350c20594fab587fbe715b5294ac53608"},{"path":"docs/zh-cn/papers/minimax-m2-forge.md","slug":"papers/minimax-m2-forge","id":"paper-minimax-m2-forge","kind":"paper","title":"带读M2系列：任务跑得快，训练就更好吗？","markdown_tables":0,"widgets":[{"name":"SharedPrefixLab","attributes":"/"}],"sha256":"aa8c8b1c42d6f99e5a779b6d1aa981d797c3d3b3fa655951d48258c91323ca20"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
