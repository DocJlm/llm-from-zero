async page => {
 const requests=[{"path":"docs/zh-cn/labs/reference-voice.md","slug":"labs/reference-voice","id":"lab-reference-voice","kind":"lab","title":"Lab143：参考声音里，哪些信息可以带过去","markdown_tables":1,"widgets":[{"name":"ReferencePrefixLab","attributes":"/"}],"sha256":"1bc3c6b945f2fa3bdf890ccbed4eeb6ba248cf104b3abe1638d88bb113cbf73b"},{"path":"docs/zh-cn/labs/rule-drafts.md","slug":"labs/rule-drafts","id":"lab-rule-drafts","kind":"lab","title":"Lab148：规则改了，草稿怎样验证","markdown_tables":1,"widgets":[{"name":"DraftVerificationLab","attributes":"/"}],"sha256":"0c035f7f8d53be52f79bb5c0a8af125f525749b42cd595e5612f546d01decab0"},{"path":"docs/zh-cn/labs/sao-credit.md","slug":"labs/sao-credit","id":"lab-sao-credit","kind":"lab","title":"观察不是动作：把优势沿正确的链传回去","markdown_tables":0,"widgets":[{"name":"ActionCreditLab","attributes":"/"}],"sha256":"acbba88824b17156688cbfc73e98ccc68518008811d6487b8d472f4dd6d05b8c"},{"path":"docs/zh-cn/labs/warehouse-route.md","slug":"labs/warehouse-route","id":"lab-warehouse-route","kind":"lab","title":"仓库路线实验：奖励给了1分，货却没有拿齐","markdown_tables":2,"widgets":[{"name":"SeedAdvantageLab","attributes":"/"}],"sha256":"fcfec84fa812177a0e783f8edecfc517c0a2cc81e0db4e755cb8473c52468b4b"},{"path":"docs/zh-cn/labs/workflow-selection.md","slug":"labs/workflow-selection","id":"lab-workflow-selection","kind":"lab","title":"Lab139：改工作流程，还是改模型","markdown_tables":1,"widgets":[{"name":"SelectionBiasLab","attributes":"/"}],"sha256":"2235f9d17d0d3d16680ddeebc0364c3ee26de46462253703e31d9d7a9ae48f00"},{"path":"docs/zh-cn/models/glm51-glm52.md","slug":"models/glm51-glm52","id":"model-glm51-glm52","kind":"model","title":"GLM 5.1到5.2：多给时间之后，还要解决什么？","markdown_tables":0,"widgets":[{"name":"IndexReuseLab","attributes":"/"}],"sha256":"6207a40a5050876e0508109184ae870d3e955148e21cacd082a163291e5718f6"}],base='http://127.0.0.1:4229/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
