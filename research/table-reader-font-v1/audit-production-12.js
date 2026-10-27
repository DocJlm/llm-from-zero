async page => {
 const requests=[{"path":"docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md","slug":"course/09-modern-architectures/mixture-of-experts","id":"course-mixture-of-experts","kind":"course","title":"一个 token 找几位专家：MoE 的路由、容量与参数账","markdown_tables":2,"widgets":[],"sha256":"30d8404db721e5e4cc8ad6095f5a012da726cf2b9e0087d21c7d2e6acadbe34e"},{"path":"docs/zh-cn/course/09-modern-architectures/multi-token-prediction.md","slug":"course/09-modern-architectures/multi-token-prediction","id":"course-multi-token-prediction","kind":"course","title":"不只学下一个词：多 token 预测的标签与共享梯度","markdown_tables":3,"widgets":[],"sha256":"8a224847a173655d20da9664858e715792a44a3eb74ca4e15b3558fa4afbaca9"},{"path":"docs/zh-cn/course/09-modern-architectures/rotary-and-long-context.md","slug":"course/09-modern-architectures/rotary-and-long-context","id":"course-rotary-long-context","kind":"course","title":"旋转位置与长上下文：公式能延伸到哪里","markdown_tables":2,"widgets":[],"sha256":"0d8ac5889303220cbe11f32602eab0b462bc9a12fb7b0145dbfa4852f5494bd9"},{"path":"docs/zh-cn/course/09-modern-architectures/scaling-laws.md","slug":"course/09-modern-architectures/scaling-laws","id":"course-scaling-laws","kind":"course","title":"参数多一点，还是数据多一点：读懂规模规律","markdown_tables":3,"widgets":[],"sha256":"aae814084aa31eb52dc0aa60d33cddcd8c2d8ad8675c5ce6b373600cc4ffbec7"},{"path":"docs/zh-cn/course/09-modern-architectures/selective-state-spaces.md","slug":"course/09-modern-architectures/selective-state-spaces","id":"course-selective-state-spaces","kind":"course","title":"从两个数的记忆讲起：选择性状态空间与 Mamba","markdown_tables":5,"widgets":[],"sha256":"8d35e5b16e0e6545ad774e85f4097b18c0f76b5db694a0a7a5f72919e4458376"},{"path":"docs/zh-cn/course/09-modern-architectures/shared-key-values.md","slug":"course/09-modern-architectures/shared-key-values","id":"course-shared-key-values","kind":"course","title":"查询头不必各存一份历史：MHA、MQA与GQA","markdown_tables":4,"widgets":[],"sha256":"8c328f44a20feedde229938200ad502196db1df55ae15030039f854a2072e5fe"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
