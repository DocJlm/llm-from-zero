async page => {
 const requests=[{"path":"docs/zh-cn/course/14-evaluation-reliability/features-and-circuits.md","slug":"course/14-evaluation-reliability/features-and-circuits","id":"course-features-and-circuits","kind":"course","title":"从单个特征到一段计算过程","markdown_tables":11,"widgets":[],"sha256":"2c380fc261451713ce3c178bdfc5a7f1d18a741c1b87bb4c84af713e2f465cd4"},{"path":"docs/zh-cn/course/14-evaluation-reliability/interpreting-perplexity.md","slug":"course/14-evaluation-reliability/interpreting-perplexity","id":"course-interpreting-perplexity","kind":"course","title":"两个loss，先问是不是同一道题","markdown_tables":13,"widgets":[],"sha256":"cf35debd0a85e374f1d72429386367a98956522be5c260cba6c7902e1d1e1662"},{"path":"docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md","slug":"course/14-evaluation-reliability/observing-and-intervening","id":"course-observing-and-intervening","kind":"course","title":"看见一个激活值，能解释行为吗","markdown_tables":16,"widgets":[],"sha256":"7b6d7622ac45e241150cffabb307277ed961c926e7509a2d8901e14d7840c3c2"},{"path":"docs/zh-cn/course/14-evaluation-reliability/scoring-text-and-code.md","slug":"course/14-evaluation-reliability/scoring-text-and-code","id":"course-scoring-text-and-code","kind":"course","title":"答案怎样从文本变成分数","markdown_tables":20,"widgets":[],"sha256":"3c27ab1ddf0d14848fda73ed509875a7d28fea3c49eda970a6f85099ab8d4b46"},{"path":"docs/zh-cn/course/14-evaluation-reliability/test-contamination.md","slug":"course/14-evaluation-reliability/test-contamination","id":"course-evaluation-contamination","kind":"course","title":"测试题会不会已经被学过","markdown_tables":8,"widgets":[],"sha256":"8e37c313583886020620dc8f762a8ee93e2dce21deef3b145e3c874c361adfad"},{"path":"docs/zh-cn/course/14-evaluation-reliability/testing-robustness.md","slug":"course/14-evaluation-reliability/testing-robustness","id":"course-testing-robustness","kind":"course","title":"换一种问法，还能不能答对","markdown_tables":16,"widgets":[],"sha256":"47fcfba7f271ad5fb4d55e1bed3ea5b93127b4b4a7576079867495ec91a945d3"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
