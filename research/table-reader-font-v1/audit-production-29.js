async page => {
 const requests=[{"path":"docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md","slug":"course/17-independent-research/learning-from-failed-experiments","id":"course-learning-from-failed-experiments","kind":"course","title":"实验没有达到预期，下一步查什么","markdown_tables":3,"widgets":[{"name":"FailureEvidenceLab","attributes":"mode=\"archive\" /"},{"name":"FailureEvidenceLab","attributes":"mode=\"intervals\" /"}],"sha256":"829596ee35d624e69c3cc57d29d24a6ec8b271427ac8c59eee35528ba321e6ef"},{"path":"docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md","slug":"course/17-independent-research/linking-results-runs-and-resources","id":"course-linking-results-runs-and-resources","kind":"course","title":"让结果、运行和资源重新对应","markdown_tables":3,"widgets":[{"name":"ResearchRecordsLab","attributes":"mode=\"resources\" /"},{"name":"ResearchRecordsLab","attributes":"mode=\"integrity\" /"}],"sha256":"b46e3c8885b6cb078b8397717c2d47ffb52edfac99f5b737442f6f34fab5a644"},{"path":"docs/zh-cn/course/17-independent-research/reading-research-evidence.md","slug":"course/17-independent-research/reading-research-evidence","id":"course-reading-research-evidence","kind":"course","title":"从一句结论找到它真正的依据","markdown_tables":3,"widgets":[],"sha256":"c0b97b2e8f45c09c80ba23b461de46978205ec7519423a0de7cec6e0cccc7c32"},{"path":"docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md","slug":"course/17-independent-research/reproducing-a-specific-claim","id":"course-reproducing-a-specific-claim","kind":"course","title":"复现之前，先固定要检查的那条结论","markdown_tables":2,"widgets":[{"name":"ReplicationTargetLab","attributes":"mode=\"sensitivity\" /"},{"name":"ReplicationTargetLab","attributes":"mode=\"trace\" /"}],"sha256":"ac92f7a1b264531c6a775068ba82e29d425b10080409574c62c13e0ca55eb800"},{"path":"docs/zh-cn/course/17-independent-research/small-language-model-project.md","slug":"course/17-independent-research/small-language-model-project","id":"course-small-language-model-project","kind":"course","title":"从原始语料训练一个能复查的小语言模型","markdown_tables":1,"widgets":[{"name":"SmallLmProjectLab","attributes":"mode=\"materials\" /"},{"name":"SmallLmProjectLab","attributes":"mode=\"generation\" /"}],"sha256":"16657d33ccd06591bfd100458d319c135ddbb31b4857b01ac2d4a8b5425d2030"},{"path":"docs/zh-cn/course/17-independent-research/writing-research-reports.md","slug":"course/17-independent-research/writing-research-reports","id":"course-writing-research-reports","kind":"course","title":"把研究写成别人能质疑、复查和继续的报告","markdown_tables":3,"widgets":[],"sha256":"ebaf45cf00b438d225de38e8e002af2e91a460e0502d49ea4dfa0a8562d92a47"}],base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',widths=[390,1365],rows=[],errors=[];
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
