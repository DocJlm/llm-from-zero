async page => {
 const requests=[{"path":"docs/zh-cn/papers/hunyuan-mt1.md","slug":"papers/hunyuan-mt1","id":"paper-hunyuan-mt1","kind":"paper","title":"Hunyuan-MT带读：多份译文怎样合成一份","markdown_tables":0,"widgets":[],"sha256":"3c220ad0f641a764179758b5ebebdeddd0e6eb06426e97e5e24b632cf9bae3ad","static_table_candidate":false},{"path":"docs/zh-cn/papers/hunyuan-ocr10.md","slug":"papers/hunyuan-ocr10","id":"paper-hunyuan-ocr10","kind":"paper","title":"带读HunyuanOCR1.0：一页文字为何需要几种不同的奖励","markdown_tables":0,"widgets":[],"sha256":"e9855464e19edb080aaeec3d0f457da7522345b71eb2dfeb35b0fb450ebd9d15","static_table_candidate":false},{"path":"docs/zh-cn/papers/hunyuan-ocr15.md","slug":"papers/hunyuan-ocr15","id":"paper-hunyuan-ocr15","kind":"paper","title":"带读HunyuanOCR1.5：熟悉的词为什么会盖过眼前的字","markdown_tables":0,"widgets":[{"name":"OcrDraftRoundLab","attributes":"/"}],"sha256":"83d574162c1811644185fec846bf7cd5147600102f5933345850170da0b49787"},{"path":"docs/zh-cn/papers/hunyuan-turbos.md","slug":"papers/hunyuan-turbos","id":"paper-hunyuan-turbos","kind":"paper","title":"带读TurboS：一份状态、一段输出和一个分母","markdown_tables":0,"widgets":[],"sha256":"45fb5bea83870e46c42ab5c33bc0c51e33809acffea3595faabbb387b9125045","static_table_candidate":false},{"path":"docs/zh-cn/papers/hunyuan-video.md","slug":"papers/hunyuan-video","id":"paper-hunyuan-video","kind":"paper","title":"读HunyuanVideo：从数据流水线到连续运动","markdown_tables":0,"widgets":[],"sha256":"3fcf94fa0008a99658fccee4c10643c551f6142794676d447036d6472e09bc4e","static_table_candidate":false},{"path":"docs/zh-cn/papers/hunyuan-video15.md","slug":"papers/hunyuan-video15","id":"paper-hunyuan-video15","kind":"paper","title":"读HunyuanVideo 1.5：少算哪些关系，保留哪些运动","markdown_tables":1,"widgets":[],"sha256":"34a2e81bc44404aaa32646c48741167f036dcb62a274871502ff80cdfd95a696"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
